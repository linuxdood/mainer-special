"""Render a self-contained, offline dashboard from a validated collector JSON snapshot.

No private GitHub token or network requests are embedded in the HTML.
"""
import argparse
import html
import json
from pathlib import Path

HTML=r'''<!doctype html>
<html lang="en"><head><meta charset="utf-8"/><meta name="viewport" content="width=device-width,initial-scale=1"/>
<title>Mainer Special · Data Observatory</title>
<style>
:root{color-scheme:dark;--bg:#0a111b;--panel:#111c2b;--panel2:#162437;--line:#2a3a50;--fg:#ecf3fb;--muted:#a4b4c7;--accent:#6cb7fa;--good:#55c7a4;--warn:#e8b15b}
*{box-sizing:border-box}body{background:var(--bg);color:var(--fg);font:14px/1.5 Inter,system-ui,-apple-system,Segoe UI,sans-serif;margin:0}
header{padding:26px clamp(16px,4vw,52px);border-bottom:1px solid var(--line);background:linear-gradient(115deg,#132c40,#0a111b 72%)}
h1{font-size:26px;letter-spacing:-.8px;margin:0 0 4px}h2{font-size:17px;margin:0 0 12px}h3{font-size:14px;margin:0}
small,.muted{color:var(--muted)}main{max-width:1400px;margin:auto;padding:22px clamp(15px,3vw,40px)}
.layout{display:grid;grid-template-columns:minmax(300px,1fr) minmax(300px,1fr);gap:16px}.panel{border:1px solid var(--line);border-radius:14px;background:var(--panel);padding:20px;min-width:0}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:18px}.stat{background:var(--panel);border:1px solid var(--line);padding:15px;border-radius:12px}.stat strong{display:block;font-size:25px}.stat span{font-size:12px;color:var(--muted)}
.toolbar{display:flex;flex-wrap:wrap;gap:10px;margin:16px 0}select,input{background:#1b2a3c;border:1px solid #44556b;border-radius:7px;color:var(--fg);padding:9px;min-width:0;font:inherit}
label{display:flex;gap:8px;align-items:center;flex-wrap:wrap}button{background:#203d59;color:var(--fg);border:1px solid #496987;border-radius:8px;padding:9px 13px;cursor:pointer}
button:hover{background:#275176}button.active{background:#2d678b;border-color:#78b7e6}.teams{display:flex;flex-wrap:wrap;gap:7px}
.team{padding:7px 9px;border:1px solid var(--line);border-radius:7px;background:#172436;color:#d5e1f1;cursor:pointer}.team.active{border-color:var(--accent);color:#fff;background:#244a68}
.pair{display:grid;grid-template-columns:1fr 1fr;gap:13px}.teamcard{border:1px solid var(--line);border-radius:10px;padding:14px;background:var(--panel2)}
.metric{display:grid;grid-template-columns:1fr auto;gap:8px;margin:13px 0 4px;font-size:12px}.metric span:last-child{font-weight:650;font-variant-numeric:tabular-nums}
.track{height:6px;border-radius:5px;background:#28384c;overflow:hidden}.fill{height:100%;background:var(--accent);border-radius:5px}.fill.against{background:#e5a263}
.note{font-size:12px;color:var(--muted);margin:8px 0 0}.alert{background:#322619;color:#efc790;border:1px solid #71522c;padding:10px 12px;border-radius:9px;margin:12px 0}
table{width:100%;border-collapse:collapse;font-size:12px}th{text-align:left;color:var(--muted);font-weight:500}td,th{padding:9px 8px;border-bottom:1px solid var(--line)}td.num{text-align:right;font-variant-numeric:tabular-nums}tr:hover td{background:#19283a}
.tablewrap{overflow-x:auto}.tag{display:inline-block;background:#24394b;color:#b8d5eb;border:1px solid #38546c;padding:2px 6px;border-radius:6px;font-size:11px}
.footer{margin:20px 0;color:var(--muted);font-size:12px}a{color:#9ad1ff}code{font-size:12px}
@media(max-width:940px){.layout{grid-template-columns:1fr}.stats{grid-template-columns:repeat(2,1fr)}}
@media(max-width:560px){.pair{grid-template-columns:1fr}.panel{padding:14px}header{padding:20px 16px}}
</style></head><body>
<header><h1>Mainer Special <span style="color:var(--accent)">/ Data Observatory</span></h1>
<div class="muted" id="headerLine">Offline tactical & player-history research • Historical results, not bets</div></header>
<main>
<div class="stats" id="stats"></div>
<div class="panel" style="margin-bottom:16px">
<h2>Team 5v5 tactical comparison</h2>
<div class="toolbar">
<label>Team A <select id="teamA"></select></label><label>Team B <select id="teamB"></select></label>
<label>Window <select id="window"><option value="l5">Last 5</option><option value="l10" selected>Last 10</option></select></label>
</div>
<div class="pair" id="comparison"></div>
<p class="note">Rates use summed 5-on-5 ice time. Both team charts use the same fixed absolute scales. A missing rate stays unavailable rather than becoming zero. This compares team trends; it does not calculate a betting edge.</p>
</div>
<div class="layout">
<section class="panel"><h2>All 32 teams · recent 5v5 coverage</h2><p class="note" style="margin-bottom:12px">Select a team to compare it. Team names without complete L10 data are marked.</p><div class="teams" id="teamButtons"></div></section>
<section class="panel"><h2>Player historical consistency</h2>
<div class="toolbar">
<input id="search" type="search" placeholder="Search player name or team" aria-label="Search player name or team"/>
<label>Market <select id="market"><option value="sog2">2+ shots</option><option value="blocks2">2+ blocks</option><option value="points1">1+ point</option><option value="assists1">1+ assist</option></select></label>
<label>Window <select id="playerWindow"><option value="l10" selected>L10</option><option value="l5">L5</option></select></label>
</div><div id="playerCount" class="note"></div>
<div class="tablewrap"><table><thead><tr><th>Player</th><th>Team</th><th class="num">Hits</th><th class="num">Rate</th><th class="num">Avg</th></tr></thead><tbody id="players"></tbody></table></div>
<p class="note">These percentages describe past games only, not future hit probabilities. The collector does not currently supply verified TOI, line deployment, injuries, or odds.</p>
</section></div>
<div class="footer"><strong>Audit:</strong> <span id="audit"></span> · Source <a href="https://moneypuck.com/data.htm">MoneyPuck</a> and <a href="https://github.com/xtheredshirtx/fanduel-player-data/tree/main/NHL">NHL historical logs</a>. Generated locally from the private repository workflow, no account credentials embedded.</div>
</main>
<script id="dataset" type="application/json">__DATA_JSON__</script>
<script>
'use strict';
const DATA=JSON.parse(document.querySelector('#dataset').textContent);
const $=id=>document.getElementById(id);
const teamCodes=Object.keys(DATA.teams).sort();
const metrics=[
['xgf60','xG for / 60',5,false],['xga60','xG against / 60',5,true],
['cf60','Corsi attempts for / 60',100,false],['ca60','Corsi attempts against / 60',100,true],
['ff60','Fenwick attempts for / 60',85,false],['fa60','Fenwick attempts against / 60',85,true],
['hdf60','High-danger shots for / 60',25,false],['hda60','High-danger shots against / 60',25,true]];
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let selectedA='EDM',selectedB='PHI';
function renderTop(){
 const ok=Object.values(DATA.audit.team_5v5_sources).filter(x=>x.status==='ok').length;
 const l10=Object.values(DATA.teams).filter(t=>t.l10!==null).length;
 const stats=[['Players',DATA.players.length],['Skater-game rows',DATA.audit.skater_rows.toLocaleString()],['5v5 source teams',ok+'/32'],['Complete L10 teams',l10+'/32']];
 $('stats').innerHTML=stats.map(x=>'<div class="stat"><strong>'+esc(x[1])+'</strong><span>'+esc(x[0])+'</span></div>').join('');
 $('headerLine').textContent='Season '+DATA.season+' · Snapshot through '+DATA.as_of+' · Historical data only';
 $('audit').textContent=DATA.audit.warnings.length+' source warnings; '+ok+' MoneyPuck team files loaded. Snapshot timestamp '+DATA.audit.generated_at_utc+'.';
}
function teamCard(code){
 const key=$('window').value,team=DATA.teams[code],w=team[key];
 let t='<div class="teamcard"><h3>'+esc(code)+'</h3><p class="note">Last 5v5 game: '+esc(team.last_date||'unavailable')+' · '+esc(team.available_games)+' source games</p>';
 if(!w)return t+'<div class="alert">Incomplete '+esc(key.toUpperCase())+' window. No tactical rates shown.</div></div>';
 t+='<div class="note">Coverage: '+w.games+' games · '+esc(w.first_date)+' to '+esc(w.last_date)+'</div>';
 for(const [field,label,max,against] of metrics){
   const val=w[field],usable=typeof val==='number'&&Number.isFinite(val);
   t+='<div class="metric"><span>'+label+'</span><span>'+(usable?val.toFixed(2):'Unavailable')+'</span></div>';
   t+='<div class="track"><div class="fill'+(against?' against':'')+'" style="width:'+(usable?Math.min(100,val/max*100):0)+'%"></div></div>';
 }
 const fmt=x=>typeof x==='number'?(x*100).toFixed(1)+'%':'—';
 t+='<p class="note">xG share '+fmt(w.xg_share)+' · Corsi share '+fmt(w.corsi_share)+' · Fenwick share '+fmt(w.fenwick_share)+'</p></div>';
 return t;
}
function renderTeams(){
 $('comparison').innerHTML=teamCard(selectedA)+teamCard(selectedB);
 $('teamButtons').innerHTML=teamCodes.map(c=>'<button class="team'+(c===selectedA||c===selectedB?' active':'')+'" data-code="'+esc(c)+'">'+esc(c)+(DATA.teams[c].l10?'':' *')+'</button>').join('');
 $('teamButtons').querySelectorAll('button').forEach(b=>b.onclick=()=>{selectedB=b.dataset.code;$('teamB').value=selectedB;renderTeams()});
}
function renderPlayers(){
 const search=$('search').value.trim().toLowerCase();
 const market=$('market').value,key=$('playerWindow').value;
 const rows=DATA.players.filter(p=>(p.player+' '+p.latest_team).toLowerCase().includes(search))
 .map(p=>({p,cell:p[key]?.[market]}))
 .sort((a,b)=>(b.cell?.rate??-1)-(a.cell?.rate??-1)||((b.cell?.mean??-1)-(a.cell?.mean??-1))||a.p.player.localeCompare(b.p.player));
 $('playerCount').textContent='Showing '+Math.min(rows.length,120)+' of '+rows.length+' matching skaters. Full window required for a rate.';
 $('players').innerHTML=rows.slice(0,120).map(({p,cell})=>'<tr><td>'+esc(p.player)+'</td><td><span class="tag">'+esc(p.latest_team)+'</span></td><td class="num">'+(cell?cell.hits+'/'+cell.games:'—')+'</td><td class="num">'+(cell?(cell.rate*100).toFixed(0)+'%':'—')+'</td><td class="num">'+(cell?Number(cell.mean).toFixed(2):'—')+'</td></tr>').join('');
}
for(const selector of ['teamA','teamB']){$(selector).innerHTML=teamCodes.map(c=>'<option value="'+esc(c)+'">'+esc(c)+'</option>').join('');}
$('teamA').value=selectedA;$('teamB').value=selectedB;
$('teamA').onchange=e=>{selectedA=e.target.value;renderTeams()};
$('teamB').onchange=e=>{selectedB=e.target.value;renderTeams()};
$('window').onchange=renderTeams;
for(const id of ['search','market','playerWindow'])$(id).addEventListener(id==='search'?'input':'change',renderPlayers);
renderTop();renderTeams();renderPlayers();
</script></body></html>'''

def render(data):
    # No network script execution; safely escape end-script sequences.
    payload=json.dumps(data,separators=(",",":"),ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    return HTML.replace("__DATA_JSON__",payload)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/latest.json")
    p.add_argument("--output",default="dist/Mainer_Special_Data_Observatory.html")
    a=p.parse_args()
    data=json.loads(Path(a.input).read_text(encoding="utf-8"))
    assert data["schema_version"]=="mainer-collector-v1"
    target=Path(a.output);target.parent.mkdir(parents=True,exist_ok=True)
    target.write_text(render(data),encoding="utf-8")
    print(f"Offline dashboard generated: {target} ({target.stat().st_size:,} bytes)")
if __name__=="__main__":
    main()
