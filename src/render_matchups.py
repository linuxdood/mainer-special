"""Render a private offline matchup screen from NHL schedule and tactical feeds."""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from urllib.parse import urlsplit

HTML='''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mainer Special | Matchup Screen</title><meta name="mainer-source-revision" content="__SOURCE_REVISION__"><style>
:root{color-scheme:dark;font:15px/1.5 system-ui,Arial;background:#b5c2ce;color:#e9f2fb}
body{background:linear-gradient(180deg,#aebdc9 0%,#c5cdd5 42%,#b8c5d0 100%);min-height:100vh}
*{box-sizing:border-box}body{margin:0}header{padding:23px max(20px,calc((100vw - 1120px)/2));border-bottom:1px solid #304154;background:#132232}main{max-width:1360px;margin:auto;padding:15px 20px}
h1{font-size:25px;margin:0}h2{font-size:18px;margin:0 0 10px}h3{font-size:15px;margin:0 0 8px}p{margin:6px 0}
.muted{color:#adbbcd}.panel{border:1px solid #344558;border-radius:12px;padding:18px;background:#132031;margin:14px 0}
.games{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:9px;margin:14px 0}
.games button{min-width:0;text-align:left;padding:11px}
.games .teams-tile{margin:0 0 6px}.games .club{font-size:15px;gap:4px}.games .club img{width:27px;height:27px}
.games .formline{margin:5px 0;gap:3px;flex-wrap:nowrap;white-space:nowrap}.games .formlabel{font-size:11px;min-width:74px}
.games .formtoken{width:17px;height:17px;font-size:10px;border-radius:3px}
.games .formmissing{font-size:11px}
button{padding:9px 12px;background:#1c334b;border:1px solid #43607e;border-radius:8px;color:#e9f2fb;cursor:pointer}
button.active{background:#2e587d;border-color:#8ccafa}
.kpis,.cards{display:grid;grid-template-columns:1fr 1fr;gap:12px}.card{border:1px solid #35495f;background:#192a3c;padding:15px;border-radius:9px}
.badge{font-size:12px;color:#b8d1e8;border:1px solid #47617b;padding:3px 6px;border-radius:6px}.warn{color:#edc484}
.teams-tile{display:flex;align-items:center;gap:8px;justify-content:space-between;margin:7px 0}
.club{display:flex;align-items:center;gap:9px;min-width:0;font-weight:700;font-size:18px}
.club img{width:42px;height:42px;object-fit:contain;flex-shrink:0}
.club.road{flex-direction:row-reverse}.versus{font-size:12px;color:#9bb0c4}
.formline{display:flex;flex-wrap:wrap;gap:4px;margin:8px 0 12px;align-items:center}
.formlabel{font-size:12px;color:#a4bbcb;margin-right:3px}
.formtoken{display:inline-flex;align-items:center;justify-content:center;font-size:11px;width:24px;height:23px;border-radius:5px;font-weight:750}
.formtoken.W{background:#214b3f;color:#79e9bc}.formtoken.L{background:#562c33;color:#ffc0cb}.formtoken.OTL{background:#544527;color:#ffe6a3}
.formmissing{font-size:12px;color:#bbcad9}
.interest{display:inline-flex;align-items:center;gap:6px;padding:4px 8px;border:1px solid #436078;border-radius:7px;font-size:12px;font-weight:650;white-space:nowrap;background:#1b3346;color:#d1e0ed}
.interest.strong{color:#91e4b9;background:#19382f;border-color:#396c55}
.interest.mixed{color:#f0cf91;background:#393126;border-color:#756343}
.interest.watch{color:#9bd0f5;background:#1a354a;border-color:#3b6380}
.interest.neutral,.interest.unavailable{color:#b3c1ce;background:#22303c;border-color:#435364}
.interest-dot{width:7px;height:7px;flex:none;border-radius:50%;background:currentColor}
.interest.strong .interest-dot{animation:interest-pulse 2.8s ease-in-out infinite}
.interest-detail{margin:14px 0 0;padding:12px;border:1px solid #354b5f;border-radius:9px;background:#17283a}
.interest-detail ul{margin:8px 0;padding-left:19px}
.games .interest{font-size:11px;margin-top:7px;padding:3px 7px}
@keyframes interest-pulse{0%,100%{opacity:.45;transform:scale(.85)}50%{opacity:1;transform:scale(1.15)}}
@media(prefers-reduced-motion:reduce){.interest.strong .interest-dot{animation:none}}

table{border-collapse:collapse;width:100%;font-size:13px}th,td{text-align:left;padding:7px;border-bottom:1px solid #304154}th{color:#b9c9da}td.num{text-align:right;font-variant-numeric:tabular-nums}
.small{font-size:13px}.scroll{overflow-x:auto}.stat{display:inline-block;min-width:90px;padding:7px;background:#1a324a;border-radius:7px;margin:4px 6px 4px 0}
.market-tools{display:flex;align-items:center;flex-wrap:wrap;gap:6px;margin:12px 0}
.market-tools button{font-size:12px;padding:6px 10px}
.market-tools button.active{background:#2e587d;border-color:#8ccafa}
.player-name{font-weight:650;display:flex;align-items:center;gap:7px;white-space:nowrap}
.evidence-icon{display:inline-flex;align-items:center;justify-content:center;width:19px;height:19px;flex:none;border:1px solid #4d6076;border-radius:5px;font-size:13px;line-height:1;color:#c4d6e7;background:#233344}
.evidence-icon.aligned{color:#91e4b9;background:#19382f;border-color:#396c55}
.evidence-icon.history{color:#a8cee8;background:#1a3448;border-color:#41627c}
.evidence-icon.context{color:#d4c1ea;background:#342e46;border-color:#635176}
.evidence-icon.mixed{color:#e0c494;background:#393126;border-color:#756343}
.evidence-legend{display:flex;gap:10px 14px;align-items:center;flex-wrap:wrap;margin:6px 0 14px;color:#b5c4d5;font-size:12px}
.legend-item{display:inline-flex;align-items:center;gap:6px;white-space:nowrap}
.candidate-detail{margin:6px 0;font-size:12px;max-width:440px}
.candidate-detail summary{cursor:pointer;color:#94caff}
.candidate-detail ul{padding-left:16px;margin:5px 0}
.candidate-detail .caution{color:#e8bf8b}
.player-list{display:grid;gap:9px}
.player-card{background:#192a3b;border:1px solid #364a5c;border-radius:9px;padding:12px;min-width:0}
.player-card:hover{border-color:#56728b}
.player-card-top{display:flex;align-items:center;justify-content:space-between;gap:8px;min-width:0;margin-bottom:9px}
.player-card .player-name{font-size:15px;min-width:0;white-space:normal}
.player-market{font-size:11px;font-weight:650;white-space:nowrap;color:#b9d4e8;background:#20384c;border:1px solid #395671;padding:3px 7px;border-radius:5px}
.player-metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px}
.player-metric{min-width:0;background:#122334;border:1px solid #2b4357;border-radius:6px;padding:7px 6px}
.player-metric-label{font-size:10px;color:#94abc0;letter-spacing:.025em;text-transform:uppercase;white-space:nowrap}
.player-metric-value{font-size:13px;font-weight:700;font-variant-numeric:tabular-nums;margin-top:1px;line-height:1.4}
.player-metric .muted{font-size:11px}
.player-card-footer{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-wrap:wrap;margin-top:8px;color:#99b2c7;font-size:11px}
.player-card .candidate-detail{margin:8px 0 0;border-top:1px solid #304559;padding-top:7px;max-width:none}
.player-card .candidate-detail summary{font-size:12px}
.player-card .candidate-detail[open]{padding-bottom:4px}
.momentum-mark{display:inline-flex;align-items:center;gap:5px;padding:3px 7px;border:1px solid #445b6e;border-radius:5px;background:#223244;color:#b7c9da;font-size:11px;font-weight:650;white-space:nowrap}
.momentum-mark.rising{color:#93e6bc;border-color:#41745c;background:#1a3a30}
.momentum-mark.declining{color:#f1adaf;border-color:#815055;background:#3e252c}
.momentum-mark.stable{color:#a9c9e7;border-color:#466784;background:#1b3449}
.momentum-mark.mixed{color:#f2d4a0;border-color:#7e6845;background:#403527}
.momentum-mark.unavailable{color:#b3c1ce;background:#25313e}
.momentum-readout{font-size:11px;color:#b5c7d7;margin-top:7px;line-height:1.5}
.momentum-readout span{display:inline-block;margin-right:11px;white-space:nowrap}
.slate-brief{margin:16px 0 18px;padding:18px;border:1px solid #425b70;border-radius:12px;background:#132438}
.slate-brief-head{display:flex;align-items:flex-start;justify-content:space-between;flex-wrap:wrap;gap:12px;margin-bottom:12px}
.slate-brief-head h2{margin-bottom:4px}.slate-brief-head p{max-width:750px}
.slate-brief-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(245px,1fr));gap:9px}
.slate-pick{min-width:0;background:#1b3044;border:1px solid #344e65;border-radius:9px;padding:12px}
.slate-pick-top{display:flex;justify-content:space-between;align-items:center;gap:8px;margin-bottom:8px}
.slate-pick-name{display:flex;align-items:center;gap:7px;min-width:0;font-size:14px;font-weight:700}
.slate-pick-game{color:#a8bfd2;font-size:11px;white-space:nowrap}
.slate-pick-meta{display:flex;flex-wrap:wrap;gap:6px 12px;margin:8px 0;color:#afc3d5;font-size:12px}
.slate-pick-footer{display:flex;justify-content:space-between;align-items:center;gap:8px;flex-wrap:wrap;margin-top:8px}
.slate-pick button{font-size:12px;padding:6px 9px;background:#24415b}
.slate-help{margin-top:12px;font-size:12px;color:#a9bdcf;line-height:1.5}
.slate-empty{font-size:13px;color:#a9bdcf;padding:12px;background:#192b3e;border-radius:7px}
.backtest-strip{background:#152637;border:1px solid #3d536a;border-radius:10px;padding:14px 17px;margin:12px 0}
.backtest-head{display:flex;align-items:center;justify-content:space-between;gap:10px;flex-wrap:wrap}
.backtest-grid{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:8px;margin:12px 0}
.backtest-stat{border-radius:7px;background:#1d3043;border:1px solid #344b61;padding:9px}
.backtest-number{font-size:19px;font-weight:730;font-variant-numeric:tabular-nums}
.backtest-label{color:#abc1d5;font-size:11px}
.backtest-strip details{font-size:13px}
.backtest-strip summary{cursor:pointer;color:#a8d4f2}
.backtest-markets{display:flex;gap:10px;flex-wrap:wrap;margin:10px 0}
.backtest-markets span{font-size:12px;color:#b9c9dc}
.backtest-results{overflow-x:auto;max-height:290px;overflow-y:auto;margin-top:9px}
.backtest-results table{min-width:590px;font-size:12px}
.backtest-results .hit{color:#8be1b4}.backtest-results .miss{color:#eda9af}
.backtest-results .pending,.backtest-results .unverified{color:#b6c6d6}
@media(max-width:620px){.backtest-grid{grid-template-columns:repeat(2,minmax(0,1fr))}}



@media(max-width:900px){.cards{grid-template-columns:1fr}}
@media(max-width:620px){.kpis{grid-template-columns:1fr}.player-metrics{grid-template-columns:repeat(2,minmax(0,1fr))}}

/* v2 consolidation: source-gated, preview-preserved intelligence */
.consolidated-section{margin:14px 0}.lens-pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px}
.lens-panel{background:#172a3c;border:1px solid #35495f;border-radius:10px;padding:13px;min-width:0}
.lens-metric{margin-top:11px}.lens-metric-title{display:flex;justify-content:space-between;gap:7px;font-size:13px}
.lens-metric-title span{color:#b8c9d8}.lens-meter{height:7px;border-radius:6px;background:#2b3d51;margin-top:5px;overflow:hidden}
.lens-meter-fill{height:100%;background:#71b7e8;border-radius:6px}
.lens-panel:nth-child(2) .lens-meter-fill{background:#e5b777}
.consolidated-verdict{border:1px solid #456078;border-radius:9px;padding:13px;background:#172c3d}
.consolidated-verdict li{margin:5px 0}.coach-status{border-left:3px solid #e5b777;background:#2d291f;padding:10px 12px;margin-top:11px;font-size:12px}
@media(max-width:680px){.lens-pair{grid-template-columns:1fr}}

/* v2.1 — denser editorial layout, not a new data schema */
header{padding:13px max(20px,calc((100vw - 1320px)/2));background:#101b29}
header h1{font-size:23px}
#intro{padding:10px 14px;margin:8px 0 12px;background:#152435}
#intro p{display:inline;margin-left:12px}
.slate-head{display:flex;align-items:center;justify-content:space-between;gap:10px;margin:12px 0 6px;flex-wrap:wrap;color:#14283d}
.slate-head .muted{color:#345066}
.slate-head .badge{background:#dde7ee;color:#23394e;border:1px solid #92a8ba}
#build-provenance{color:#233b50}
.lineups-section{margin:10px 0;padding:13px 16px}
.lineups-section>summary{font-weight:750;font-size:15px;cursor:pointer;list-style:revert}
.lineups-legend{display:flex;gap:8px;align-items:center;flex-wrap:wrap;margin:10px 0;color:#afc5d6;font-size:12px}
.lineups-legend a{color:#9bd0f4;text-decoration:underline}
.lineups-table{width:100%;border-collapse:collapse;table-layout:fixed}
.lineups-table th{padding:7px 10px;font-size:12px;text-align:left;background:#20364a}
.lineups-table th:nth-child(3){text-align:center}
.lineups-table td{padding:8px 10px;font-size:13px;border-bottom:1px solid #30495e;vertical-align:top}
.lineups-table td:first-child,.lineups-table td:last-child{width:45%;text-align:center}
.lineups-table td:last-child{text-align:center}
.lineups-table td:nth-child(2){text-align:center;white-space:nowrap;color:#d2e6f6;font-size:11px;font-weight:700;width:10%}
.lineups-table tr:hover td{background:#1d3145}
.lineups-section .lineups-heading{background:#275571;color:#fff;font-weight:800;letter-spacing:.09em;text-transform:uppercase}
.lineups-section .lineups-heading td{text-align:center;padding:8px;color:#fff;font-size:14px;font-weight:800;border-top:2px solid #76c6ed}
.lineup-unit-label{display:inline-block;min-width:2.5em;padding:1px 4px;border:1px solid #6097b7;border-radius:4px;background:#244d65;color:#f0f9ff;font-size:12px;font-weight:800;line-height:1.4}
.lineups-section .empty-roster{color:#e4c99c;font-size:13px}
@media(max-width:650px){.lineups-table td{font-size:12px;padding:8px 5px}.lineups-table td:nth-child(2){font-size:10px}}
.coach-intel{font-size:14px;margin:13px 0 2px;border:1px solid #48617a;border-radius:10px;background:#172b3d;padding:13px}
.coach-grid{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:10px;margin:8px 0}
.coach-profile{background:#1b3347;border:1px solid #3f5870;border-radius:8px;padding:12px}
.coach-profile h4{margin:0 0 5px;font-size:13px;color:#dcebf6}
.coach-style{font-size:12px;color:#9ed1ed;font-weight:650;margin:3px 0 7px}
.coach-profile p{font-size:12px;margin:7px 0;color:#d3dfed}
.coach-source{font-size:11px;color:#b4cfdf}
.coach-source a{color:#9ad2fb;text-decoration:underline;text-underline-offset:3px}
.coach-tactical-crossover{margin:9px 0;background:#102434;border:1px solid #34536a;border-radius:8px;padding:11px;font-size:12px}
@media(max-width:750px){.coach-grid{grid-template-columns:1fr}}
.slate-head h2{margin:0}.slate-head .small{font-size:12px}
.games{grid-template-columns:repeat(auto-fit,minmax(245px,1fr));margin:6px 0 10px;gap:8px}
.games button{padding:9px 11px;border-radius:9px}
.games .formline{margin:3px 0}.games .interest{margin-top:5px}
.panel.consolidated-section{margin:9px 0;padding:14px}
.slate-brief{padding:13px 15px;margin:10px 0;border-color:#354e65}
.shortlist-toolbar{display:flex;flex-wrap:wrap;align-items:center;gap:6px;margin:8px 0}
.shortlist-toolbar button{padding:5px 9px;font-size:12px}
.shortlist-toolbar button.active{border-color:#8ccafa;background:#285070}
.shortlist-toolbar select,.research-controls select,.research-controls input{color:#e9f2fb;background:#1b3043;border:1px solid #43607e;border-radius:7px;padding:6px 8px;font-size:12px}
.shortlist-table{width:100%;border-collapse:collapse}
.shortlist-table th,.shortlist-table td{padding:8px 9px;font-size:12px}
.shortlist-table button{padding:5px 8px;font-size:11px}
.shortlist-table .slate-pick{background:transparent;border:0;border-bottom:1px solid #344c61}
.shortlist-table .slate-pick:hover{background:#213548}
.shortlist-table .slate-pick-name{font-size:13px}
.shortlist-table .slate-pick-meta{margin:0}
.research-controls{display:flex;align-items:center;gap:7px;flex-wrap:wrap;margin:7px 0 12px}
.research-controls input{flex:1;min-width:120px}
.research-controls select{max-width:220px}
.research-count{font-size:12px;color:#adbbcd;margin:6px 0}
.crossmarket-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(225px,1fr));gap:8px}
.crossmarket-item{padding:11px;border-radius:9px;background:#192b3d;border:1px solid #354b60}
.crossmarket-item p{font-size:12px;color:#b9c9da}
#build-provenance{display:block;margin:15px 0}
@media(max-width:720px){main{padding:12px}.shortlist-table{min-width:650px}.shortlist-scroll{overflow-x:auto}.research-controls select{flex:1}}

.matchup-summary{padding:12px 16px;margin:10px 0}.matchup-summary .teams-tile{margin:0 0 6px}
.matchup-summary .formline{margin:5px 0}
.team-deepdive{border-top:1px solid #31475a;padding-top:8px;margin-top:8px}
.team-deepdive summary{cursor:pointer;color:#9bcefb;font-size:13px}
.team-deepdive .kpis{margin-top:10px}
.tactical-evidence{border-top:1px solid #3a5064;margin-top:12px;padding-top:12px}
.tactical-readout{border-radius:8px;background:#142738;border:1px solid #2d465c;margin:8px 0;padding:11px;font-size:13px}
.tactical-readout ul{margin:6px 0;padding-left:19px}.tactical-readout li{margin:5px 0}
.special-team-row td{padding-top:11px;padding-bottom:11px;background:#162c3e}
.special-team-row td:nth-child(2){font-size:13px;color:#e1f1fc}
.special-team-names{font-size:13px;line-height:1.6;max-width:370px;margin:auto}
.special-team-provenance{font-size:11px;color:#b4c9d9;margin-top:5px;line-height:1.4}
.special-team-provenance a{color:#9cd8ff;text-decoration:underline}
.status-observed{color:#a7deb9}.status-projected{color:#f4d18b}
.st-player-evidence{display:flex;flex-wrap:wrap;gap:5px;margin-top:8px;font-size:11px}
.st-player-role{display:inline-block;border:1px solid #456078;border-radius:5px;background:#152b3c;color:#c6ddeb;padding:3px 6px}
.st-player-role a{color:#9cd8ff;text-decoration:underline}

/* v2.6 research workflow: independent, expanded-by-default major sections.
   Native details retain the user's read/collapse state across matchup renders. */
.major-section{margin:10px 0;border:1px solid #354b60;border-radius:11px;background:#132031;overflow:clip}
.major-section.panel{padding:0}
.major-section .major-summary{display:flex;align-items:center;justify-content:space-between;gap:12px;cursor:pointer;padding:13px 16px;list-style:none;user-select:none;min-height:47px}
.major-section .major-summary::-webkit-details-marker{display:none}
.major-section .major-summary::after{content:"";display:block;flex:none;width:8px;height:8px;margin:0 2px 4px 5px;border-right:2px solid #a8cbdf;border-bottom:2px solid #a8cbdf;transform:rotate(45deg);transition:transform .15s ease,margin .15s ease}
.major-section:not([open]) .major-summary::after{transform:rotate(-45deg);margin-bottom:0}
.major-section .major-summary:hover{background:#1b3043}
.major-section .major-summary:focus-visible{outline:2px solid #9bd0f4;outline-offset:-3px;border-radius:10px}
.major-section .major-summary h2{margin:0;font-size:16px;line-height:1.4}
.major-section .major-content{padding:0 14px 13px}
.major-section:not([open]){background:#192a3b;border-color:#435c70}
.major-section:not([open]) .major-summary h2{color:#b9c9d8}
.major-section .major-content > :first-child{margin-top:0}
.major-section .major-content > :last-child{margin-bottom:0}
.major-section .major-content > .panel,
.major-section .major-content > div > .panel,
.major-section .major-content > div > .slate-brief,
.major-section .major-content > div > .backtest-strip{margin:0;padding:0;border:0;background:transparent;border-radius:0}
.major-section.slate-overview{background:transparent;border:0;overflow:visible}
.major-section.slate-overview .major-summary{padding:6px 13px;border-radius:9px;background:#dce6ee;color:#162a3c}
.major-section.slate-overview .major-summary:hover{background:#e9f0f6}
.major-section.slate-overview .major-summary::after{border-color:#34516b}
.major-section.slate-overview:not([open]) .major-summary h2{color:#254057}
.major-section.slate-overview .major-content{padding:0}
.major-section.slate-overview .major-summary .muted{color:#345066}
.major-section.slate-overview .major-summary .badge{color:#23394e}
/* These titles appear in the section headers; avoid repeating them below. */
#section-shortlist #shortlist .slate-brief-head h2,
#section-player-intelligence #report > .panel > h2,
#section-validation #validation .backtest-head > strong{display:none}
#section-shortlist #shortlist .slate-brief-head{margin-bottom:7px}
.lineups-section.major-section{padding:0;margin:10px 0}
.lineups-section.major-section > .major-summary{font-size:16px;list-style:none}
.lineups-section.major-section > .major-summary h2{margin:0}
.lineups-section.major-section > .major-content{padding:0 15px 14px}
@media(prefers-reduced-motion:reduce){.major-summary::after{transition:none!important}}
@media(max-width:620px){.major-section .major-summary{padding:11px 12px}.major-section .major-content{padding:0 10px 11px}.major-section.slate-overview .major-summary{flex-wrap:wrap}}
.feed-unverified .major-section,.feed-unverified #lineups,.feed-unverified #intro,.feed-unverified #review-only-warning{display:none!important}
</style></head><body class="__BODY_CLASS__">
<header><h1>Mainer Special <span style="color:#72b8ef">/ Matchups</span></h1><div class="muted" id="meta"></div></header>
<main><div id="feed-status" class="panel small" role="status" aria-live="polite" hidden></div><div id="intro" class="panel"></div><div id="coverage-status" class="panel small" hidden aria-label="Observed research coverage"></div><div id="review-only-warning" class="panel warn small" hidden role="status"></div>
<details open class="major-section slate-overview" id="section-slate"><summary class="major-summary slate-head"><div><h2>Slate overview</h2><span class="small muted">Verified team form · oldest to newest · L5 on tiles, L10 in selected matchup</span></div><span class="badge" id="slate-date"></span></summary><div class="major-content"><div id="choices" class="games"></div></div></details>
<details open class="major-section" id="section-shortlist"><summary class="major-summary"><h2>Daily research shortlist</h2></summary><div class="major-content"><div id="shortlist"></div></div></details>
<details open class="major-section" id="section-selected-matchup"><summary class="major-summary"><h2>Selected matchup · team form</h2></summary><div class="major-content"><div id="match-form"></div></div></details>
<div id="lineups"></div>
<details open class="major-section panel consolidated-section" id="contextual-matchup-lens"><summary class="major-summary"><h2>Team profile · contextual matchup lens</h2></summary><div class="major-content"><p class="small muted">Verified 5v5 L10 with common visual scales. Higher conceded rates indicate more opponent opportunity.</p><div id="protected-lens"></div></div></details>
<details open class="major-section panel consolidated-section" id="matchup-interpretation"><summary class="major-summary"><h2>Matchup interpretation · evidence-based, not a bet</h2></summary><div class="major-content"><div id="protected-interpretation"></div></div></details>
<details open class="major-section" id="section-player-intelligence"><summary class="major-summary"><h2>Player opportunity intelligence</h2></summary><div class="major-content"><div id="report"></div></div></details>
<details open class="major-section panel consolidated-section" id="recent-tactical-pressure"><summary class="major-summary"><h2>Recent tactical pressure · rolling team results</h2></summary><div class="major-content"><p class="small muted">Official all-situations L5/L10 boxscore rates, separately from MoneyPuck 5v5 context. Missing source verification never becomes zero.</p><div id="protected-pressure"></div></div></details>
<details open class="major-section" id="section-validation"><summary class="major-summary"><h2>Prospective screening audit</h2></summary><div class="major-content"><div id="validation"></div></div></details><footer class="small muted" id="build-provenance">Generated from Git revision __SOURCE_REVISION__. Verify this revision before publishing to Sites.</footer>
<div class="muted small">Data: NHL official schedule + MoneyPuck 5v5 team records + historical skater logs. No goalie, injury, line combinations, PP roles, current odds or predictive betting probabilities are verified in this screen.</div></main>
<script type="application/json" id="snapshot">__MATCHUP_DATA__</script>
<script>
const LIVE_FEED_URL=__LIVE_FEED_URL__;
const HOBBY_MODE=__HOBBY_MODE__;
const COVERAGE_REVIEW=__COVERAGE_REVIEW__;
let DATA=JSON.parse(document.getElementById('snapshot').textContent);
if(DATA.hobby_release===true){
 const banner=document.getElementById('review-only-warning');
 banner.hidden=false;
 banner.textContent='HOBBY BRIEFING · Official NHL schedule and only source-backed statistics. Some player, 5v5 and PP/PK research may be incomplete. Missing figures are not zeros or predictions.';
}
if(DATA.review_only===true){
 const banner=document.getElementById('review-only-warning');
 banner.hidden=false;
 banner.textContent='UNPUBLISHED SOURCE-COVERAGE REVIEW · Not a verified daily briefing. Matchups are official; player opportunities, form, 5v5 metrics, lineup units and coaching systems remain unavailable unless independently sourced. Never publish or use for bet decisions.';
}
const esc=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
let selected=0;
const dateFmt=x=>new Date(x).toLocaleString('en-CA',{timeZone:'America/Toronto',hour:'numeric',minute:'2-digit',month:'short',day:'numeric'});
document.getElementById('meta').textContent='Eastern slate '+DATA.slate_date_eastern+' • Source through '+(DATA.historical_games_through||DATA.data_snapshot_as_of)+' • Data collection '+DATA.generated_at_utc;
document.getElementById('intro').innerHTML='<strong>Snapshot overview</strong><span class="small muted" style="margin-left:12px">'+DATA.games_upcoming+' games · '+
 new Set(DATA.games.flatMap(g=>Object.values(g.player_opportunities||{}).flat().map(p=>p.team+':'+p.source_player_id))).size+
 ' screened players · Source through '+esc(DATA.historical_games_through||DATA.data_snapshot_as_of)+'</span>';
const $=x=>document.getElementById(x);
$('slate-date').textContent=DATA.slate_date_eastern+' ET';
function profile(team,code,label){
 const w=team.l10,l5=team.l5;
 if(!w)return '<div class="card"><h3>'+esc(code)+' • '+label+'</h3><p class="warn">Incomplete L10 team profile</p></div>';
 const rows=[['xGF/60','xgf60'],['xGA/60','xga60'],['Corsi for/60','cf60'],['Corsi against/60','ca60'],['Fenwick for/60','ff60'],['Fenwick against/60','fa60'],['High-danger for/60','hdf60'],['High-danger against/60','hda60']];
 return '<div class="card"><h3>'+esc(code)+' • '+label+'</h3><p class="small muted">L10 '+esc(w.first_date||'')+' to '+esc(w.last_date||'')+'</p><div class="scroll"><table><thead><tr><th>5v5 stat</th><th>L5</th><th>L10</th></tr></thead><tbody>'+rows.map(([name,key])=>'<tr><td>'+name+'</td><td>'+(typeof l5?.[key]==='number'?l5[key].toFixed(2):'—')+'</td><td>'+(typeof w?.[key]==='number'?w[key].toFixed(2):'—')+'</td></tr>').join('')+'</tbody></table></div></div>';
}
function logo(code,src,road=false){
 const image=src?'<img src="'+esc(src)+'" alt="'+esc(code)+' team logo" loading="eager">':'';
 return '<div class="club'+(road?' road':'')+'">'+image+'<span>'+esc(code)+'</span></div>';
}
function formstrip(items,code,count=10){
 if(!items||items.length<10)return '<div class="formline"><span class="formlabel">'+esc(code)+' L'+count+'</span><span class="formmissing">Unverified or incomplete</span></div>';
 const subset=items.slice(-count);
 const record={W:0,L:0,OTL:0};
 for(const item of subset)record[item.result]=(record[item.result]||0)+1;
 return '<div class="formline"><span class="formlabel">'+esc(code)+' L'+count+' · '+record.W+'-'+record.L+'-'+record.OTL+'</span>'+
 subset.map(x=>'<span class="formtoken '+esc(x.result)+'" title="'+esc(x.date+' vs '+x.opponent+' · '+x.score+' ('+x.finish+')')+'">'+esc(x.result==='OTL'?'OT':x.result)+'</span>').join('')+'</div>';
}
function interestBadge(info){
 const allowed=['strong','mixed','watch','neutral','unavailable'];
 const level=allowed.includes(info?.level)?info.level:'unavailable';
 const label=info?.label||'Data incomplete';
 return '<span class="interest '+level+'"><span class="interest-dot" aria-hidden="true"></span>'+esc(label)+'</span>';
}
function interestDetail(info){
 if(!info)return '';
 const reasons=(info.reasons||[]).map(x=>'<li>'+esc(x)+'</li>').join('');
 return '<div class="interest-detail">'+interestBadge(info)+
 (reasons?'<ul class="small">'+reasons+'</ul>':'')+
 '<p class="small muted">Review priority only. No sportsbook prices, calibrated win probabilities or expected returns are implied.</p></div>';
}
const playerTierIcons={aligned:'✦',history:'●',context:'◆',mixed:'△'};
const playerTierLabels={aligned:'History + matchup aligned',history:'History-led',context:'Matchup-supported',mixed:'Mixed / monitor'};
const playerTierHelp={
 aligned:"The player recorded at least 8 hits in L10 and 4 in L5. Their team has supportive 5v5 production and the opponent's recent defensive event rate ranks in at least the league's 60th percentile. This is historical screening, not a hit probability.",
 history:"The player recorded at least 8 hits in L10 and 4 in L5, but the opponent or team 5v5 context does not fully agree. Strong recent history alone is not proof of a favorable matchup.",
 context:"The player recorded at least 7 hits in L10 and 3 in L5, with an opponent 5v5 defensive rate in at least the 60th percentile. Team-level weaknesses are not player-specific forecasts.",
 mixed:"The player passed the minimum 6/10 historical threshold, but recent results or team context are weaker or incomplete. Open Why this candidate? for details."
};
function playerTierIcon(tier){
 const safe=Object.prototype.hasOwnProperty.call(playerTierIcons,tier)?tier:'mixed';
 const label=playerTierLabels[safe];
 const help=playerTierHelp[safe];
 return '<span class="evidence-icon '+safe+'" role="img" aria-label="'+esc(label+'. '+help)+'" title="'+esc(help)+'" tabindex="0">'+playerTierIcons[safe]+'</span>';
}
function playerEvidenceLegend(){
 return '<div class="evidence-legend" aria-label="Player evidence legend"><strong>Evidence key</strong>'+
 ['aligned','history','context','mixed'].map(tier=>
 '<span class="legend-item" title="'+esc(playerTierHelp[tier])+'">'+playerTierIcon(tier)+'<span>'+esc(playerTierLabels[tier])+'</span></span>').join('')+'</div>';
}
const labels={sog2:'2+ shots',blocks2:'2+ blocks',points1:'1+ point',assists1:'1+ assist'};
let marketFilter='all';
const momentumNames={rising:'Rising',declining:'Declining',stable:'Stable',mixed:'Mixed',unavailable:'Unavailable'};
const momentumSigns={rising:'↗',declining:'↘',stable:'→',mixed:'↔',unavailable:'·'};
function momentumBadge(info){
 const level=Object.prototype.hasOwnProperty.call(momentumNames,info?.level)?info.level:'unavailable';
 return '<span class="momentum-mark '+level+'" title="'+esc(info?.method||'Observed changes only; not a prediction')+
 '">' + momentumSigns[level]+' '+momentumNames[level]+'</span>';
}
function momentumSummary(info){
 if(!info)return '';
 const labels=[['total_toi','TOI','m'],['pp_toi','PP','m'],['shots','Shots','/g']];
 return '<div class="momentum-readout" title="Recent window minus prior window; unavailable indicators are omitted">'+
 labels.map(([key,name,unit])=>{
   const val=info.changes?.[key];
   return '<span>'+esc(name)+' '+(typeof val==='number'?(val>=0?'+':'')+val.toFixed(1)+unit:'—')+'</span>';
 }).join('')+'</div>';
}
// Historical unit membership is descriptive and never changes candidate ranking.
function specialTeamsForPlayer(p,teamCode){
 const profiles=DATA.lineup_profiles;
 if(profiles?.as_of!==DATA.slate_date_eastern)return [];
 const team=profiles.teams?.[teamCode];
 if(!team||!Array.isArray(team.special_teams))return [];
 const keys=['PP1','PP2','PK1','PK2'];
 return keys.flatMap((key,i)=>{
   const names=team.special_teams[i];
   if(!Array.isArray(names)||!names.includes(p.player))return [];
   const evidence=team.special_teams_evidence?.unit_overrides?.[key]||team.special_teams_evidence;
   if(!evidence?.source_url||!['observed_previous_game','projected'].includes(evidence.scope))return [];
   if(evidence.scope==='observed_previous_game'&&(!evidence.observed_date||evidence.observed_date>=DATA.slate_date_eastern))return [];
   return [{key,scope:evidence.scope,date:evidence.observed_date||null,url:evidence.source_url}];
 });
}
function specialTeamsEvidence(p,teamCode){
 const units=specialTeamsForPlayer(p,teamCode);
 if(!units.length)return '<span class="muted">PP / PK role not verified</span>';
 return units.map(u=>'<span class="st-player-role" title="'+esc(
   (u.scope==='projected'?'Projected unit':'Observed prior-game unit')+
   ' · not confirmed for upcoming game')+'">'+esc(u.key)+' · '+
   (u.scope==='projected'?'Projected':'Observed '+u.date)+
   ' · <a href="'+esc(u.url)+'" target="_blank" rel="noopener noreferrer">Source</a></span>').join(' ');
}
function candidateDetails(p,teamCode){
 const screen=p.screening||{};
 const good=(screen.evidence||[]).map(x=>'<li>'+esc(x)+'</li>').join('');
 const caution=(screen.cautions||[]).map(x=>'<li class="caution">'+esc(x)+'</li>').join('');
 const momentum=p.opportunity_momentum;
 const momentumNotes=momentum?'<li>Opportunity momentum: '+esc(momentum.label)+' ('+
    esc(momentum.notes.join('; '))+'). '+esc(momentum.method)+'</li>':'';
 const usage=p.deployment;
 const units=specialTeamsForPlayer(p,teamCode);
 const roleNotes=units.length?'<li>Historical special-teams reference: '+units.map(u=>
   esc(u.key)+' ('+(u.scope==='projected'?'projected':'observed '+esc(u.date))+')').join('; ')+
   '. See dated source links on the player card. This is not a confirmed next-game role.</li>':
   '<li class="caution">No exact-name, dated PP/PK unit match verified for this player; absence from listed units does not prove zero special-teams time.</li>';
 const situation=usage&&typeof usage.avg_5v5_toi_last5_min==='number'&&
   typeof usage.avg_pp_5v4_toi_last5_min==='number'
   ? '<li>Verified situation split (recent player appearances): 5v5 '+usage.avg_5v5_toi_last5_min.toFixed(1)+
     ' min; power play (5v4) '+usage.avg_pp_5v4_toi_last5_min.toFixed(1)+' min per game ('+
     usage.situational_recent_appearances+' appearances with both values)</li>'
   : '<li class="caution">5v5 versus 5v4 ice-time split unavailable or insufficiently verified</li>';
 const history=usage&&usage.avg_toi_last5_team_games_min!==null
   ? '<li>Official all-situations TOI: '+Number(usage.avg_toi_last5_team_games_min).toFixed(1)+
     ' min over '+usage.recent_5_team_games_appearances+' appearances in the last five TEAM games'+
     (typeof usage.toi_recent_change_min==='number'
       ? ' ('+(usage.toi_recent_change_min>=0?'+':'')+usage.toi_recent_change_min.toFixed(1)+' min vs previous five team games)'
       : '; prior period has insufficient appearances')+'</li>'
   : '<li class="caution">Official player ice time is not available for this screening window</li>';
 return '<details class="candidate-detail"><summary>Why this candidate?</summary><ul>'+good+momentumNotes+history+situation+roleNotes+caution+'</ul>'+
 '<div class="muted">Situational TOI is sourced separately from MoneyPuck and refers only to 5v5 and 5v4, not all forms of even-strength or special-teams play. Ice time does not verify line assignments. Individual historical consistency and team 5v5 context are not a projected player hit rate or betting edge.</div></details>';
}
function deploymentCell(info){
 if(!info||info.recent_5_team_games_appearances<3||
    typeof info.avg_toi_last5_team_games_min!=='number'){
   return '<span class="muted" title="Insufficient verified official TOI coverage">—</span>';
 }
 const delta=info.toi_recent_change_min;
 const trend=typeof delta==='number'
   ? '<div class="muted small" title="Change versus the prior five team games, requiring at least 3 appearances in each period">'+
     (delta>=0?'+':'')+delta.toFixed(1)+'m</div>'
   : '<div class="muted small" title="Insufficient prior game appearances for a reliable comparison">'+info.recent_5_team_games_appearances+'/5 played</div>';
 return '<span title="Official NHL all-situations average TOI across player appearances in the last 5 team games">'+
   info.avg_toi_last5_team_games_min.toFixed(1)+'m</span>'+trend;
}
function situationCell(info){
 if(!info||typeof info.avg_5v5_toi_last5_min!=='number'||
    typeof info.avg_pp_5v4_toi_last5_min!=='number'){
   return '<span class="muted" title="Situational time on ice unavailable or insufficient verified coverage">—</span>';
 }
 return '<span title="MoneyPuck observed per-appearance average 5v5 time on ice / 5v4 power-play time on ice, from recent team-game window">'+
   info.avg_5v5_toi_last5_min.toFixed(1)+' / '+info.avg_pp_5v4_toi_last5_min.toFixed(1)+'m</span>';
}
function playerMetric(label,value,description=''){
 return '<div class="player-metric"'+(description?' title="'+esc(description)+'"':'')+'><div class="player-metric-label">'+esc(label)+'</div>'+
 '<div class="player-metric-value">'+value+'</div></div>';
}
let playerTeam='both', playerMinimum=6, playerSort='l10', playerSearch='', playerShowAll=false;
function roster(items,filter,teamCode){
 const filtered=items.filter(p=>(filter==='all'||p.market===filter)&&p.l10_hits>=playerMinimum&&
 (playerSearch===''||p.player.toLowerCase().includes(playerSearch.toLowerCase())));
 const ordered=filtered.slice().sort((a,b)=>playerSort==='name'?a.player.localeCompare(b.player)
 :playerSort==='l5'?(b.l5_hits??-1)-(a.l5_hits??-1)||b.l10_hits-a.l10_hits
 :b.l10_hits-a.l10_hits||(b.l5_hits??-1)-(a.l5_hits??-1));
 const shown=playerShowAll||filter!=='all'?ordered:ordered.slice(0,12);
 if(!shown.length)return '<p class="muted">No candidates met the historical screening threshold for this market.</p>';
 return '<div class="player-list" role="list">'+shown.map(p=>{
   const tier=p.screening?.tier||'mixed';
   const percentile=typeof p.opponent_league_percentile==='number'?'P'+p.opponent_league_percentile.toFixed(0):'N/A';
   const opponent=esc(p.opponent_5v5_column)+' · '+percentile;
   return '<article class="player-card" role="listitem">'+
     '<div class="player-card-top"><div class="player-name">'+playerTierIcon(tier)+'<span>'+esc(p.player)+'</span></div>'+
     '<span class="player-market">'+esc(labels[p.market]||p.market)+'</span></div>'+
     '<div class="player-metrics">'+
     playerMetric('L10',p.l10_hits+'/'+p.l10_games,'Observed hits in last 10 recorded games')+
     playerMetric('L5',p.l5_hits===null?'—':p.l5_hits+'/'+p.l5_games,'Observed hits in last 5 recorded games')+
     playerMetric('Total TOI',deploymentCell(p.deployment),'Official NHL all-situations average in last 5 team games, with change versus previous five')+
     playerMetric('5v5 / PP',situationCell(p.deployment),'MoneyPuck 5v5 and 5v4 average minutes per player appearance')+
     '</div>'+
     '<div class="player-card-footer"><span title="Opponent recent team 5v5 defensive metric and league percentile">Opponent context: '+opponent+'</span>'+
     momentumBadge(p.opportunity_momentum)+'</div>'+
     '<div class="st-player-evidence">'+specialTeamsEvidence(p,teamCode)+'</div>'+momentumSummary(p.opportunity_momentum)+candidateDetails(p,teamCode)+'</article>';
 }).join('')+'</div>';
}
function marketTabs(){
 return '<div class="market-tools"><span class="muted small">Market</span>'+
 [['all','Top across all'],['sog2','2+ shots'],['blocks2','2+ blocks'],['points1','1+ point'],['assists1','1+ assist']]
 .map(([id,label])=>'<button type="button" data-market="'+id+'" class="'+(marketFilter===id?'active':'')+'">'+esc(label)+'</button>').join('')+
 '</div>';
}
function renderValidation(){
 const bt=DATA.backtest_results;
 if(!bt||bt.schema_version!=='mainer-backtest-v1'){
   $('validation').innerHTML='';
   return;
 }
 const v=bt.summary||{};
 const percent=v.resolved>0&&typeof v.observed_hit_rate==='number'
   ?(v.observed_hit_rate*100).toFixed(1)+'%':'—';
 const count=n=>typeof n==='number'?String(n):'0';
 const grid=[['Frozen days',count(bt.archive_days)],['Verified outcomes',count(v.resolved)],
             ['Observed hits',count(v.hits)],['Hit frequency',percent]];
 const markets=Object.entries(bt.by_market||{}).map(([key,m])=>
  '<span>'+esc(labels[key]||key)+': '+count(m.hits)+'/'+count(m.resolved)+
   (m.resolved>0&&typeof m.observed_hit_rate==='number'?' ('+(m.observed_hit_rate*100).toFixed(0)+'%)':' (not yet measured)')+'</span>').join('');
 const entries=(bt.entries||[]).slice(-30).reverse();
 const rows=entries.map(entry=>
  '<tr><td>'+esc(entry.slate_date_eastern)+'</td><td>'+esc(entry.player)+'</td>'+
  '<td>'+esc(entry.away)+' @ '+esc(entry.home)+'</td><td>'+esc(labels[entry.market]||entry.market)+'</td>'+
  '<td class="'+esc(entry.status)+'">'+esc(entry.status)+'</td>'+
  '<td>'+(typeof entry.actual==='number'?entry.actual:'—')+'</td></tr>').join('');
 $('validation').innerHTML='<section class="backtest-strip"><div class="backtest-head">'+
 '<strong>Prospective screening audit</strong><span class="badge">Historical outcomes only</span></div>'+
 '<p class="small muted">Frozen pregame selections are compared with independently verified final-game records. No odds, calibrated probabilities or profitability claims.</p>'+
 '<div class="backtest-grid">'+grid.map(([label,value])=>
  '<div class="backtest-stat"><div class="backtest-number">'+esc(value)+'</div>'+
  '<div class="backtest-label">'+esc(label)+'</div></div>').join('')+'</div>'+
 '<details><summary>Method and market breakdown</summary><p class="small muted">'+esc(bt.evaluation)+
 '</p><div class="backtest-markets">'+markets+'</div>'+
 '<p class="small muted">Awaiting verification: '+count(v.pending)+
 ' · Unverified player appearances: '+count(v.unverified)+
 '. Excluded from hit-frequency denominator. Small samples are not statistically reliable; results can change as more pregame slates accumulate.</p>'+
 (rows?'<div class="backtest-results"><table><thead><tr><th>ET date</th><th>Player</th><th>Matchup</th><th>Market</th><th>Outcome</th><th>Actual</th></tr></thead><tbody>'+rows+'</tbody></table></div>':'')+
 '</details></section>';
}
let shortlistMarket='all';
let shortlistMinimum=6;
function renderSlateShortlist(){
 const all=DATA.slate_shortlist||[];
 if(!DATA.games.length){$('shortlist').innerHTML='';return;}
 const filtered=all.filter(p=>(shortlistMarket==='all'||p.market===shortlistMarket)&&p.l10_hits>=shortlistMinimum);
 const buttons=[['all','All'],['sog2','Shots'],['blocks2','Blocks'],['points1','Points'],['assists1','Assists']];
 const tabs=buttons.map(([key,label])=>'<button type="button" data-short-market="'+key+'" class="'+(shortlistMarket===key?'active':'')+'">'+label+'</button>').join('');
 const rows=filtered.map(p=>{
   const game=DATA.games[p.game_index];
   if(!game||game.game.id!==p.game_id)return '';
   const l5=typeof p.l5_hits==='number'?p.l5_hits+'/'+p.l5_games:'—';
   const opp=typeof p.opponent_percentile==='number'?'P'+Number(p.opponent_percentile).toFixed(0):'—';
   return '<tr class="slate-pick"><td><div class="slate-pick-name">'+playerTierIcon(p.evidence_tier)+'<span>'+esc(p.player)+'</span></div></td>'+
    '<td>'+esc(p.away)+' @ '+esc(p.home)+'</td><td><span class="player-market">'+esc(labels[p.market]||p.market)+'</span></td>'+
    '<td>'+p.l10_hits+'/'+p.l10_games+'</td><td>'+l5+'</td><td>'+opp+'</td><td>'+momentumBadge({level:p.momentum})+'</td>'+
    '<td><button type="button" data-shortlist-game="'+p.game_index+'" data-shortlist-market="'+esc(p.market)+'">Inspect matchup</button></td></tr>';
 }).join('');
 $('shortlist').innerHTML='<section class="slate-brief"><div class="slate-brief-head"><div><h2>Daily research shortlist</h2>'+
 '<p class="muted small">Slate-wide research leads. The event buttons filter observed candidates; the threshold controls historical L10 hits, not sportsbook lines.</p></div>'+
 '<span class="badge">'+filtered.length+' / '+all.length+' candidates</span></div>'+
 '<div class="shortlist-toolbar" aria-label="Shortlist research event">'+tabs+
 '<label class="small muted" for="shortlist-minimum">L10 minimum</label><select id="shortlist-minimum" aria-label="Minimum historical L10 hits">'+
 [6,7,8,9,10].map(n=>'<option value="'+n+'"'+(shortlistMinimum===n?' selected':'')+'>'+n+'/10</option>').join('')+'</select></div>'+
 (rows?'<div class="shortlist-scroll"><table class="shortlist-table"><thead><tr><th>Player</th><th>Matchup</th><th>Event</th><th>L10</th><th>L5</th><th>Opp.</th><th>Momentum</th><th>Details</th></tr></thead><tbody>'+rows+'</tbody></table></div>':
 '<p class="slate-empty">No eligible historical shortlist candidates for this filter. No additional candidates inferred.</p>')+
 '<p class="slate-help">Selected prospectively: evidence tier, opportunity momentum and observed consistency; max 8, max 2 per game, max 3 per market, once per player. Not probabilities or betting recommendations.</p></section>';
 $('shortlist').querySelectorAll('button[data-short-market]').forEach(button=>{
  button.onclick=()=>{shortlistMarket=button.dataset.shortMarket;renderSlateShortlist()};
 });
 const minimum=$('shortlist-minimum');
 if(minimum)minimum.onchange=()=>{shortlistMinimum=Number(minimum.value);renderSlateShortlist()};
 $('shortlist').querySelectorAll('button[data-shortlist-game]').forEach(button=>{
  button.onclick=()=>{
   const index=Number(button.dataset.shortlistGame);
   if(!Number.isInteger(index)||index<0||index>=DATA.games.length)return;
   selected=index;marketFilter=button.dataset.shortlistMarket;
   render();const section=$('section-player-intelligence');if(section)section.open=true;
   $('report').scrollIntoView?.({behavior:'smooth',block:'start'});
  };
 });
}
const PROTECTED_METRICS=[
 ['xgf60','Expected goals for / 60',5],
 ['xga60','Expected goals conceded / 60',5],
 ['cf60','Corsi attempts for / 60',100],
 ['ca60','Corsi attempts conceded / 60',100],
 ['ff60','Fenwick unblocked for / 60',85],
 ['fa60','Fenwick unblocked conceded / 60',85],
 ['hdf60','High-danger chances for / 60',25],
 ['hda60','High-danger chances conceded / 60',25]
];
function verifiedRate(data,key){
 return data&&typeof data[key]==='number'&&Number.isFinite(data[key])?data[key]:null;
}
const ALL_PRESSURE_METRICS=[
 ['shots_for','Shots on goal / game',42,false],
 ['shots_against','Shots allowed / game',42,true],
 ['blocks_for','Blocks / game',28,false],
 ['blocks_against','Opponent blocks / game',28,true],
 ['goals_for','Goals / game',7,false],
 ['goals_against','Goals conceded / game',7,true]
];
function pressureCard(team,code,window){
 const data=team&&team['l'+window];
 if(!data||!data.complete||!data.metrics)return '<div class="lens-panel"><strong>'+esc(code)+'</strong><p class="warn">L'+window+' official all-situations boxscore coverage unavailable ('+
  (typeof data?.covered==='number'?data.covered:0)+'/'+window+' verified). No rolling values inferred.</p></div>';
 return '<div class="lens-panel"><strong>'+esc(code)+' · L'+window+'</strong><p class="small muted">Official NHL skater boxscores, all situations</p>'+
 ALL_PRESSURE_METRICS.map(([key,label,max,conceded])=>{
  const x=verifiedRate(data.metrics,key);
  const width=x===null?0:Math.min(100,Math.max(0,x/max*100));
  return '<div class="lens-metric"><div class="lens-metric-title"><span>'+esc(label)+'</span><strong>'+(x===null?'—':x.toFixed(1))+'</strong></div>'+
   '<div class="lens-meter"><div class="lens-meter-fill" style="width:'+width+'%;background:'+(conceded?'#e5a069':'#71b7e8')+'"></div></div></div>';
 }).join('')+'</div>';
}
function fivePressureCard(team,code,window){
 const data=team&&team['l'+window];
 if(!data)return '<div class="lens-panel"><strong>'+esc(code)+'</strong><p class="warn">L'+window+' 5v5 coverage unavailable</p></div>';
 return '<div class="lens-panel"><strong>'+esc(code)+' · L'+window+'</strong><p class="small muted">Verified 5-on-5 event rates, per 60</p>'+
 PROTECTED_METRICS.map(([key,label])=>{
  const x=verifiedRate(data,key);
  return '<div class="lens-metric"><div class="lens-metric-title"><span>'+esc(label)+'</span><strong>'+(x===null?'—':x.toFixed(2))+'</strong></div></div>';
 }).join('')+'</div>';
}
function lensCard(team,code){
 const data=team&&team.l10;
 return '<div class="lens-panel"><strong>'+esc(code)+' · L10 5v5</strong>'+
 PROTECTED_METRICS.map(([key,label,max])=>{
  const x=verifiedRate(data,key);
  const length=x===null?0:Math.max(0,Math.min(100,100*x/max));
  return '<div class="lens-metric"><div class="lens-metric-title"><span>'+esc(label)+'</span><strong>'+(x===null?'—':x.toFixed(2))+'</strong></div>'+
   '<div class="lens-meter" role="img" aria-label="'+esc(label+' '+code+': '+(x===null?'unavailable':x.toFixed(2)))+'"><div class="lens-meter-fill" style="width:'+length+'%"></div></div></div>';
 }).join('')+'</div>';
}
function plainLanguageMatchup(game){
 const away=game.game.away,home=game.game.home;
 const A=game.away_team?.l10,H=game.home_team?.l10;
 function leader(key){
  const a=verifiedRate(A,key),h=verifiedRate(H,key);
  if(a===null||h===null)return null;
  if(a.toFixed(2)===h.toFixed(2))return '';
  return a>h?away:home;
 }
 const attempts=leader('cf60'),unblocked=leader('ff60'),expected=leader('xgf60');
 const dangerous=leader('hdf60');
 const sentences=[];
 if(attempts){
  sentences.push(attempts+' took more attempts, including blocked shots'+
   (unblocked===attempts?', and also led in unblocked attempts.':
    unblocked?', but '+unblocked+' had more unblocked attempts.':
    unblocked===''?', while unblocked attempts were level.':'.'));
 }else if(unblocked){
  sentences.push(unblocked+' had more unblocked attempts'+(attempts===''?' even though total attempts were level.':'.'));
 }else if(attempts===''){
  sentences.push('The teams were level in total shot attempts'+(unblocked===''?' and unblocked attempts.':'.'));
 }else if(unblocked===''){
  sentences.push('The teams were level in unblocked attempts.');
 }
 if(expected){
  sentences.push(expected+' had the higher expected-goal rate, which accounts for both how often and how dangerously a team shoots.'+
   (dangerous===expected?' They also generated more high-danger chances.':
    dangerous?' '+dangerous+' generated more high-danger chances.':''));
 }else if(dangerous){
  sentences.push(dangerous+' generated more high-danger chances'+(expected===''?', though their expected-goal rates were level.':'.'));
 }else if(expected===''){
  sentences.push('The teams were level in expected goals created per 60.');
 }
 if(!sentences.length)return '<p class="small muted">A plain-language comparison needs verified 5-on-5 rates for both teams.</p>';
 return '<p><strong>In plain language.</strong> Over their last 10 games at 5-on-5, per 60 minutes: '+
  esc(sentences.join(' '))+'</p>';
}
function tacticalAssessment(game){
 const away=game.game.away,home=game.game.home;
 const A=game.away_team?.l10,H=game.home_team?.l10;
 function teamEvidence(att,def,code,opponent){
  if(!att||!def)return '<p class="small muted">'+esc(code)+' versus '+esc(opponent)+': complete L10 5v5 team profiles unavailable.</p>';
  const lines=[];
  const aCF=verifiedRate(att,'cf60'),dCA=verifiedRate(def,'ca60');
  const aFF=verifiedRate(att,'ff60'),dFA=verifiedRate(def,'fa60');
  const ax=verifiedRate(att,'xgf60'),dx=verifiedRate(def,'xga60');
  const ah=verifiedRate(att,'hdf60'),dh=verifiedRate(def,'hda60');
  if(aCF!==null&&dCA!==null){
   lines.push('Corsi: '+code+' generated '+aCF.toFixed(1)+' attempts/60; '+opponent+
    ' allowed '+dCA.toFixed(1)+'/60. Shot-volume environment may influence shooting and blocking opportunities, but neither measure predicts a skater outcome.');
  }
  if(aFF!==null&&dFA!==null){
   lines.push('Fenwick: '+code+' generated '+aFF.toFixed(1)+' unblocked attempts/60; '+opponent+
    ' conceded '+dFA.toFixed(1)+'/60. Compare with Corsi to distinguish all attempts from unblocked volume.');
  }
  if(ax!==null&&dx!==null&&ah!==null&&dh!==null){
   lines.push('Chance quality: '+code+' xGF/60 '+ax.toFixed(2)+' versus '+opponent+' xGA/60 '+dx.toFixed(2)+
    '; high-danger chances for/60 '+ah.toFixed(1)+' against '+opponent+' conceded '+dh.toFixed(1)+
    '. These characterize quality, not goals expected in this specific game.');
  }
  return '<div class="tactical-readout"><strong>'+esc(code)+' attacking '+esc(opponent)+'</strong>'+
   (lines.length?'<ul>'+lines.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':
   '<p class="small muted">Verified directional tactical metrics unavailable.</p>')+'</div>';
 }
 return '<div class="tactical-evidence"><h3>How their observed systems interact · statistical evidence</h3>'+
 '<p class="small muted">Observed team tendencies, not confirmed coaching instructions. Corsi includes blocked attempts; Fenwick excludes them. MoneyPuck values are 5v5 L10 per 60.</p>'+
 plainLanguageMatchup(game)+teamEvidence(A,H,away,home)+teamEvidence(H,A,home,away)+
 '<p class="small muted">Potential player impact: attempts generated can support shots; attempts faced may create blocks. Individual role, matchups and deployment need separate verified evidence before attributing a causal effect or projecting a scoring result.</p></div>';
}
function coachIntelligence(game){
 const sources=DATA.coaching_profiles;
 if(!sources||sources.as_of!==DATA.slate_date_eastern){
  return '<div class="coach-status"><strong>Coaching intelligence requires a source-matched slate.</strong> '+
  'Verified coach and system profiles were not captured for this slate. No older team identity or system is carried forward.</div>';
 }
 const away=game.game.away,home=game.game.home;
 const A=sources.teams?.[away],H=sources.teams?.[home];
 if(!A&&!H)return '<div class="coach-status">Coaching profiles lack verified sources for this matchup.</div>';
 const card=(code,p)=>p?'<div class="coach-profile"><h4>'+esc(code)+' · '+esc(p.name)+'</h4>'+
  '<div class="coach-style">'+esc(p.style)+'</div><p>'+esc(p.commentary)+'</p>'+
  '<p><strong>What to test in the numbers:</strong> '+esc(p.implication)+'</p>'+
  '<div class="coach-source">Source: <a href="'+esc(p.url)+'" target="_blank" rel="noopener noreferrer">'+
  esc(p.source_title)+'</a> · Reviewed '+esc(p.reviewed_on||sources.reviewed_on||'date unavailable')+'</div></div>':
  '<div class="coach-status">'+esc(code)+' coaching profile unavailable.</div>';
 const aCF=verifiedRate(game.away_team?.l10,'cf60'),hCA=verifiedRate(game.home_team?.l10,'ca60');
 const hCF=verifiedRate(game.home_team?.l10,'cf60'),aCA=verifiedRate(game.away_team?.l10,'ca60');
 const aHD=verifiedRate(game.away_team?.l10,'hdf60'),hHA=verifiedRate(game.home_team?.l10,'hda60');
 const hHD=verifiedRate(game.home_team?.l10,'hdf60'),aHA=verifiedRate(game.away_team?.l10,'hda60');
 const comparisons=[];
 if(aCF!==null&&hCA!==null)comparisons.push(away+' generates '+aCF.toFixed(1)+' Corsi attempts/60; '+home+' concedes '+hCA.toFixed(1)+'/60');
 if(hCF!==null&&aCA!==null)comparisons.push(home+' generates '+hCF.toFixed(1)+' Corsi attempts/60; '+away+' concedes '+aCA.toFixed(1)+'/60');
 if(aHD!==null&&hHA!==null)comparisons.push(away+' creates '+aHD.toFixed(1)+' high-danger chances/60; '+home+' allows '+hHA.toFixed(1)+'/60');
 if(hHD!==null&&aHA!==null)comparisons.push(home+' creates '+hHD.toFixed(1)+' high-danger chances/60; '+away+' allows '+aHA.toFixed(1)+'/60');
 return '<div class="coach-intel"><h3>Coaching systems · sourced matchup intelligence</h3>'+
  '<p class="small muted">Coach research last source-reviewed '+esc(sources.reviewed_on||sources.as_of)+' · Slate '+esc(sources.as_of)+'. Published priorities are not proof of a current game plan, unchanged coach assignment or player deployment.</p>'+
  '<div class="coach-grid">'+card(away,A)+card(home,H)+'</div>'+
  (A&&H?'<div class="coach-tactical-crossover"><strong>System-versus-system assessment</strong>'+
  '<p>'+esc(away)+' aims to '+esc(A.style.toLowerCase())+'; '+esc(home)+' emphasizes '+esc(H.style.toLowerCase())+
  '. Those priorities can create different zones of shot volume and chance quality. Recent 5v5 evidence:</p>'+
  (comparisons.length?'<ul>'+comparisons.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':
  '<p class="muted">Comparable verified 5v5 rates are unavailable.</p>')+
  '<p class="small muted">Research implication: pressure may favour shot attempts or defending blocks; only verified role/TOI and the measured Corsi/Fenwick/xG splits can support individual opportunity research. No implied scoring probabilities.</p></div>':'')+'</div>';
}
function renderProtectedSections(game){
 const away=game.game.away,home=game.game.home;
 const pressure=game.all_situations_pressure||{};
 const compare=window=>'<div class="lens-pair">'+pressureCard(pressure.away,away,window)+pressureCard(pressure.home,home,window)+'</div>';
 const compare5=window=>'<div class="lens-pair">'+fivePressureCard(game.away_team,away,window)+fivePressureCard(game.home_team,home,window)+'</div>';
 $('protected-pressure').innerHTML='<details open><summary>Last 5 games · all-situations pressure</summary>'+compare(5)+'</details>'+
 '<details><summary>Last 10 games · all-situations pressure</summary>'+compare(10)+'</details>'+
 '<p class="small muted">NHL official gamecenter skater-boxscore sums: all situations, verified against reported team SOG; no substitution of missing games. Blue bars show production, orange bars show events against. Longer orange bars do not mean better defense.</p>'+
 '<details><summary>5v5 tactical context · L5 / L10</summary>'+compare5(5)+compare5(10)+'</details>';
 $('protected-lens').innerHTML='<div class="lens-pair">'+lensCard(game.away_team,away)+lensCard(game.home_team,home)+'</div>';
 const report=game.matchup_assessment||{};
 const notes=Array.isArray(report.notes)?report.notes:[];
 const signals=[...(game.tactical_signals?.away_attacking_home||[]).map(x=>away+': '+x),
  ...(game.tactical_signals?.home_attacking_away||[]).map(x=>home+': '+x)];
 $('protected-interpretation').innerHTML='<div class="consolidated-verdict">'+
 '<strong>'+(report.status==='descriptive_only'
  ?(report.lean?'Recent 5v5 statistical lean: '+esc(report.lean):'No clear 5v5 advantage under current screening rules')
  :'Insufficient verified team data for a directional assessment')+'</strong>'+
 (notes.length?'<ul>'+notes.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<p class="small muted">No verified comparison notes available.</p>')+
 (signals.length?'<details><summary>Offense-versus-defense pressure signals</summary><ul>'+signals.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul></details>':'')+
 tacticalAssessment(game)+
 coachIntelligence(game)+
 '<p class="small muted">Descriptive historical comparisons, not calibrated probabilities, odds analysis or betting advice.</p></div>';
}

function renderLineups(game){
 const lineupsWasOpen=$('lineups').querySelector?.('details')?.open ?? true;
 const data=DATA.lineup_profiles;
 const away=game.game.away,home=game.game.home;
 const safeDate=data?.as_of===DATA.slate_date_eastern;
 const A=safeDate?data.teams?.[away]:null,H=safeDate?data.teams?.[home]:null;
 const previousObserved=data?.status==='observed_previous_game';
 const gameSource=A?.lineup_evidence?.source_url||H?.lineup_evidence?.source_url;
 const source=safeDate&&gameSource
  ?'<a href="'+esc(gameSource)+'" target="_blank" rel="noopener noreferrer">'+esc(data.source?.publisher||'Source')+' · '+esc(data.published_date)+'</a>'
  :'Source coverage unavailable';
 const pair=(arr)=>Array.isArray(arr)&&arr.length?arr.map(esc).join(' · '):'<span class="empty-roster">Not verified</span>';
 const section=(title,n,fn)=>'<tr class="lineups-heading"><td colspan="3">'+esc(title)+'</td></tr>'+
  Array.from({length:n},(_,i)=>'<tr><td>'+pair(fn(A,i))+'</td><td><span class="lineup-unit-label">'+
   (title==='Forwards'?'L':title==='Defense'?'D':title==='Goaltenders'?'G':'Unit')+(i+1)+'</span></td><td>'+
   pair(fn(H,i))+'</td></tr>').join('');
 const lines=safeDate&&(A||H)
  ?section('Forwards',4,(team,i)=>team?.forwards?.[i])+
   section('Defense',3,(team,i)=>team?.defense?.[i])+
   section('Goaltenders',2,(team,i)=>team?.goalies?.[i]?[team.goalies[i]]:null)
  :'<tr><td colspan="3" class="empty-roster">No dated, source-verified projected lines were collected for this matchup. Nothing inferred from player history.</td></tr>';
 const stLabel=unit=>unit==='PP1'||unit==='PP2'?'Power play':'Penalty kill';
 const stEvidence=(team,key)=>{
   const info=team?.special_teams_evidence;
   return info?.unit_overrides?.[key]||info||null;
 };
 const stCell=(team,key,i)=>{
   const assigned=team?.special_teams?.[i];
   if(!Array.isArray(assigned)||assigned.length!==(key.startsWith('PP')?5:4))
    return '<div class="empty-roster">Unit not verified</div>';
   const ev=stEvidence(team,key);
   if(!ev?.source_url)return '<div class="empty-roster">Source missing</div>';
   const isProjected=ev.scope==='projected';
   const label=isProjected?'Projected':'Observed prior game';
   const stamp=isProjected?'Dated projection':'Observed '+esc(ev.observed_date||'previous game');
   return '<div class="special-team-unit"><div class="special-team-names">'+pair(assigned)+'</div>'+
    '<div class="special-team-provenance"><span class="'+(isProjected?'status-projected':'status-observed')+'">'+
    label+'</span> · '+stamp+' · <a href="'+esc(ev.source_url)+'" target="_blank" rel="noopener noreferrer">Source</a></div></div>';
 };
 const keys=['PP1','PP2','PK1','PK2'];
 const special='<tr class="lineups-heading"><td colspan="3">Special teams · power play</td></tr>'+
  keys.map((key,i)=>(i===2?'<tr class="lineups-heading"><td colspan="3">Special teams · penalty kill</td></tr>':'')+
   '<tr class="special-team-row"><td>'+stCell(A,key,i)+'</td><td><strong class="lineup-unit-label">'+key+'</strong></td><td>'+stCell(H,key,i)+'</td></tr>').join('');
 const notes='<p class="small muted">Special-teams units show <strong>observed five-player/four-player combinations from each team’s most recent completed game</strong>, not tonight’s confirmed units. Where observed evidence was missing, a separately sourced projection is labelled as such. PP membership may change; PK exposure supports role context but does not predict blocked shots.</p>';
 $('lineups').innerHTML='<details class="major-section panel lineups-section"'+(lineupsWasOpen?' open':'')+'><summary class="major-summary"><h2>Lineups · '+esc(away)+' vs '+esc(home)+'</h2></summary><div class="major-content">'+
  '<div class="lineups-legend"><span class="badge">'+(safeDate?(previousObserved?'Observed previous game · not confirmed tonight':'Projected · not confirmed'):'Not verified')+'</span><span>'+(previousObserved?'Previous-game 5v5 and PP/PK observations; roster-listed goalies only.':'Even-strength lineup projections and latest observed special teams are sourced independently.')+'</span><span>'+source+'</span></div>'+
  '<div class="scroll"><table class="lineups-table"><thead><tr><th>'+esc(away)+'</th><th>Unit</th><th>'+esc(home)+'</th></tr></thead><tbody>'+lines+(safeDate&&(A||H)?special:'')+'</tbody></table></div>'+
  (safeDate&&(A||H)?notes:'<p class="empty-roster">Special-teams assignments unavailable without dated evidence.</p>')+
  '<p class="small muted">'+(previousObserved?'Goalies are drawn from the current NHL team roster only, NOT from a starting-goalie prediction.':'Goalies appear in NHL.com listing order, not confirmed starting order.')+' Review scratches and updated lineup reports before game time.</p></div></details>';
}

function renderCrossmarket(game){
 const markets={sog2:'Shots',blocks2:'Blocks',points1:'Points',assists1:'Assists'};
 const candidates=Object.entries(game.player_opportunities||{}).flatMap(([team,items])=>
   (items||[]).map(p=>({...p,team})));
 const grouped=new Map();
 for(const item of candidates){
   const key=item.team+':'+item.source_player_id;
   if(!grouped.has(key))grouped.set(key,{player:item.player,team:item.team,markets:new Map()});
   const existing=grouped.get(key);
   if(!existing.markets.has(item.market)||existing.markets.get(item.market)<item.l10_hits)
     existing.markets.set(item.market,item.l10_hits);
 }
 const multiple=[...grouped.values()].filter(x=>x.markets.size>=2).sort((a,b)=>
  b.markets.size-a.markets.size||a.player.localeCompare(b.player)).slice(0,12);
 if(!multiple.length)return '<p class="muted small">No screened player appears in more than one of the four historical markets.</p>';
 return '<p class="small muted">Each entry independently met the 6/10 threshold for at least two event markets. These do not measure same-game joint probability or parlay correlation.</p>'+
 '<div class="crossmarket-list">'+multiple.map(x=>'<div class="crossmarket-item"><strong>'+esc(x.player)+'</strong> <span class="badge">'+esc(x.team)+'</span><p>'+
 [...x.markets].map(([key,hits])=>esc(markets[key]||key)+' '+hits+'/10').join(' · ')+'</p></div>').join('')+'</div>';
}
function matchedCoverage(){
 if(!COVERAGE_REVIEW||COVERAGE_REVIEW.date_eastern!==DATA.slate_date_eastern)return null;
 if(!Array.isArray(DATA.games)||!Array.isArray(COVERAGE_REVIEW.matchups))return null;
 const a=DATA.games.map(x=>x.game).filter(Boolean);
 const b=COVERAGE_REVIEW.matchups;
 if(a.length!==b.length||!a.length)return null;
 const ids=x=>new Map(x.map(g=>[String(g.id),g]));
 const actual=ids(a),reported=ids(b);
 if(actual.size!==a.length||reported.size!==b.length)return null;
 for(const [id,g] of actual){
  const row=reported.get(id);
  if(!row||g.away!==row.away||g.home!==row.home)return null;
 }
 return COVERAGE_REVIEW;
}
function coverageTag(code,review){
 const team=review?.teams?.[code];
 if(!team)return '<span class="badge" title="No source coverage evidence">Source unknown</span>';
 const sourced=team.status==='source_complete_for_probe';
 const label=sourced?'Limited sources reviewed':'Source gaps';
 const details=(team.blockers||[]).map(x=>String(x).replaceAll('_',' ')).join(', ');
 return '<span class="badge" title="'+esc(sourced
  ?'Limited roster, observed previous-game units and coaching sources; NOT complete release readiness'
  :'Incomplete source evidence: '+(details||'not verified'))+'">'+esc(code)+' · '+label+'</span>';
}
function renderCoverage(){
 const pane=$('coverage-status');
 const review=matchedCoverage();
 if(!pane)return;
 if(!review||document.body?.classList?.contains('feed-unverified')){pane.hidden=true;pane.innerHTML='';return;}
 const verified=Object.values(review.teams||{}).filter(x=>x.status==='source_complete_for_probe').length;
 const total=Object.keys(review.teams||{}).length;
 pane.hidden=false;
 pane.innerHTML='<strong>Research source coverage · '+esc(review.date_eastern)+'</strong> '+
  '<span class="small muted">'+verified+'/'+total+
  ' teams with limited roster / prior-game lineup / coaching source checks. '+
  'Missing PP/PK evidence remains unverified. Not a full briefing readiness certificate.</span>';
}
function render(){
 renderCoverage();
 const review=matchedCoverage();
 $('choices').innerHTML=DATA.games.map((x,i)=>'<button data-i="'+i+'" class="'+(selected===i?'active':'')+'">'+
 '<div class="teams-tile">'+logo(x.game.away,x.team_logos?.away)+'<span class="versus">@</span>'+logo(x.game.home,x.team_logos?.home,true)+'</div>'+
 '<div class="small muted">'+dateFmt(x.game.start_utc)+' ET</div>'+
 formstrip(x.last10_form?.away,x.game.away,5)+formstrip(x.last10_form?.home,x.game.home,5)+
 (review?'<div class="small">'+coverageTag(x.game.away,review)+' '+coverageTag(x.game.home,review)+'</div>':'')+
 interestBadge(x.review_interest)+'</button>').join('');
 $('choices').querySelectorAll('button').forEach(x=>x.onclick=()=>{selected=Number(x.dataset.i);render()});
 renderSlateShortlist();
 renderValidation();
 if(!DATA.games.length){$('match-form').innerHTML='';$('report').innerHTML='<section class="panel">No upcoming regular-season games for this Eastern date at data collection time. Completed and in-progress games are intentionally excluded.</section>';return;}
 const game=DATA.games[selected];const g=game.game;
 renderProtectedSections(game);
 renderLineups(game);
 const warning=game.data_status==='ready'?'':'<p class="warn">Team data is stale or incomplete; player screening suppressed.</p>';
 const signals=[...game.tactical_signals.away_attacking_home.map(x=>g.away+': '+x),...game.tactical_signals.home_attacking_away.map(x=>g.home+': '+x)];
 const assessment=game.matchup_assessment||{status:'insufficient_data',lean:null,notes:[]};
 const assessmentHTML=assessment.status==='descriptive_only'
   ? '<h3 style="margin-top:16px">Overall matchup assessment</h3>'+
     '<p><strong>'+(assessment.lean?'Recent 5v5 advantage: '+esc(assessment.lean):
      'No clear L10 5v5 advantage under the current comparison rules')+'</strong></p>'+
     '<ul>'+assessment.notes.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>'+
     '<p class="small muted">'+esc(assessment.limitations)+'</p>'
   : '<p class="warn">Insufficient verified team data for an overall assessment.</p>';
 const matchupSummary='<section class="panel matchup-summary"><div class="teams-tile">'+logo(g.away,game.team_logos?.away)+
 '<span class="versus">@</span>'+logo(g.home,game.team_logos?.home,true)+'</div>'+
 '<p class="muted">'+dateFmt(g.start_utc)+' ET · '+esc(g.venue||'Venue unavailable')+' · <span class="badge">'+esc(g.game_state)+'</span></p>'+
 formstrip(game.last10_form?.away,g.away)+formstrip(game.last10_form?.home,g.home)+warning+
 '<details class="team-deepdive"><summary>Detailed L5/L10 5v5 metric tables and supporting assessment</summary><div class="kpis">'+profile(game.away_team,g.away,'Away')+profile(game.home_team,g.home,'Home')+'</div>'+
 assessmentHTML+interestDetail(game.review_interest)+
 '<h3 style="margin-top:16px">Specific attacking opportunities</h3>'+(signals.length?'<ul>'+signals.map(x=>'<li>'+esc(x)+'</li>').join('')+'</ul>':'<p class="muted">No unusually aligned offense-versus-defense pressure signals. This does not contradict the overall matchup assessment.</p>')+
 '</details></section>';
 $('match-form').innerHTML=matchupSummary;
 $('report').innerHTML='<section class="panel"><h2>Player opportunity intelligence</h2><p class="small muted">Historical screening: at least 6/10 recorded hits. Evidence tiers compare L10/L5 consistency with opponent and team 5v5 rates. TOI L5 is official all-situations average for available appearances within the last five team games; changes compare with the preceding five team games. 5v5 / PP shows MoneyPuck 5v5 and 5v4 minutes, never inferred from total TOI. Opportunity Momentum compares verified recent and prior-window usage and shots. Dated PP1/PP2 and PK1/PK2 chips show historical observed or explicitly projected unit membership with sources; they do not establish next-game roles or alter ranking. PK membership alone does not predict blocks. Not a projected probability or betting-value ranking.</p>'+
 marketTabs()+
 '<div class="research-controls" aria-label="Player candidate filters">'+
 '<label class="small muted">Team <select id="player-team"><option value="both"'+(playerTeam==='both'?' selected':'')+'>Both teams</option>'+
 '<option value="'+esc(g.away)+'"'+(playerTeam===g.away?' selected':'')+'>'+esc(g.away)+'</option>'+
 '<option value="'+esc(g.home)+'"'+(playerTeam===g.home?' selected':'')+'>'+esc(g.home)+'</option></select></label>'+
 '<label class="small muted">L10 minimum <select id="player-minimum">'+[6,7,8,9,10].map(n=>'<option value="'+n+'"'+(playerMinimum===n?' selected':'')+'>'+n+'/10</option>').join('')+'</select></label>'+
 '<label class="small muted">Sort <select id="player-sort">'+[['l10','Highest L10'],['l5','Highest L5'],['name','Name']].map(([v,label])=>'<option value="'+v+'"'+(playerSort===v?' selected':'')+'>'+label+'</option>').join('')+'</select></label>'+
 '<input type="search" id="player-search" aria-label="Search historical player candidates" placeholder="Search players…" value="'+esc(playerSearch)+'">'+
 '<button type="button" id="player-more">'+(playerShowAll?'Show top candidates':'Show all screened candidates')+'</button></div>'+
 playerEvidenceLegend()+
 '<div class="cards">'+(playerTeam==='both'||playerTeam===g.away?'<div><h3>'+esc(g.away)+' players</h3>'+roster(game.player_opportunities[g.away]||[],marketFilter,g.away)+'</div>':'')+
 (playerTeam==='both'||playerTeam===g.home?'<div><h3>'+esc(g.home)+' players</h3>'+roster(game.player_opportunities[g.home]||[],marketFilter,g.home)+'</div>':'')+'</div>'+
 '<details class="crossmarket"><summary>Cross-market opportunities · multiple historical thresholds</summary>'+renderCrossmarket(game)+'</details>'+
 '<p class="muted small">Historical player TOI and 5v5 / 5v4 minutes are observed where source coverage is sufficient; future playing time, line combinations, confirmed next-game power-play and penalty-kill units, injuries, goalies and sportsbook prices remain unverified. The all-market view shows up to 12 candidates per team; select a market for its full shortlist.</p></section>';
 $('report').querySelectorAll('button[data-market]').forEach(button=>{
   button.onclick=()=>{marketFilter=button.dataset.market;render()};
 });
 for(const [id,update] of [
  ['player-team',x=>{playerTeam=x}],
  ['player-minimum',x=>{playerMinimum=Number(x)}],
  ['player-sort',x=>{playerSort=x}],
  ['player-search',x=>{playerSearch=x}]
 ]){
   const control=$(id);
   if(control)control.onchange=()=>{update(control.value);render()};
 }
 const expand=$('player-more');
 if(expand)expand.onclick=()=>{playerShowAll=!playerShowAll;render()};
}
render();
if(LIVE_FEED_URL){
 const feedStatus=$('feed-status');
 feedStatus.hidden=false;
 const status=(message,isError=false)=>{
  feedStatus.className='panel small'+(isError?' warn':'');
  feedStatus.textContent=message;
 };
 const etDate=()=>{
  const fields=new Intl.DateTimeFormat('en-US',{timeZone:'America/Toronto',
   year:'numeric',month:'2-digit',day:'2-digit'}).formatToParts(new Date());
  const part=name=>fields.find(x=>x.type===name)?.value||'';
  return part('year')+'-'+part('month')+'-'+part('day');
 };
 const hobbyEnvelope=payload=>{
  if(!payload||payload.schema_version!=='mainer-hobby-briefing-v1'||
     payload.slate_date_eastern!==etDate())return false;
  const doc=payload.briefing;
  if(!doc||doc.schema_version!=='mainer-matchups-v1'||
     doc.slate_date_eastern!==payload.slate_date_eastern||
     doc.generated_at_utc!==payload.generated_at_utc||
     doc.hobby_release!==true||!Array.isArray(doc.games)||
     doc.games_upcoming!==doc.games.length)return false;
  const stamp=Date.parse(doc.generated_at_utc),now=Date.now();
  if(!Number.isFinite(stamp)||stamp>now+300000||now-stamp>36*3600000)return false;
  const seen=new Set();
  for(const x of doc.games){
   const g=x.game||{};
   if(!g.id||seen.has(String(g.id))||!g.away||!g.home||g.away===g.home||
      !g.start_utc||!Number.isFinite(Date.parse(g.start_utc))||
      !x.player_opportunities||!Array.isArray(x.player_opportunities[g.away])||
      !Array.isArray(x.player_opportunities[g.home]))return false;
   seen.add(String(g.id));
  }
  return true;
 };
 const verifiedEnvelope=payload=>{
  if(!payload||payload.schema_version!=='mainer-verified-briefing-v1')return false;
  const fresh=payload.slate_date_eastern===etDate();
  const audit=payload.readiness;
  const doc=payload.briefing;
  if(!fresh||audit?.ready_for_auto_publish!==true||!Array.isArray(audit.issues)||
     audit.issues.length!==0||!doc||doc.schema_version!=='mainer-matchups-v1'||
     audit.slate_date_eastern!==payload.slate_date_eastern||
     doc.slate_date_eastern!==payload.slate_date_eastern||
     doc.data_snapshot_as_of!==payload.slate_date_eastern||
     payload.generated_at_utc!==doc.generated_at_utc||
     !Array.isArray(doc.games)||doc.games.length!==doc.games_upcoming||
     doc.games.length===0||!audit.teams)return false;
  const collected=new Date(doc.generated_at_utc).getTime();
  const now=Date.now();
  if(!Number.isFinite(collected)||collected>now+300000||
     now-collected>24*60*60*1000)return false;
  const ids=new Set();
  for(const entry of doc.games){
   const game=entry.game||{};
   if(!game.id||ids.has(String(game.id))||entry.data_status!=='ready'||
      !['FUT','PRE'].includes(game.game_state)||!game.away||!game.home||
      !audit.teams[game.away]||!audit.teams[game.home]||
      !entry.player_opportunities||
      !Array.isArray(entry.player_opportunities[game.away])||
      !Array.isArray(entry.player_opportunities[game.home]))return false;
   ids.add(String(game.id));
  }
  return true;
 };
 status("Checking today’s independently verified NHL briefing…");
 if(typeof fetch!=='function'){
  status('Live-feed access is unavailable. Showing the embedded historical snapshot only; not a current verified briefing.',true);
 }else{
  fetch(LIVE_FEED_URL,{cache:'no-store',mode:'cors'})
   .then(response=>{if(!response.ok)throw Error('Feed HTTP '+response.status);return response.json();})
   .then(payload=>{
    if(!(HOBBY_MODE?hobbyEnvelope(payload):verifiedEnvelope(payload)))
      throw Error(HOBBY_MODE?'Missing, stale or date-mismatched hobby briefing':
                              'Missing, stale or incomplete verification');
    DATA=payload.briefing;
    document.body.classList.remove('feed-unverified');
    selected=0;
    $('meta').textContent='Eastern slate '+DATA.slate_date_eastern+' • Source through '+
     (DATA.historical_games_through||DATA.data_snapshot_as_of)+' • Data collection '+DATA.generated_at_utc;
    $('slate-date').textContent=DATA.slate_date_eastern+' ET';
    $('intro').innerHTML='<strong>Snapshot overview</strong><span class="small muted" style="margin-left:12px">'+
     DATA.games_upcoming+' games · '+
     new Set(DATA.games.flatMap(g=>Object.values(g.player_opportunities||{}).flat()
      .map(p=>p.team+':'+p.source_player_id))).size+
     ' screened players · Source through '+esc(DATA.historical_games_through||DATA.data_snapshot_as_of)+'</span>';
    $('snapshot').textContent=JSON.stringify(DATA);
    render();
    if(HOBBY_MODE){
     const banner=$('review-only-warning');banner.hidden=false;
     banner.textContent='HOBBY BRIEFING · Official NHL slate; available player and team statistics reflect sourced history. Unavailable analysis is not zero or a prediction.';
    }
    status((HOBBY_MODE?'Hobby research':'Verified NHL briefing')+' loaded for '+DATA.slate_date_eastern+
     ' ET · Generated '+DATA.generated_at_utc+'.');
   }).catch(error=>{
    status('Unable to load a verified briefing for '+etDate()+
     ' ET ('+String(error.message||'feed unavailable')+
     '). Embedded snapshot is historical; do not treat it as today’s verified analysis.',true);
   });
 }
}
</script></body></html>'''
def eligible_coverage(data, coverage):
    """Only expose source-review labels for an identical, dated NHL game set."""
    if not isinstance(coverage, dict) or data.get("slate_date_eastern") != coverage.get("date_eastern"):
        return None
    games = [x.get("game") or {} for x in data.get("games", [])]
    matchups = coverage.get("matchups")
    if not games or not isinstance(matchups, list) or len(games) != len(matchups):
        return None
    by_id = {str(x.get("id")): x for x in matchups if isinstance(x, dict)}
    if len(by_id) != len(matchups):
        return None
    for game in games:
        row = by_id.get(str(game.get("id")))
        if not row or any(game.get(key) != row.get(key) for key in ("away", "home")):
            return None
    return coverage


