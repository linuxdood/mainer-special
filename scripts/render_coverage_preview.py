"""Render a separate, read-only current-slate *coverage review* artifact.

This is explicitly NOT the approved v2.6 briefing, a transport envelope,
or evidence that any NHL lineup is confirmed for the upcoming game.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from html import escape
import json
from pathlib import Path
from urllib.parse import urlparse

CSS = """
:root{color-scheme:dark;font-family:Inter,ui-sans-serif,system-ui,-apple-system,sans-serif;
background:#101114;color:#eceeea}*{box-sizing:border-box}
body{margin:0}main{width:min(1180px,calc(100% - 32px));margin:0 auto;padding:40px 0 75px}
h1{font-size:clamp(28px,4vw,43px);letter-spacing:-.05em;margin:8px 0 8px}
h2{font-size:16px;letter-spacing:-.01em;margin:0 0 16px}
p{line-height:1.5}.eyebrow{color:#a4ad9a;text-transform:uppercase;font-size:11px;letter-spacing:.16em}
.sub{color:#b4b9b1;margin:0}.notice{padding:14px 17px;border:1px solid #4d4940;border-radius:11px;
margin:24px 0;background:#22211d;color:#e9dcbd;font-size:13px}
.metrics{display:grid;grid-template-columns:repeat(3,1fr);gap:12px;margin:24px 0}
.metric{border:1px solid #30343a;border-radius:12px;background:#181b1d;padding:18px}
.metric strong{display:block;font-size:28px;letter-spacing:-.05em}
.metric small{color:#a7aea6;font-size:12px}
.toolbar{display:flex;gap:8px;flex-wrap:wrap;margin:24px 0 16px}
button{border:1px solid #4c5450;background:#1a1e1d;color:#ddd;padding:10px 14px;border-radius:9px;
cursor:pointer;font:inherit;font-size:12px}button[aria-pressed=true]{background:#d5e1cc;color:#111}
.matchups{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}
.game{border:1px solid #343935;background:#191c1d;border-radius:13px;padding:19px}
.game h2{font-size:20px;font-weight:600;margin-bottom:5px}
.meta{color:#a4aea5;font-size:12px}.team-row{padding:15px 0;border-top:1px solid #343935}
.team-row:first-of-type{margin-top:14px}.team-head{display:flex;align-items:center;justify-content:space-between;gap:12px}
.team-head strong{font-size:14px}.state{font-size:11px;color:#d5e1cc}
.state.missing{color:#e0bca2}.facts{font-size:12px;color:#b1b9b2;margin-top:8px}
.facts p{margin:7px 0}.short{color:#cbd4c5}
a{color:#d5e5c6;text-underline-offset:3px}
.empty{padding:32px;color:#a9b0a8;border:1px dashed #3f4741;border-radius:11px}
footer{padding-top:28px;color:#88938a;font-size:12px}
@media(max-width:780px){.matchups{grid-template-columns:1fr}.metrics{grid-template-columns:1fr}}
"""


def clean_url(value: object) -> str | None:
    if not isinstance(value, str):
        return None
    parts = urlparse(value)
    return value if parts.scheme == "https" and bool(parts.netloc) else None


def html_link(url: object, text: str) -> str:
    safe = clean_url(url)
    return f'<a href="{escape(safe, quote=True)}" rel="noopener noreferrer" target="_blank">{escape(text)}</a>' if safe else ""


def nice_time(value: object) -> str:
    if not isinstance(value, str):
        return "Time unverified"
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(
            __import__("zoneinfo").ZoneInfo("America/Toronto")).strftime("%-I:%M %p ET")
    except (ValueError, TypeError, OverflowError):
        return "Time unverified"


def render(report: dict) -> str:
    """Present verified source presence without treating the whole slate as ready."""
    date = escape(str(report.get("date_eastern") or "Unknown date"))
    matchups = report.get("matchups") or []
    teams = report.get("teams") or {}
    count = int(report.get("teams_with_source_evidence") or 0)
    expected = int(report.get("teams_expected") or 0)
    samples = report.get("official_manpower_event_diagnostics") or {}
    game_markup = []
    for game in matchups:
        if not isinstance(game, dict):
            continue
        away, home = str(game.get("away") or ""), str(game.get("home") or "")
        if not away or not home:
            continue
        rows = []
        complete = True
        for code in (away, home):
            item = teams.get(code) or {}
            good = item.get("status") == "source_complete_for_probe"
            complete = complete and good
            title = "Limited evidence present" if good else "Incomplete evidence"
            problems = item.get("blockers") or []
            issue = item.get("lineup_issue_type")
            facts = []
            if item.get("observed_date"):
                facts.append(f'<p>Previous-game observed units: {escape(str(item["observed_date"]))}</p>')
            elif issue:
                facts.append(f'<p>Observed units: unavailable ({escape(str(issue).replace("_"," "))})</p>')
            if item.get("roster_last_game_date"):
                facts.append(f'<p>Official previous game: {escape(str(item["roster_last_game_date"]))}</p>')
            if item.get("coach_name"):
                name = escape(str(item["coach_name"]))
                ref = html_link(item.get("coach_source_url"), "Coaching source")
                facts.append(f'<p>Coaching research: {name} {ref}</p>')
                if item.get("coach_commentary"):
                    facts.append(f'<p>{escape(str(item["coach_commentary"]))}</p>')
            else:
                facts.append("<p>Coaching research not verified</p>")
            if item.get("coach_implication"):
                facts.append(f'<p class="short">{escape(str(item["coach_implication"]))}</p>')
            if item.get("lineup_source_url") and good:
                facts.append(f'<p>{html_link(item["lineup_source_url"], "Previous-game lineup source")}</p>')
            if problems:
                facts.append(f'<p>Unresolved: {escape(", ".join(map(str, problems)).replace("_"," "))}</p>')
            if code in samples:
                diag = samples[code]
                exact = diag.get("exact_instantaneous_count_samples", 0)
                facts.append(f'<p>Official event samples: {int(exact)} exact instantaneous counts; <strong>not verified PP/PK units</strong></p>')
            rows.append(f'<section class="team-row"><div class="team-head"><strong>{escape(code)}</strong>'
                        f'<span class="state {" " if good else "missing"}">{title}</span></div>'
                        f'<div class="facts">{"".join(facts)}</div></section>')
        full = "complete" if complete else "incomplete"
        game_markup.append(f'<article class="game" data-state="{full}">'
                           f'<h2>{escape(away)} <span class="meta">at</span> {escape(home)}</h2>'
                           f'<div class="meta">{nice_time(game.get("start_utc"))}</div>'
                           f'{"".join(rows)}</article>')
    content = "".join(game_markup) if game_markup else (
        '<section class="empty">No validated matchup list was available. This is not a briefing.</section>')
    headline = "Review of currently collected NHL research, not a verified daily briefing."
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="robots" content="noindex,nofollow">
<title>MAINER SPECIAL · Current-slate research coverage</title>
<style>{CSS}</style></head><body><main>
<div class="eyebrow">MAINER SPECIAL / Unpublished research preview</div>
<h1>Current-slate coverage</h1><p class="sub">{date} · {escape(headline)}</p>
<div class="notice"><strong>Not publication-ready.</strong> This page is a read-only, incomplete research
preview. Prior-game observations are <strong>not tonight's confirmed lineups</strong>.
Coaching research is sourced context, not proof of a current tactical deployment.
No inferred PP1/PP2/PK1/PK2 units or player opportunities are shown.</div>
<section class="metrics" aria-label="Coverage overview">
<div class="metric"><strong>{len(matchups)}</strong><small>Official NHL matchups listed</small></div>
<div class="metric"><strong>{count}/{expected}</strong><small>Clubs passing limited source checks</small></div>
<div class="metric"><strong>{max(0,expected-count)}</strong><small>Clubs with source gaps</small></div>
</section>
<div class="toolbar" aria-label="Filter games">
<button type="button" data-filter="all" aria-pressed="true">All matchups</button>
<button type="button" data-filter="incomplete" aria-pressed="false">Needs evidence</button>
<button type="button" data-filter="complete" aria-pressed="false">Limited evidence present</button>
</div>
<section class="matchups" aria-label="Games">{content}</section>
<footer>Coverage source: official NHL scoreboard, official previous-game identities, and
source-linked third-party lineup observations. Source availability does not equal complete
statistical readiness. Unpublished GitHub Actions preview; no changes to the approved v2.6 interface.</footer>
</main><script>
for(const b of document.querySelectorAll('[data-filter]')) b.addEventListener('click',()=>{{
 const state=b.dataset.filter;
 for(const control of document.querySelectorAll('[data-filter]'))
    control.setAttribute('aria-pressed', String(control===b));
 for(const card of document.querySelectorAll('.game'))
    card.hidden=state!=='all'&&card.dataset.state!==state;
}});
</script></body></html>"""


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--output", default="dist/Mainer_Special_Current_Slate_Coverage.html")
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(report), encoding="utf-8")
    print(f"Unpublished coverage review: {out}; publication_ready=false always")


if __name__ == "__main__":
    main()
