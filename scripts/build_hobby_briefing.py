"""Usable-first NHL hobby briefing. Only schedule identity/date gates publication.

Source-backed team form, players, 5v5 and other research are optional and may
be incomplete. Never rebrand missing figures as zero or make up candidates.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from src.collect import fetch
from src.matchups import UPCOMING, prior_day
from src.shortlist import shortlist
from src.verified_coaches import enrich as enrich_coaches
from src.official_slate_verify import SCORE_URL, official_games
from scripts.build_current_slate_review import build as minimal_review, fetch_assets

EASTERN = ZoneInfo("America/Toronto")
SCHEMA = "mainer-hobby-briefing-v1"


def build(day, scoreboard, *, assets=None, research=None, lineups=None,
          generated_at=None, strict_history=False, coaching_library=None):
    games = official_games(scoreboard, day)
    now = datetime.now(timezone.utc)
    generated_at = generated_at or now.isoformat()
    assembled_at = datetime.fromisoformat(generated_at.replace("Z", "+00:00"))
    if assembled_at.tzinfo is None:
        raise ValueError("Generated timestamp requires a timezone")
    if not games:
        # Valid no-game days are publishable as an empty slate.
        teams = {}
    else:
        teams = {code: {"status": "unverified", "blockers": []}
                 for g in games for code in (g["away"], g["home"])}
    probe = {"schema": "mainer-current-slate-source-probe-v1", "date_eastern": day,
             "publication_ready": False, "matchups": games,
             "games": len(games), "teams_expected": len(teams), "teams": teams,
             "official_scoreboard": f"{SCORE_URL}/{day}"}
    if games:
        slate = minimal_review(probe, generated_at=generated_at, assets=assets)
    else:
        slate = {"schema_version": "mainer-matchups-v1", "slate_date_eastern": day,
                 "data_snapshot_as_of": day, "generated_at_utc": generated_at,
                 "games_upcoming": 0, "games": [], "slate_shortlist": [],
                 "review_only": True, "publication_ready": False,
                 "team_asset_audit": (assets or {}).get("audit", {})}
    used_research = 0
    if isinstance(research, dict) and (research.get("schema_version") == "mainer-matchups-v1"
            and research.get("slate_date_eastern") == day
            and research.get("data_snapshot_as_of") == (prior_day(day) if strict_history else day)):
        old = {str(x.get("game", {}).get("id")): x for x in research.get("games", [])}
        for row in slate["games"]:
            original = old.get(str(row["game"]["id"]))
            if not original:
                continue
            ref = original.get("game", {})
            same_start = False
            try:
                left = datetime.fromisoformat(str(ref.get("start_utc")).replace("Z", "+00:00"))
                right = datetime.fromisoformat(str(row["game"]["start_utc"]).replace("Z", "+00:00"))
                same_start = left == right and left.tzinfo is not None
            except (TypeError, ValueError):
                pass
            if (str(ref.get("id")) != str(row["game"]["id"])
                    or any(ref.get(key) != row["game"].get(key)
                           for key in ("away", "home")) or not same_start):
                continue
            for field in ("away_team", "home_team", "player_opportunities",
                          "tactical_signals", "matchup_assessment", "review_interest",
                          "all_situations_pressure", "source_freshness"):
                if field in original:
                    row[field] = original[field]
            if original.get("last10_form", {}).get("away") and not row["last10_form"]["away"]:
                row["last10_form"] = original["last10_form"]
            if original.get("team_logos", {}).get("away") and not row["team_logos"]["away"]:
                row["team_logos"] = original["team_logos"]
            # "ready" concerns verified 5v5/players, NOT global readiness.
            row["data_status"] = original.get("data_status", "incomplete")
            used_research += 1
        if used_research and strict_history:
            slate["historical_games_through"] = prior_day(day)
            slate["source_snapshot_collected_at_utc"] = research.get("source_snapshot_collected_at_utc")
            slate["research_generated_at_utc"] = research.get("generated_at_utc")
            slate["slate_shortlist"] = shortlist([
                row if row["game"]["game_state"] in UPCOMING and
                datetime.fromisoformat(row["game"]["start_utc"]) > assembled_at
                else {**row, "data_status": "started"}
                for row in slate["games"]
            ])
        if used_research and not strict_history:
            slate["slate_shortlist"] = [x for x in research.get("slate_shortlist", [])
                if isinstance(x, dict) and isinstance(x.get("game_index"), int)
                and 0 <= x["game_index"] < len(slate["games"])
                and slate["games"][x["game_index"]]["data_status"] == "ready"
                and str(slate["games"][x["game_index"]]["game"]["id"]) == str(x.get("game_id"))]
            for key in ("lineup_profiles", "coaching_profiles", "backtest_results"):
                item = research.get(key)
                if item and item.get("as_of") == day:
                    slate[key] = item
    # Reuse existing dated lineup collector independently of optional team/player success.
    # Collectors are partial by design: never require every team or every unit.
    if isinstance(lineups, dict) and lineups.get("as_of") == day and isinstance(lineups.get("teams"), dict):
        matching_teams = {t for row in slate["games"] for t in
                          (row["game"]["away"], row["game"]["home"])}
        filtered = {team: entry for team, entry in lineups["teams"].items()
                    if team in matching_teams and isinstance(entry, dict)
                    and "0000-00-00" < entry.get("lineup_evidence", {}).get("observed_date", "") < day
                    and entry.get("lineup_evidence", {}).get("source_url", "").startswith("https://")}
        if filtered:
            slate["lineup_profiles"] = {**lineups, "teams": filtered}
    if strict_history:
        slate = enrich_coaches(slate, coaching_library, allow_partial=True)
    slate["review_only"] = False
    slate["publication_ready"] = False  # comprehensive certification is separately gated
    slate["hobby_release"] = True
    slate["source_status"] = "partial_hobby_research"
    slate["schedule_source"] = f"{SCORE_URL}/{day}"
    quality = {"schedule": "official_nhl",
               "team_form_covered": sum(bool(g["last10_form"].get(side))
                    for g in slate["games"] for side in ("away", "home")),
               "research_matchups_used": used_research,
               "research_matchups_total": len(games),
               "ready_research_matchups": sum(g["data_status"] == "ready" for g in slate["games"]),
               "lineup_teams": len(slate.get("lineup_profiles", {}).get("teams", {})),
               "coaching_teams": len(slate.get("coaching_profiles", {}).get("teams", {})),
               "missing_optional_evidence_is_not_zero": True}
    return {"schema_version": SCHEMA, "slate_date_eastern": day,
            "generated_at_utc": generated_at, "quality": quality,
            "briefing": slate}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--day", help="Eastern NHL slate day, defaults to today")
    p.add_argument("--research", help="Optional same-day matchups JSON")
    p.add_argument("--lineups", help="Optional dated observed previous-game lineup JSON")
    p.add_argument("--output", default="dist/hobby_briefing.json")
    p.add_argument("--html", default="dist/Mainer_Special_Hobby_Briefing.html")
    args = p.parse_args()
    day = args.day or datetime.now(timezone.utc).astimezone(EASTERN).date().isoformat()
    source = json.loads(fetch(f"{SCORE_URL}/{day}").decode("utf-8"))
    games = official_games(source, day)
    if games:
        team_ids = {t for g in games for t in (g["away"], g["home"])}
        probe = {"date_eastern": day, "teams": {t: {} for t in team_ids}}
        assets = fetch_assets(probe)
    else:
        assets = None
    research = None
    if args.research and Path(args.research).exists():
        research = json.loads(Path(args.research).read_text(encoding="utf8"))
    lineups = json.loads(Path(args.lineups).read_text(encoding="utf8")) if args.lineups and Path(args.lineups).exists() else None
    result = build(day, source, assets=assets, research=research, lineups=lineups)
    write(result, args.output, args.html)


def write(result, output, html_output):
    target = Path(output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, separators=(",", ":"), ensure_ascii=False) + "\n", encoding="utf8")
    from src.render_matchups import render
    html = Path(html_output)
    html.parent.mkdir(parents=True, exist_ok=True)
    html.write_text(render(result["briefing"]), encoding="utf8")
    print(json.dumps({"slate_date": result["slate_date_eastern"], "games": result["briefing"]["games_upcoming"],
                      "quality": result["quality"], "json": str(target),
                      "html": str(html), "deployment": "not performed"}))


if __name__ == "__main__":
    main()
