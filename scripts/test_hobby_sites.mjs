/** Hobby D1 integration regression: partial slate is usable; strict feed unaffected. */
import assert from "node:assert/strict";
import {createHash} from "node:crypto";
import {handleBriefingRequest, verifyHobbyEnvelope} from "../sites/staging/briefing-api.mjs";

const origin="https://mainer-special.linuxdood.chatgpt.site";
const secret="test-secret-is-not-a-real-secret-0123456789";
const day="2026-11-17",time="2026-11-17T15:00:00Z";
const start="2026-11-17T23:00:00Z";
const now=Date.parse(time)+50000;
const feed=()=>({
 schema_version:"mainer-hobby-briefing-v1",slate_date_eastern:day,generated_at_utc:time,
 quality:{schedule:"official_nhl",research_matchups_used:0},
 briefing:{schema_version:"mainer-matchups-v1",hobby_release:true,review_only:false,
  slate_date_eastern:day,data_snapshot_as_of:day,generated_at_utc:time,
  schedule_source:"https://api-web.nhle.com/v1/score/"+day,
  games_upcoming:1,slate_shortlist:[],games:[{
   game:{id:"2026020301",away:"ANA",home:"BOS",start_utc:start,game_state:"FUT"},
   data_status:"incomplete",player_opportunities:{ANA:[],BOS:[]}
  }]}
});
class FakeD1 {
 constructor(){this.snapshots=new Map();this.latest=null;}
 prepare(sql){
  const db=this;
  return {bind(...params){this.params=params;return this;},
   async first(){
    if(sql.includes("FROM hobby_current c"))return db.latest?{payload_json:db.snapshots.get(db.latest.digest_sha256)}:null;
    if(sql.includes("SELECT digest_sha256 FROM hobby_current"))return db.latest?{digest_sha256:db.latest.digest_sha256}:null;
    if(sql.includes("SELECT slate_date_eastern,generated_at_utc"))return db.latest;
    throw Error("Bad select: "+sql);
   },
   async run(){
    if(sql.startsWith("INSERT OR IGNORE INTO hobby_snapshots")){
     const [digest,date,stamp,payload]=this.params;
     if(!db.snapshots.has(digest))db.snapshots.set(digest,payload);
     return;
    }
    if(sql.startsWith("INSERT INTO hobby_current")){
     const [digest,date,stamp]=this.params;
     if(!db.latest||db.latest.slate_date_eastern<date||
        db.latest.slate_date_eastern===date&&
        Date.parse(db.latest.generated_at_utc)<=Date.parse(stamp))
       db.latest={digest_sha256:digest,slate_date_eastern:date,generated_at_utc:stamp};
     return;
    }
    throw Error("Bad insert");
   }
  };
 }
 async batch(queries){for(const q of queries)await q.run();}
}
const db=new FakeD1();
const env={MAINER_BRIEFINGS_DB:db,MAINER_INGEST_TOKEN:secret,MAINER_ENABLE_HISTORICAL_FIXTURES:"true"};
function send(payload=feed(),key=secret){
 const raw=JSON.stringify(payload),digest=createHash("sha256").update(raw).digest("hex");
 return new Request(origin+"/api/hobby/ingest",{method:"POST",
   headers:{"authorization":"Bearer "+key,"x-mainer-payload-sha256":digest},body:raw});
}
const call=req=>handleBriefingRequest(req,env);
assert.equal((await call(new Request(origin+"/api/hobby/current"))).status,404);
assert.equal((await call(send(feed(),"nope"))).status,401);
assert.equal((await call(send())).status,200);
assert.equal((await call(send())).status,200,"Repeat upload idempotent");
const output=await call(new Request(origin+"/api/hobby/current"));
assert.equal(output.status,200);
assert.equal((await output.json()).briefing.games_upcoming,1);
assert.equal(output.headers.get("cache-control"),"no-store");
const wrong=feed();wrong.briefing.games[0].game.home="ANA";
assert.equal((await call(send(wrong))).status,422);
const wrongDay=feed();wrongDay.briefing.data_snapshot_as_of="2026-11-16";
assert.equal((await call(send(wrongDay))).status,422);
const stale=feed();stale.generated_at_utc="2026-11-17T14:59:00Z";stale.briefing.generated_at_utc=stale.generated_at_utc;
assert.equal((await call(send(stale))).status,409);
const empty=feed();empty.briefing.games=[];empty.briefing.games_upcoming=0;
assert.doesNotThrow(()=>verifyHobbyEnvelope(empty,{now,allowHistorical:true}));
const noFixture={...env,MAINER_ENABLE_HISTORICAL_FIXTURES:"false"};
const historic=feed();
historic.slate_date_eastern="2026-11-16";
historic.briefing.slate_date_eastern="2026-11-16";
historic.briefing.data_snapshot_as_of="2026-11-16";
historic.briefing.schedule_source="https://api-web.nhle.com/v1/score/2026-11-16";
assert.equal((await handleBriefingRequest(send(historic),noFixture)).status,422);
console.log("PASS: hobby D1 route and independent minimal gate, no-game day, auth, replay and last-good");
