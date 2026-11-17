/** Offline staging-only Sites D1 adapter tests. No network or Sites access. */
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {handleBriefingRequest, verifyEnvelope} from '../sites/staging/briefing-api.mjs';

const origin='https://mainer-special.linuxdood.chatgpt.site';
const SECRET='fake-secret-for-local-test-not-a-real-credential-123';
const day='2026-11-16';
const generated='2026-11-16T13:00:00Z';
const future='2026-11-17T00:00:00Z';
function envelope(){
 const units=[['A','B','C','D','E'],['F','G','H','I','J'],['K','L','M','N'],['O','P','Q','R']];
 const line=()=>({special_teams:units,special_teams_evidence:{scope:'observed_previous_game',source_url:'https://daily.hockey/test'}});
 const coach=()=>({name:'Coach',style:'Style',commentary:'Commentary',implication:'Implication',source_title:'Review',url:'https://example.org/review'});
 return {
  schema_version:'mainer-verified-briefing-v1',slate_date_eastern:day,generated_at_utc:generated,
  readiness:{ready_for_auto_publish:true,issues:[],slate_date_eastern:day,teams:{MTL:{player_coverage:'verified'},NYR:{player_coverage:'verified'}}},
  briefing:{schema_version:'mainer-matchups-v1',slate_date_eastern:day,
   generated_at_utc:generated,data_snapshot_as_of:day,games_upcoming:1,
   lineup_profiles:{as_of:day,teams:{MTL:line(),NYR:line()}},
   coaching_profiles:{as_of:day,teams:{MTL:coach(),NYR:coach()}},
   games:[{game:{id:'123',away:'MTL',home:'NYR',game_state:'FUT',start_utc:future},
           data_status:'ready',player_opportunities:{MTL:[],NYR:[]}}]}
 };
}
class FakeD1 {
 constructor(){this.saved=new Map();this.current=null;}
 prepare(query){
  const db=this;
  return {
   bind(...params){this.params=params;return this;},
   async first(){
    if(query.includes('FROM briefing_current c')){
     return db.current?{payload_json:db.saved.get(db.current.digest_sha256)?.payload_json}:null;
    }
    if(query.includes('SELECT digest_sha256 FROM briefing_current'))return db.current?{digest_sha256:db.current.digest_sha256}:null;
    if(query.includes('SELECT slate_date_eastern, generated_at_utc'))return db.current;
    throw Error('Unknown select');
   },
   async run(){
    if(query.includes('INSERT OR IGNORE INTO briefing_snapshots')){
     const [digest,slateDate,time,json]=this.params;
     if(!db.saved.has(digest))db.saved.set(digest,{slateDate,time,payload_json:json});
    }else if(query.includes('INSERT INTO briefing_current')){
     const [digest,slateDate,time]=this.params;
     if(!db.current || db.current.slate_date_eastern<slateDate ||
       db.current.slate_date_eastern===slateDate && Date.parse(db.current.generated_at_utc)<=Date.parse(time))
      db.current={digest_sha256:digest,slate_date_eastern:slateDate,generated_at_utc:time};
    }else throw Error('Unknown write');
   }
  };
 }
 async batch(statements){for(const st of statements)await st.run();}
}
const db=new FakeD1();
const env={MAINER_BRIEFINGS_DB:db,MAINER_INGEST_TOKEN:SECRET,MAINER_ENABLE_HISTORICAL_FIXTURES:'true'};
function request(payload=envelope(),token=SECRET){
 const body=JSON.stringify(payload);
 const digest=createHash('sha256').update(body).digest('hex');
 return new Request(origin+'/api/briefing/ingest',{method:'POST',
  headers:{'content-type':'application/json','authorization':'Bearer '+token,
           'x-mainer-payload-sha256':digest},
  body});
}
const call=async (req,ctx=env)=>handleBriefingRequest(req,ctx);
assert.equal((await call(new Request(origin+'/api/briefing/current'))).status,404);
assert.equal((await call(request(envelope(),'bad-token'))).status,401);
let accepted=await call(request());
assert.equal(accepted.status,200);
assert.equal((await accepted.json()).accepted,true);
const latest=await call(new Request(origin+'/api/briefing/current'));
assert.equal(latest.status,200);
assert.equal((await latest.json()).slate_date_eastern,day);
assert.equal(latest.headers.get('cache-control'),'no-store');
assert.equal((await call(request())).status,200,'Same content upload idempotent');

const incomplete=envelope();incomplete.readiness.issues=['Missing official unit'];
assert.equal((await call(request(incomplete))).status,422);
const wrongCoach=envelope();delete wrongCoach.briefing.coaching_profiles.teams.NYR;
assert.equal((await call(request(wrongCoach))).status,422);
const wrongUnit=envelope();wrongUnit.briefing.lineup_profiles.teams.MTL.special_teams[0]=['A'];
assert.equal((await call(request(wrongUnit))).status,422);
const stale=envelope();stale.generated_at_utc='2026-11-16T12:59:00Z';stale.briefing.generated_at_utc=stale.generated_at_utc;
assert.equal((await call(request(stale))).status,409);
const replay=envelope();replay.slate_date_eastern='2026-11-15';replay.readiness.slate_date_eastern='2026-11-15';replay.briefing.slate_date_eastern='2026-11-15';replay.briefing.data_snapshot_as_of='2026-11-15';replay.briefing.lineup_profiles.as_of='2026-11-15';replay.briefing.coaching_profiles.as_of='2026-11-15';
assert.equal((await call(request(replay))).status,409);
assert.equal((await call(new Request(origin+'/api/briefing/current'))).status,200);
const blocked=await call(request(envelope()),{MAINER_BRIEFINGS_DB:db,MAINER_INGEST_TOKEN:SECRET});
assert.equal(blocked.status,422,'Historical staging fixture rejected without explicit staging flag');
assert.throws(()=>verifyEnvelope({...envelope(),slate_date_eastern:'nope'},{allowHistorical:true}));
console.log('PASS: D1 staging backend auth, strict source validation, idempotency, last-good and historical replay protection');
