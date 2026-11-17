/**
 * MAINER SPECIAL staging-only Sites D1 API reference.
 *
 * Framework-neutral Fetch handler; adapt to actual Sites routing once verified.
 * No deployment / credentials / database changes occur through this source file.
 *
 * env.MAINER_BRIEFINGS_DB: D1 binding
 * env.MAINER_INGEST_TOKEN: independent server-only authorization secret
 * env.MAINER_ENABLE_HISTORICAL_FIXTURES: 'true' ONLY in unpublished staging
 */
const MAX_BODY_BYTES = 5 * 1024 * 1024;
const ISO_DAY = /^\d{4}-\d{2}-\d{2}$/;
const HEX_SHA256 = /^[a-f0-9]{64}$/;
const jsonHeaders = {'content-type':'application/json; charset=utf-8', 'cache-control':'no-store'};
const fail = (code, error) => new Response(JSON.stringify({error}), {status:code, headers:jsonHeaders});
const utcStamp = value => {
  if (typeof value !== 'string' || !/(Z|[+-]\d\d:\d\d)$/.test(value)) return NaN;
  return Date.parse(value);
};
const etDay = date => {
  const parts = new Intl.DateTimeFormat('en-CA', {timeZone:'America/Toronto',
    year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(date);
  const f = t => parts.find(p=>p.type===t)?.value||'';
  return f('year')+'-'+f('month')+'-'+f('day');
};
const record = x => x && typeof x==='object' && !Array.isArray(x);
const sha256 = async bytes => {
  const digest = await crypto.subtle.digest('SHA-256', bytes);
  return [...new Uint8Array(digest)].map(x=>x.toString(16).padStart(2,'0')).join('');
};
async function sameSecret(given, expected) {
  if (typeof expected !== 'string' || expected.length < 32 || typeof given !== 'string') return false;
  const [a,b] = await Promise.all([
    sha256(new TextEncoder().encode(given)),sha256(new TextEncoder().encode(expected))]);
  let diff=0;
  for (let i=0; i<a.length; ++i) diff |= a.charCodeAt(i)^b.charCodeAt(i);
  return diff===0;
}
export function verifyEnvelope(p, {now=Date.now(), allowHistorical=false}={}) {
  if (!record(p) || p.schema_version!=='mainer-verified-briefing-v1') throw Error('Invalid transport schema');
  const day=p.slate_date_eastern;
  if (typeof day!=='string' || !ISO_DAY.test(day) || Number.isNaN(Date.parse(day+'T00:00:00Z')))
    throw Error('Invalid slate date');
  if (!allowHistorical && day!==etDay(new Date(now))) throw Error('Not current Eastern slate');
  const a=p.readiness, b=p.briefing;
  if (!record(a) || a.ready_for_auto_publish!==true || !Array.isArray(a.issues) || a.issues.length
       || a.slate_date_eastern!==day || !record(a.teams))
    throw Error('Missing complete independent readiness evidence');
  if (!record(b) || b.schema_version!=='mainer-matchups-v1' ||
       b.slate_date_eastern!==day || b.data_snapshot_as_of!==day ||
       b.generated_at_utc!==p.generated_at_utc)
    throw Error('Matchup snapshot/date mismatch');
  const generated=utcStamp(p.generated_at_utc);
  if (!Number.isFinite(generated) || generated>now+300000 ||
      (!allowHistorical && now-generated>36*3600000))
    throw Error('Outdated or future generation timestamp');
  if (!Array.isArray(b.games) || !b.games.length || b.games_upcoming!==b.games.length)
    throw Error('Incomplete slate game count');
  const lineups=b.lineup_profiles, coaching=b.coaching_profiles;
  if (!record(lineups) || !record(coaching) || lineups.as_of!==day || coaching.as_of!==day ||
      !record(lineups.teams) || !record(coaching.teams))
    throw Error('Missing source-dated lineup or coach research');
  const ids = new Set(), seenTeams = new Set();
  for (const x of b.games) {
    const g=x?.game;
    if (!record(g) || !g.id || ids.has(String(g.id)) || !g.away || !g.home ||
        g.away===g.home || !['FUT','PRE'].includes(g.game_state) ||
        x.data_status!=='ready' || utcStamp(g.start_utc)<=generated)
      throw Error('Incomplete or non-pregame game');
    ids.add(String(g.id));
    for (const team of [g.away,g.home]) {
      seenTeams.add(team);
      if (!record(a.teams[team]) || !['verified'].includes(a.teams[team].player_coverage) ||
          !Array.isArray(x.player_opportunities?.[team]))
        throw Error('Player evidence incomplete for '+team);
      const lu=lineups.teams[team], coach=coaching.teams[team];
      const units=lu?.special_teams;
      if (!record(lu) || !Array.isArray(units) || units.length!==4 ||
          units.some((unit,i)=>!Array.isArray(unit)||unit.length!==(i<2?5:4)||new Set(unit).size!==unit.length)
          || !String(lu.special_teams_evidence?.source_url||'').startsWith('https://')
          || !['observed_previous_game','projected'].includes(lu.special_teams_evidence?.scope))
        throw Error('Special teams evidence incomplete for '+team);
      if (!record(coach) || !['name','style','commentary','implication','source_title','url'].every(
          field=>typeof coach[field]==='string'&&coach[field].trim()) ||
          !coach.url.startsWith('https://'))
        throw Error('Coaching evidence incomplete for '+team);
    }
  }
  if (Object.keys(a.teams).length!==seenTeams.size) throw Error('Readiness team count mismatch');
  return {day, generatedAt:p.generated_at_utc};
}

async function ingest(request,env) {
  const auth=request.headers.get('authorization')||'';
  const match=/^Bearer (.+)$/.exec(auth);
  if (!match || !await sameSecret(match[1],env.MAINER_INGEST_TOKEN))
    return fail(401,'Unauthorized');
  if (!env.MAINER_BRIEFINGS_DB) return fail(503,'Briefing storage not configured');
  const declared=Number(request.headers.get('content-length'));
  if (Number.isFinite(declared)&&declared>MAX_BODY_BYTES)return fail(413,'Briefing too large');
  const bytes=await request.arrayBuffer();
  if (!bytes.byteLength || bytes.byteLength>MAX_BODY_BYTES)return fail(413,'Briefing too large');
  const digest=await sha256(bytes);
  if (!HEX_SHA256.test(request.headers.get('x-mainer-payload-sha256')||'') ||
      request.headers.get('x-mainer-payload-sha256')!==digest)
    return fail(422,'Briefing digest mismatch');
  let payload,info;
  try {
    payload=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
    info=verifyEnvelope(payload,{allowHistorical:env.MAINER_ENABLE_HISTORICAL_FIXTURES==='true'});
  } catch(e) {return fail(422,'Briefing rejected: '+e.message);}
  const db=env.MAINER_BRIEFINGS_DB;
  try {
    const current=await db.prepare('SELECT slate_date_eastern, generated_at_utc, digest_sha256 FROM briefing_current WHERE singleton = 1').first();
    if (current && (current.slate_date_eastern>info.day ||
         (current.slate_date_eastern===info.day &&
          Date.parse(current.generated_at_utc)>Date.parse(info.generatedAt))))
      return fail(409,'Newer verified briefing already stored');
    const statements=[
      db.prepare('INSERT OR IGNORE INTO briefing_snapshots (digest_sha256,slate_date_eastern,generated_at_utc,payload_json) VALUES (?,?,?,?)')
        .bind(digest,info.day,info.generatedAt,JSON.stringify(payload)),
      db.prepare(`INSERT INTO briefing_current (singleton,digest_sha256,slate_date_eastern,generated_at_utc)
        VALUES (1,?,?,?)
        ON CONFLICT(singleton) DO UPDATE SET digest_sha256=excluded.digest_sha256,
          slate_date_eastern=excluded.slate_date_eastern,
          generated_at_utc=excluded.generated_at_utc,updated_at_utc=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE briefing_current.slate_date_eastern<excluded.slate_date_eastern
          OR (briefing_current.slate_date_eastern=excluded.slate_date_eastern
          AND briefing_current.generated_at_utc<=excluded.generated_at_utc)`).bind(digest,info.day,info.generatedAt)
    ];
    await db.batch(statements);
    const latest=await db.prepare('SELECT digest_sha256 FROM briefing_current WHERE singleton=1').first();
    if (latest?.digest_sha256!==digest)return fail(409,'Another newer verified briefing won concurrent update');
    return new Response(JSON.stringify({accepted:true,digest_sha256:digest,slate_date_eastern:info.day}),
      {status:200,headers:jsonHeaders});
  } catch(e) {return fail(503,'Briefing storage error');}
}

async function current(env){
  if (!env.MAINER_BRIEFINGS_DB)return fail(503,'Briefing storage not configured');
  try {
    const row=await env.MAINER_BRIEFINGS_DB.prepare(`SELECT s.payload_json FROM briefing_current c
      JOIN briefing_snapshots s ON s.digest_sha256=c.digest_sha256 WHERE c.singleton=1`).first();
    if (!row)return fail(404,'No verified briefing available');
    const payload=JSON.parse(row.payload_json);
    // Do not remove historical records from D1; browser independently rejects stale dates.
    return new Response(JSON.stringify(payload),{status:200,headers:jsonHeaders});
  } catch(e) {return fail(503,'Briefing storage error');}
}

/** Separate hobby feed: minimal truthful slate gate, independent of strict research storage. */
export function verifyHobbyEnvelope(p,{now=Date.now(),allowHistorical=false}={}) {
  if(!record(p)||p.schema_version!=='mainer-hobby-briefing-v1')
    throw Error('Hobby feed schema missing');
  const day=p.slate_date_eastern;
  if(typeof day!=='string'||!ISO_DAY.test(day)||Number.isNaN(Date.parse(day+'T00:00:00Z')))
    throw Error('Invalid Eastern slate date');
  if(!allowHistorical&&day!==etDay(new Date(now)))
    throw Error('Not today Eastern');
  const generated=utcStamp(p.generated_at_utc);
  if(!Number.isFinite(generated)||generated>now+300000||
     (!allowHistorical&&now-generated>36*3600000))
    throw Error('Hobby briefing too old or future timestamp');
  const b=p.briefing;
  if(!record(b)||b.schema_version!=='mainer-matchups-v1'||
      b.slate_date_eastern!==day||b.data_snapshot_as_of!==day||
      b.generated_at_utc!==p.generated_at_utc||b.hobby_release!==true||
      b.review_only===true)
    throw Error('Hobby briefing date/scope invalid');
  if(!record(p.quality)||p.quality.schedule!=='official_nhl'||
     b.schedule_source!=='https://api-web.nhle.com/v1/score/'+day)
    throw Error('Official NHL schedule provenance missing');
  if(!Array.isArray(b.games)||b.games.length!==b.games_upcoming)
    throw Error('Hobby games count invalid');
  const ids=new Set(),clubs=new Set();
  for(const entry of b.games){
    const g=entry?.game;
    if(!record(g)||String(g.id||'').length!==10||
       ![...String(g.id)].every(ch=>ch>='0'&&ch<='9')||
       !g.away||!g.home||g.away===g.home||
       ids.has(String(g.id))||clubs.has(g.away)||clubs.has(g.home)||
       !Number.isFinite(utcStamp(g.start_utc))||
       etDay(new Date(utcStamp(g.start_utc)))!==day)
      throw Error('Official NHL game identity/ET day invalid');
    ids.add(String(g.id));clubs.add(g.away);clubs.add(g.home);
    if(!record(entry.player_opportunities)||
       !Array.isArray(entry.player_opportunities[g.away])||
       !Array.isArray(entry.player_opportunities[g.home])||
       !['ready','stale_or_incomplete','incomplete'].includes(entry.data_status))
      throw Error('Missing explicit player evidence status');
  }
  return {day,generatedAt:p.generated_at_utc};
}

async function ingestHobby(request,env){
  const match=/^Bearer (.+)$/.exec(request.headers.get('authorization')||'');
  if(!match||!await sameSecret(match[1],env.MAINER_INGEST_TOKEN))
    return fail(401,'Unauthorized');
  const db=env.MAINER_BRIEFINGS_DB;
  if(!db)return fail(503,'Hobby storage not configured');
  const bytes=await request.arrayBuffer();
  if(!bytes.byteLength||bytes.byteLength>MAX_BODY_BYTES)return fail(413,'Hobby payload too large');
  const digest=await sha256(bytes);
  if(request.headers.get('x-mainer-payload-sha256')!==digest)
    return fail(422,'Hobby digest mismatch');
  let payload,info;
  try {
    payload=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
    info=verifyHobbyEnvelope(payload,{allowHistorical:env.MAINER_ENABLE_HISTORICAL_FIXTURES==='true'});
  }catch(e){return fail(422,'Hobby feed rejected: '+e.message);}
  try{
    const current=await db.prepare('SELECT slate_date_eastern,generated_at_utc,digest_sha256 FROM hobby_current WHERE singleton=1').first();
    if(current&&(current.slate_date_eastern>info.day||
        current.slate_date_eastern===info.day&&Date.parse(current.generated_at_utc)>Date.parse(info.generatedAt)))
      return fail(409,'Newer hobby briefing already available');
    await db.batch([
      db.prepare('INSERT OR IGNORE INTO hobby_snapshots (digest_sha256,slate_date_eastern,generated_at_utc,payload_json) VALUES (?,?,?,?)')
        .bind(digest,info.day,info.generatedAt,JSON.stringify(payload)),
      db.prepare(`INSERT INTO hobby_current (singleton,digest_sha256,slate_date_eastern,generated_at_utc)
        VALUES (1,?,?,?) ON CONFLICT(singleton) DO UPDATE SET
          digest_sha256=excluded.digest_sha256,
          slate_date_eastern=excluded.slate_date_eastern,
          generated_at_utc=excluded.generated_at_utc,
          updated_at_utc=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE hobby_current.slate_date_eastern<excluded.slate_date_eastern OR
          (hobby_current.slate_date_eastern=excluded.slate_date_eastern AND
           hobby_current.generated_at_utc<=excluded.generated_at_utc)`)
        .bind(digest,info.day,info.generatedAt)
    ]);
    const saved=await db.prepare('SELECT digest_sha256 FROM hobby_current WHERE singleton=1').first();
    if(saved?.digest_sha256!==digest)return fail(409,'Newer hobby refresh won concurrent update');
    return new Response(JSON.stringify({accepted:true,slate_date_eastern:info.day,digest_sha256:digest}),{headers:jsonHeaders});
  }catch(e){return fail(503,'Hobby D1 storage error');}
}

async function currentHobby(env){
  const db=env.MAINER_BRIEFINGS_DB;
  if(!db)return fail(503,'Hobby storage not configured');
  try{
    const item=await db.prepare(`SELECT s.payload_json FROM hobby_current c
       JOIN hobby_snapshots s ON s.digest_sha256=c.digest_sha256 WHERE c.singleton=1`).first();
    if(!item)return fail(404,'Hobby briefing not yet collected');
    return new Response(item.payload_json,{headers:jsonHeaders});
  }catch(e){return fail(503,'Hobby D1 storage error');}
}

/** Route integration: mount in Sites server worker after confirming its actual framework. */
export async function handleBriefingRequest(request, env) {
  const url=new URL(request.url);
  if (url.pathname==='/api/hobby/current'&&request.method==='GET')return currentHobby(env);
  if (url.pathname==='/api/hobby/ingest'&&request.method==='POST')return ingestHobby(request,env);
  if (url.pathname==='/api/briefing/current'&&request.method==='GET')return current(env);
  if (url.pathname==='/api/briefing/ingest'&&request.method==='POST')return ingest(request,env);
  return fail(404,'Briefing route not found');
}
).test(String(g.id||''))||
       !g.away||!g.home||g.away===g.home||
       ids.has(String(g.id))||clubs.has(g.away)||clubs.has(g.home)||
       !Number.isFinite(utcStamp(g.start_utc))||
       etDay(new Date(utcStamp(g.start_utc)))!==day)
      throw Error('Official NHL game identity/ET day invalid');
    ids.add(String(g.id));clubs.add(g.away);clubs.add(g.home);
    if(!record(entry.player_opportunities)||
       !Array.isArray(entry.player_opportunities[g.away])||
       !Array.isArray(entry.player_opportunities[g.home])||
       !['ready','stale_or_incomplete','incomplete'].includes(entry.data_status))
      throw Error('Missing explicit player evidence status');
  }
  return {day,generatedAt:p.generated_at_utc};
}

