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
assert(html.includes('name="mainer-source-revision"'),'Missing traceable Git revision');
assert(!html.includes('__SOURCE_REVISION__'),'Build revision placeholder was not replaced');
assert(html.indexOf('id="choices"')<html.indexOf('id="recent-tactical-pressure"'),'Slate tiles must precede tactical panels');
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
const sandbox={document:{getElementById:element},Date,JSON,Number,String,Array,Object,Math};
vm.createContext(sandbox);
vm.runInContext(executable,sandbox,{timeout:3000,filename:'Mainer_Special_Matchups.inline.js'});
assert(element('intro').innerHTML.includes('Snapshot overview'),'Compact snapshot summary missing');
const majorSections=['section-slate','section-shortlist','section-selected-matchup',
 'contextual-matchup-lens','matchup-interpretation','section-player-intelligence',
 'recent-tactical-pressure','section-validation'];
for(const id of majorSections){
 const pos=html.indexOf('id="'+id+'"');
 const header=html.slice(Math.max(0,pos-120),pos);
 assert(pos>=0 && header.includes('<details open') && header.includes('major-section'),
        'Major section '+id+' must start expanded and be independently collapsible');
}
assert(html.includes('class="major-summary"'),'Major section summary controls missing');
assert(html.includes(':focus-visible'),'Keyboard focus treatment missing for section summary');

