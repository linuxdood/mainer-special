/** Browser simulation for opt-in read-only feed: success, stale day and network errors. */
'use strict';
const fs=require('node:fs');
const vm=require('node:vm');
const assert=require('node:assert/strict');

const html=fs.readFileSync(process.argv[2]||'dist/Mainer_Special_Live_Feed_Prototype.html','utf8');
assert(html.includes('class="feed-unverified"'),'Live shell must suppress fallback research');
const scripts=[...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
const initial=JSON.parse(scripts.find(x=>x[1].includes('id="snapshot"'))[2]);
const js=scripts.filter(x=>!x[1].includes('application/json')).map(x=>x[2]).join('\n');
new vm.Script(js);

function today(){
 const parts=new Intl.DateTimeFormat('en-US',{timeZone:'America/Toronto',year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
 const part=key=>parts.find(x=>x.type===key).value;
 return part('year')+'-'+part('month')+'-'+part('day');
}

const payloadFor=(day)=>{
 const doc=JSON.parse(JSON.stringify(initial));
 doc.slate_date_eastern=day;
 doc.data_snapshot_as_of=day;
 doc.generated_at_utc=new Date().toISOString();
 doc.games_upcoming=doc.games.length;
 const teams={};
 doc.games.forEach(row=>{
  row.data_status='ready';
  row.game.game_state='FUT';
  row.game.start_utc=new Date(Date.now()+4*60*60*1000).toISOString();
  for(const team of [row.game.away,row.game.home]){
   teams[team]={screened_player_market_records:(row.player_opportunities[team]||[]).length};
   if(!row.player_opportunities[team])row.player_opportunities[team]=[];
  }
 });
 return {schema_version:'mainer-verified-briefing-v1',slate_date_eastern:day,
  generated_at_utc:doc.generated_at_utc,
  readiness:{ready_for_auto_publish:true,issues:[],slate_date_eastern:day,teams},briefing:doc};
}

async function run(response){
 const nodes=new Map();
 const hidden=new Set(['feed-unverified']);
 function element(id){
  if(!nodes.has(id)){
   nodes.set(id,{innerHTML:'',textContent:'',hidden:false,
    querySelectorAll(){return []},querySelector(){return null},
    addEventListener(){},setAttribute(){},removeAttribute(){}});
  }
  return nodes.get(id);
 }
 element('snapshot').textContent=JSON.stringify(initial);
 const doc={getElementById:element,body:{classList:{
  remove(key){hidden.delete(key);},contains(key){return hidden.has(key);}
 }}};
 const fetch=()=>response instanceof Error?Promise.reject(response):Promise.resolve({ok:true,json:async()=>response});
 const ctx={document:doc,Date,Intl,JSON,Math,Number,String,Array,Object,Set,fetch,console};
 vm.createContext(ctx);
 vm.runInContext(js,ctx,{timeout:3000});
 for(let i=0;i<8;i++)await new Promise(resolve=>setImmediate(resolve));
 return {meta:element('meta').textContent,status:element('feed-status').textContent,hidden:hidden.has('feed-unverified')};
}
(async()=>{
 const day=today();
 const success=await run(payloadFor(day));
 assert(!success.hidden,'Verified current feed must reveal approved dashboard');
 assert(success.meta.includes(day),'Current slate date not rendered after feed swap');
 assert(success.status.includes('Verified NHL briefing loaded'),'Verified feed success status missing');
 const stale=await run(payloadFor('2026-11-15'));
 assert(stale.hidden,'Stale old feed must remain hidden');
 assert(stale.status.includes('Unable to load a verified briefing'),'Stale warning missing');
 const offline=await run(new Error('Network failed'));
 assert(offline.hidden,'Failed network feed must not reveal old betting research');
 assert(offline.status.includes('Network failed'),'Network warning missing');
 console.log('PASS: verified feed swap; stale day rejected; network failure remains hidden');
})().catch(error=>{console.error(error);process.exitCode=1});