async function ingestHobby(request,env){
  const match=/^Bearer (.+)$/.exec(request.headers.get('authorization')||'');
  if(!match||!await sameSecret(match[1],env.MAINER_INGEST_TOKEN))
    return fail(401,'Unauthorized');
  const db=env.MAINER_BRIEFINGS_DB;
  if(!db)return fail(503,'Hobby storage not configured');
  const bytes=await request.arrayBuffer();
  if(!bytes.byteLength||bytes.byteLength>MAX_BODY_BYTES)return fail(413,'Hobby payload too large');
  const digest=await sha256(bytes);
  if(request.headers.get('x-mainer-payload-sha256')!==digest)
    return fail(422,'Hobby digest mismatch');
  let payload,info;
  try {
    payload=JSON.parse(new TextDecoder('utf-8',{fatal:true}).decode(bytes));
    info=verifyHobbyEnvelope(payload,{allowHistorical:env.MAINER_ENABLE_HISTORICAL_FIXTURES==='true'});
  }catch(e){return fail(422,'Hobby feed rejected: '+e.message);}
  try{
    const current=await db.prepare('SELECT slate_date_eastern,generated_at_utc,digest_sha256 FROM hobby_current WHERE singleton=1').first();
    if(current&&(current.slate_date_eastern>info.day||
        current.slate_date_eastern===info.day&&Date.parse(current.generated_at_utc)>Date.parse(info.generatedAt)))
      return fail(409,'Newer hobby briefing already available');
    await db.batch([
      db.prepare('INSERT OR IGNORE INTO hobby_snapshots (digest_sha256,slate_date_eastern,generated_at_utc,payload_json) VALUES (?,?,?,?)')
        .bind(digest,info.day,info.generatedAt,JSON.stringify(payload)),
      db.prepare(`INSERT INTO hobby_current (singleton,digest_sha256,slate_date_eastern,generated_at_utc)
        VALUES (1,?,?,?) ON CONFLICT(singleton) DO UPDATE SET
          digest_sha256=excluded.digest_sha256,
          slate_date_eastern=excluded.slate_date_eastern,
          generated_at_utc=excluded.generated_at_utc,
          updated_at_utc=strftime('%Y-%m-%dT%H:%M:%fZ','now')
        WHERE hobby_current.slate_date_eastern<excluded.slate_date_eastern OR
          (hobby_current.slate_date_eastern=excluded.slate_date_eastern AND
           hobby_current.generated_at_utc<=excluded.generated_at_utc)`)
        .bind(digest,info.day,info.generatedAt)
    ]);
    const saved=await db.prepare('SELECT digest_sha256 FROM hobby_current WHERE singleton=1').first();
    if(saved?.digest_sha256!==digest)return fail(409,'Newer hobby refresh won concurrent update');
    return new Response(JSON.stringify({accepted:true,slate_date_eastern:info.day,digest_sha256:digest}),{headers:jsonHeaders});
  }catch(e){return fail(503,'Hobby D1 storage error');}
}

async function currentHobby(env){
  const db=env.MAINER_BRIEFINGS_DB;
  if(!db)return fail(503,'Hobby storage not configured');
  try{
    const item=await db.prepare(`SELECT s.payload_json FROM hobby_current c
       JOIN hobby_snapshots s ON s.digest_sha256=c.digest_sha256 WHERE c.singleton=1`).first();
    if(!item)return fail(404,'Hobby briefing not yet collected');
    return new Response(item.payload_json,{headers:jsonHeaders});
  }catch(e){return fail(503,'Hobby D1 storage error');}
}

/** Route integration: mount in Sites server worker after confirming its actual framework. */
export async function handleBriefingRequest(request, env) {
  const url=new URL(request.url);
  if (url.pathname==='/api/hobby/current'&&request.method==='GET')return currentHobby(env);
  if (url.pathname==='/api/hobby/ingest'&&request.method==='POST')return ingestHobby(request,env);
  if (url.pathname==='/api/briefing/current'&&request.method==='GET')return current(env);
  if (url.pathname==='/api/briefing/ingest'&&request.method==='POST')return ingest(request,env);
  return fail(404,'Briefing route not found');
}
