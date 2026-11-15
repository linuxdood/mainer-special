/** Offline HTML smoke test: catches JavaScript parsing and blank dashboard regressions. */
'use strict';
const fs = require('node:fs');
const vm = require('node:vm');
const assert = require('node:assert/strict');
const path = process.argv[2] || 'dist/Mainer_Special_Matchups.html';
const html = fs.readFileSync(path,'utf8');
const tags = [...html.matchAll(/<script\b([^>]*)>([\s\S]*?)<\/script>/gi)];
assert(tags.length>=2,'Expected embedded JSON and executable dashboard script');
const dataTag=tags.find(([,attrs])=>attrs.includes('id="snapshot"'));
assert(dataTag,'Embedded matchup JSON not found');
const data=JSON.parse(dataTag[2]);
assert.equal(data.schema_version,'mainer-matchups-v1');
const executable=tags.filter(([,attrs])=>!attrs.includes('application/json')).map(x=>x[2]).join('\n');
new vm.Script(executable,{filename:'Mainer_Special_Matchups.inline.js'});
const elements=new Map();
function element(id){
 if(!elements.has(id)){
   elements.set(id,{innerHTML:'',textContent:'',querySelectorAll(){return []},addEventListener(){}});
 }
 return elements.get(id);
}
element('snapshot').textContent=dataTag[2];
vm.runInNewContext(executable,{document:{getElementById:element},Date,JSON,Number,String,Array,Object,Math},
                   {timeout:3000,filename:'Mainer_Special_Matchups.inline.js'});
assert(element('intro').innerHTML.includes('upcoming games'),'Intro did not render');
if(data.games_upcoming){
 assert(element('choices').innerHTML.includes('button'),'Game-selector buttons missing');
 assert(element('report').innerHTML.includes('Player opportunity intelligence'),'Matchup detail panel missing');
 assert(element('report').innerHTML.includes(data.games[0].game.away),'First matchup team missing');
 assert(element('report').innerHTML.includes('data-market="sog2"'),'Player market filter missing');
 assert(element('report').innerHTML.includes('Why this candidate?'),'Evidence explanations missing');
 assert(element('report').innerHTML.includes('Player evidence legend'),'Player evidence legend is missing');
 assert(element('report').innerHTML.includes('History + matchup aligned'),'Evidence key is incomplete');
 assert(element('report').innerHTML.includes('evidence-icon'),'Candidate icons are missing');
 assert(element('report').innerHTML.includes("This is historical screening, not a hit probability."),'Detailed legend hover text missing');
 assert(element('report').innerHTML.includes('tabindex="0"'),'Legend icons are not keyboard focusable');
 assert(element('report').innerHTML.includes('TOI L5'),'Official deployment column missing');
 assert(element('report').innerHTML.includes('Official all-situations'),'Deployment scope explanation missing');
 assert(element('report').innerHTML.includes('class="player-card"'),'Player card layout missing');
 assert(element('report').innerHTML.includes('class="player-metrics"'),'Compact metrics grouping missing');
 assert(element('report').innerHTML.includes('Opponent context:'),'Opponent statistical context missing');
 assert(element('report').innerHTML.includes('5v5 / PP'),'Situational TOI split missing');
 assert(element('report').innerHTML.includes('Total TOI'),'All-situations TOI missing');
 assert(element('report').innerHTML.includes('momentum-mark'),'Opportunity momentum indicators missing');
 assert(element('report').innerHTML.includes('momentum-readout'),'TOI/PP/shot change strip missing');
 assert(element('report').innerHTML.includes('Opportunity momentum:'),'Detailed momentum evidence missing');
 assert(!element('report').innerHTML.includes('screen-tier'),'Old repeated text badges remain');
 if(data.games[0].review_interest){
   assert(element('choices').innerHTML.includes('interest-dot'),'Evidence badge missing from tiles');
   assert(element('report').innerHTML.includes('Review priority only'),'Evidence caveat missing from detail');
   assert(element('report').innerHTML.includes(data.games[0].review_interest.label),'Detailed evidence label is missing');
 }
 if(data.games[0].last10_form?.away?.length===10){
   const firstTile=element('choices').innerHTML.split('</button>')[0];
   const countTiles=(firstTile.match(/class="formtoken /g)||[]).length;
   const countDetail=(element('report').innerHTML.match(/class="formtoken /g)||[]).length;
   assert.equal(countTiles,10,'Each tile must contain exactly five result chips per team');
   assert.equal(countDetail,20,'Expanded matchup must retain ten result chips per team');
   assert(firstTile.includes('L5 ·'),'Tile form strip must show L5');
   assert(element('report').innerHTML.includes('L10 ·'),'Expanded matchup form must show L10');
 }
 if(data.games[0].team_logos?.away){
   assert(element('choices').innerHTML.includes('data:image/svg+xml;base64,'),'Team logo missing from matchup tiles');
 }
}else{
 assert(element('report').innerHTML.includes('No upcoming'),'No-game state did not render');
}
console.log(`PASS: HTML JavaScript executes; ${data.games_upcoming} games; report rendered; ${html.length} chars`);