def render(data, live_feed_url=None, coverage_review=None, hobby_mode=False):
    if data.get("schema_version")!="mainer-matchups-v1":
        raise ValueError("Invalid matchup schema")
    serialized=json.dumps(data,separators=(",",":"),ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026")
    revision=os.environ.get("MAINER_SOURCE_REVISION", "")
    if not revision:
        try:
            revision=subprocess.run(["git","rev-parse","HEAD"],capture_output=True,text=True,
                                    check=True,timeout=3).stdout.strip()
        except (OSError, subprocess.SubprocessError):
            revision=""
    if not re.fullmatch(r"[a-fA-F0-9]{7,40}",revision):
        revision="unknown"
    coverage = eligible_coverage(data, coverage_review) if not live_feed_url else None
    coverage_json = (json.dumps(coverage, separators=(",", ":"), ensure_ascii=False)
                     .replace("<", "\\u003c").replace(">", "\\u003e")
                     .replace("&", "\\u0026")) if coverage else "null"
    live_url=json.dumps(live_feed_url,ensure_ascii=False).replace("<","\\u003c").replace(">","\\u003e").replace("&","\\u0026") if live_feed_url else "null"
    return (HTML.replace("__MATCHUP_DATA__",serialized).replace("__SOURCE_REVISION__",revision[:12])
            .replace("__LIVE_FEED_URL__",live_url).replace("__HOBBY_MODE__","true" if hobby_mode else "false").replace("__COVERAGE_REVIEW__",coverage_json)
            .replace("__BODY_CLASS__","feed-unverified" if live_feed_url else ""))
def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/matchups.json")
    p.add_argument("--output",default="dist/Mainer_Special_Matchups.html")
    p.add_argument("--backtest",default="data/backtest_results.json")
    p.add_argument("--live-feed-url",help="Same-origin /path or HTTPS briefing JSON")
    p.add_argument("--hobby-mode",action="store_true",help="Accept date-scoped hobby feed (opt-in); keep advanced verified mode intact")
    p.add_argument("--coverage-report", help="Optional date/game-matched source review JSON; offline QA only")
    args=p.parse_args()
    if args.live_feed_url:
        url=urlsplit(args.live_feed_url)
        same_origin=(not url.scheme and not url.netloc and url.path.startswith("/")
                     and not args.live_feed_url.startswith("//"))
        external=(url.scheme=="https" and bool(url.netloc))
        if not (same_origin or external) or url.username or url.password or url.fragment:
            p.error("--live-feed-url requires a same-origin /path or HTTPS URL, without credentials or fragment")
    data=json.loads(Path(args.input).read_text(encoding="utf-8"))
    backtest_path=Path(args.backtest)
    if backtest_path.exists():
        data["backtest_results"]=json.loads(backtest_path.read_text(encoding="utf-8"))
    # The lineup projection is also slate-scoped and never carried into new dates.
    lineup_path=Path(__file__).resolve().parents[1]/"data/lineups_2026-11-15.json"
    if data.get("slate_date_eastern")=="2026-11-15" and lineup_path.exists():
        lineup_data=json.loads(lineup_path.read_text(encoding="utf-8"))
        if lineup_data.get("as_of")==data["slate_date_eastern"]:
            data["lineup_profiles"]=lineup_data
    # Sourced coach analysis is snapshot-scoped: never silently reuse old coaching
    # assertions for a future slate or a team with an unverified new coach.
    coach_path=Path(__file__).resolve().parents[1]/"data/coaching_sources_2026-11-15.json"
    if data.get("slate_date_eastern")=="2026-11-15" and coach_path.exists():
        profiles=json.loads(coach_path.read_text(encoding="utf-8"))
        if profiles.get("as_of")=="2026-11-15":
            data["coaching_profiles"]=profiles
    dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    coverage=json.loads(Path(args.coverage_report).read_text(encoding="utf-8")) if args.coverage_report else None
    dest.write_text(render(data,live_feed_url=args.live_feed_url,coverage_review=coverage,hobby_mode=args.hobby_mode),encoding="utf8")
    print(f"Offline matchup screen generated: {dest} ({dest.stat().st_size:,} bytes)")
if __name__=="__main__":
    main()