assert(element('slate-date').textContent.includes(data.slate_date_eastern),'Slate date not rendered');
assert(html.indexOf('id="match-form"')<html.indexOf('id="contextual-matchup-lens"'),'Selected L10 form must precede flagship lens');
assert(html.indexOf('id="report"')<html.indexOf('id="recent-tactical-pressure"'),'Recent pressure must follow player intelligence');
assert(html.includes('background:linear-gradient(180deg,#aebdc9'),'Lighter contrast-corrected outer canvas missing');
assert(html.includes('td:first-child,.lineups-table td:last-child{width:45%;text-align:center}'),'Lineup half-columns must be centered');
assert(html.includes('.special-team-provenance'),'Per-unit source and observation status should be styled');
if(data.backtest_results){
 assert(element('validation').innerHTML.includes('Prospective screening audit'),'Retrospective audit panel missing');
 assert(element('validation').innerHTML.includes('Verified outcomes'),'Outcome tally missing');
 assert(element('validation').innerHTML.includes('Frozen days'),'Archive count missing');
 assert(element('validation').innerHTML.includes('No odds, calibrated probabilities'),'Audit limitations missing');
 const rate=data.backtest_results.summary.observed_hit_rate;
 if(data.backtest_results.summary.resolved===0){
   assert(rate===null,'No verified outcomes must not have a hit rate');
   assert(element('validation').innerHTML.includes('—'),'No outcomes must show unavailable rate');
 }
}
if(data.games_upcoming){
 assert(element('shortlist').innerHTML.includes('Daily research shortlist'),'Cross-slate shortlist missing');
 const entries=data.slate_shortlist||[];
 const chips=(element('shortlist').innerHTML.match(/class="slate-pick"/g)||[]).length;
 assert.equal(chips,entries.length,'Shortlist must render one row per verified candidate');
 assert(element('shortlist').innerHTML.includes('data-short-market="sog2"'),'Shot event buttons missing');
 assert(element('shortlist').innerHTML.includes('id="shortlist-minimum"'),'Shortlist threshold selector missing');
 assert(entries.length<=8,'Shortlist must remain compact');
 const games=new Map(),markets=new Map(),players=new Set();
 for(const row of entries){
   assert.equal(data.games[row.game_index].game.id,row.game_id,'Shortlist game link incorrect');
   assert.equal(data.games[row.game_index].data_status,'ready','Stale matchup entered shortlist');
   assert(row.l10_games===10&&row.l10_hits>=6,'Shortlist history threshold invalid');
   games.set(row.game_index,(games.get(row.game_index)||0)+1);
   markets.set(row.market,(markets.get(row.market)||0)+1);
   const key=row.team+':'+row.source_player_id;
   assert(!players.has(key),'Duplicate player across markets in shortlist');
   players.add(key);
 }
 assert([...games.values()].every(x=>x<=2),'More than two candidates per game');
 assert([...markets.values()].every(x=>x<=3),'More than three candidates per market');
 if(entries.length){
   assert(element('shortlist').innerHTML.includes('data-shortlist-game="'),'Drill-down controls absent');
   assert(element('shortlist').innerHTML.includes('Inspect matchup'),'Drill-down button missing');
 }
}
if(data.games_upcoming){
 assert(element('choices').innerHTML.includes('button'),'Game-selector buttons missing');
 assert(element('report').innerHTML.includes('Player opportunity intelligence'),'Matchup detail panel missing');
 assert(html.includes('Recent tactical pressure · rolling team results'),'Protected recent tactical pressure heading missing');
 assert(html.includes('Team profile · contextual matchup lens'),'Protected contextual matchup lens heading missing');
 assert(html.includes('Matchup interpretation · evidence-based, not a bet'),'Protected interpretation heading missing');
 assert(element('protected-pressure').innerHTML.includes('all-situations pressure'),'Official all-situations pressure section absent');
 assert(element('protected-pressure').innerHTML.includes('5v5 tactical context'),'Supporting 5v5 pressure analysis absent');
 if(!data.games[0].all_situations_pressure?.away?.l5?.complete){
  assert(element('protected-pressure').innerHTML.includes('No rolling values inferred'),'Missing source should not fabricate pressure data');
 }
 assert(element('protected-lens').innerHTML.includes('lens-pair'),'Contextual team comparison not rendered');
 assert(html.indexOf('id="match-form"')<html.indexOf('id="lineups"'),'Lineups must follow selected matchup form');
 assert(html.indexOf('id="lineups"')<html.indexOf('id="contextual-matchup-lens"'),'Lineups must precede matchup research');
 assert(element('lineups').innerHTML.includes('Lineups · '),'Expandable lineup details missing');
 const verifiedLineup = data.lineup_profiles?.as_of===data.slate_date_eastern &&
   data.lineup_profiles?.teams?.[data.games[0].game.away] &&
   data.lineup_profiles?.teams?.[data.games[0].game.home];
 if(verifiedLineup){
 if(data.lineup_profiles?.status==='observed_previous_game'){
   assert(element('lineups').innerHTML.includes('Observed previous game · not confirmed tonight'),
          'Observed last-game lineup must not be presented as projected tonight');
   assert(element('lineups').innerHTML.includes('daily.hockey'),
          'Observed previous-game lineup source missing');
 }else{
   assert(element('lineups').innerHTML.includes('Projected · not confirmed'),'Projected lineup caution missing');
   assert(element('lineups').innerHTML.includes('NHL.com'),'Official lineup source attribution missing');
 }
 assert(element('lineups').innerHTML.includes('Special teams'),'Special teams heading missing');
 for(const unit of ['PP1','PP2','PK1','PK2'])assert(element('lineups').innerHTML.includes('<strong class="lineup-unit-label">'+unit+'</strong>'),'Special-teams '+unit+' row missing');
 const anyUnit = [data.games[0].game.away, data.games[0].game.home].some(team =>
   data.lineup_profiles.teams[team]?.special_teams?.some(unit => unit?.length));
 if (anyUnit) assert(element('lineups').innerHTML.includes('Observed prior game'),'Historical deployment provenance missing');
 assert(element('lineups').innerHTML.includes('daily.hockey'),'Special-teams source attribution missing');
 assert(element('lineups').innerHTML.includes('not tonight’s confirmed units'),'Special-teams confirmation gate missing');
 assert(element('lineups').innerHTML.includes('Goaltenders'),'Goalie rows missing');
 }else if(data.lineup_profiles?.as_of===data.slate_date_eastern &&
          [data.games[0].game.away,data.games[0].game.home].some(
            t=>data.lineup_profiles?.teams?.[t])){
   assert(element('lineups').innerHTML.includes('Goaltenders'),
          'Available side of partially observed matchup lineup must render');
   assert(element('lineups').innerHTML.includes('Not verified'),
          'Missing opponent details remain unavailable');
 }else{
   assert(element('lineups').innerHTML.includes('No dated, source-verified projected lines'),
          'Missing lineup provenance must fail closed visibly');
 }


 const verifiedCoaches = data.coaching_profiles?.as_of===data.slate_date_eastern &&
   data.coaching_profiles?.teams?.[data.games[0].game.away] &&
   data.coaching_profiles?.teams?.[data.games[0].game.home];
 if(verifiedCoaches){
 assert(element('protected-interpretation').innerHTML.includes('Coaching systems · sourced matchup intelligence'),'Sourced coaching analysis missing');
 assert(element('protected-interpretation').innerHTML.includes('Corsi:') || element('protected-interpretation').innerHTML.includes('complete L10 5v5 team profiles unavailable'),'Evidence-gated Corsi explanation missing');
 assert(element('report').innerHTML.includes('id="player-search"'),'Historical candidate search missing');
 assert(element('report').innerHTML.includes('id="player-team"'),'Historical candidate team filter missing');
 assert(element('report').innerHTML.includes('Cross-market opportunities'),'Cross-market intelligence missing');
 assert(element('protected-interpretation').innerHTML.includes('Source: <a href='),'Coaching primary-source links missing');
 assert(element('protected-interpretation').innerHTML.includes('System-versus-system assessment'),'Coaching tactical crossover missing');
 }else{
   assert(element('protected-interpretation').innerHTML.includes('Coaching intelligence requires a source-matched slate.') ||
          element('protected-interpretation').innerHTML.includes('lack verified sources') ||
          element('protected-interpretation').innerHTML.includes('coaching profile unavailable.'),
          'Missing coach verification must be clearly disclosed');
 }


 assert(element('report').innerHTML.includes(data.games[0].game.away),'First matchup team missing');
 assert(element('report').innerHTML.includes('data-market="sog2"'),'Player market filter missing');
 assert(element('report').innerHTML.includes('Why this candidate?'),'Evidence explanations missing');
 assert(element('report').innerHTML.includes('Player evidence legend'),'Player evidence legend is missing');
 assert(element('report').innerHTML.includes('History + matchup aligned'),'Evidence key is incomplete');
 assert(element('report').innerHTML.includes('evidence-icon'),'Candidate icons are missing');
 assert(element('report').innerHTML.includes("This is historical screening, not a hit probability."),'Detailed legend hover text missing');
 assert(element('report').innerHTML.includes('tabindex="0"'),'Legend icons are not keyboard focusable');
 assert(element('report').innerHTML.includes('TOI L5'),'Official deployment column missing');
 if(!data.review_only && !data.hobby_release){
 assert(element('report').innerHTML.includes('Official all-situations'),'Deployment scope explanation missing');
 assert(element('report').innerHTML.includes('class="player-card"'),'Player card layout missing');
 assert(element('report').innerHTML.includes('class="player-metrics"'),'Compact metrics grouping missing');
 assert(element('report').innerHTML.includes('Opponent context:'),'Opponent statistical context missing');
 assert(element('report').innerHTML.includes('5v5 / PP'),'Situational TOI split missing');
 assert(element('report').innerHTML.includes('Total TOI'),'All-situations TOI missing');
 assert(element('report').innerHTML.includes('momentum-mark'),'Opportunity momentum indicators missing');
 assert(element('report').innerHTML.includes('momentum-readout'),'TOI/PP/shot change strip missing');
 assert(element('report').innerHTML.includes('Opportunity momentum:'),'Detailed momentum evidence missing');
 }else if(data.hobby_release){
  assert(data.games.every(x=>['ready','stale_or_incomplete','incomplete'].includes(x.data_status)),
         'Hobby review must preserve actual data status');
  assert(element('review-only-warning').textContent.includes('HOBBY BRIEFING'),
         'Hobby partial research warning missing');
 }else{
  assert.equal(data.publication_ready,false,'Incomplete source review must not be publish-ready');
  assert((data.slate_shortlist||[]).length===0,'Source-only review must not invent shortlist leads');
  assert(data.games.every(x=>x.data_status==='incomplete'),'Incomplete slate must not masquerade as ready');
  assert(data.games.every(x=>Object.values(x.player_opportunities||{}).every(rows=>Array.isArray(rows)&&rows.length===0)),
         'Source-only review may not invent player opportunities');
  assert(element('review-only-warning').textContent.includes('UNPUBLISHED SOURCE-COVERAGE REVIEW'),
         'Nonpublishing warning missing');
 }
 assert(!element('report').innerHTML.includes('screen-tier'),'Old repeated text badges remain');
 if(data.games[0].review_interest){
   assert(element('choices').innerHTML.includes('interest-dot'),'Evidence badge missing from tiles');
   assert(element('match-form').innerHTML.includes('Review priority only'),'Evidence caveat missing from detailed matchup');
   assert(element('match-form').innerHTML.includes(data.games[0].review_interest.label),'Detailed evidence label is missing');
 }
 if(data.games[0].last10_form?.away?.length===10){
   const firstTile=element('choices').innerHTML.split('</button>')[0];
   const countTiles=(firstTile.match(/class="formtoken /g)||[]).length;
   const countDetail=(element('match-form').innerHTML.match(/class="formtoken /g)||[]).length;
   assert.equal(countTiles,10,'Each tile must contain exactly five result chips per team');
   assert.equal(countDetail,20,'Expanded matchup must retain ten result chips per team');
   assert(firstTile.includes('L5 ·'),'Tile form strip must show L5');
   assert(element('match-form').innerHTML.includes('L10 ·'),'Expanded matchup form must show L10');
 }
 if(data.games[0].team_logos?.away){
   assert(element('choices').innerHTML.includes('data:image/svg+xml;base64,'),'Team logo missing from matchup tiles');
 }
}else{
 assert(element('report').innerHTML.includes('No upcoming'),'No-game state did not render');
}
if(data.games_upcoming){
 assert(element('lineups').innerHTML.includes('major-section panel lineups-section" open'),
        'Lineups must start expanded');
 // Re-rendering player filters or changing matchups must not reopen a read/collapsed lineup.
 element('lineups').querySelector=()=>({open:false});
 vm.runInContext('render()',sandbox,{timeout:3000});
 assert(!element('lineups').innerHTML.includes('major-section panel lineups-section" open'),
        'Collapsed lineup lost its state after a matchup re-render');
}
console.log(`PASS: HTML JavaScript executes; ${data.games_upcoming} games; report rendered; ${html.length} chars`);
