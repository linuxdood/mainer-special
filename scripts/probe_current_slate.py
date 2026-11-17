"""Read-only current NHL slate evidence probe for PR diagnostics.

Does not generate a briefing, write approved data snapshots, contact Sites,
or relax publication readiness. Records exact per-club source gaps.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from src.collect import fetch
from src.fetch_official_rosters import fetch_team, last_completed_game_skaters
from src.official_slate_verify import official_games, SCORE_URL
from src.observed_lineups import collect as collect_lineups
from src.official_shiftcharts import add_shift_diagnostics
from src.official_manpower_events import add_event_diagnostics
from src.verified_coaches import coach_for_team

EASTERN = ZoneInfo("America/Toronto")
COACH_LIB = Path(__file__).resolve().parents[1] / "data/verified_coaching_library.json"


def roster_evidence(team: str, day: str) -> dict:
    """Capture roster and last-game identities separately; errors stay visible."""
    record = {}
    try:
        record.update(fetch_team(team))
    except Exception as exc:
        record["fetch_error"] = f"{type(exc).__name__}: {str(exc)[:180]}"
        return record
    try:
        record.update(last_completed_game_skaters(team, day))
    except Exception as exc:
        record["last_game_fetch_error"] = f"{type(exc).__name__}: {str(exc)[:180]}"
    return record


def probe(day: str, scoreboard: dict, roster_getter,
          lineup_getter=None, library: dict | None=None) -> dict:
    games = official_games(scoreboard, day)
    teams = sorted({game[key] for game in games for key in ("away", "home")})
    slate = {"slate_date_eastern": day,
             "games": [{"game": game} for game in games]}
    rosters = {code: roster_getter(code, day) for code in teams}
    profiles, audit = collect_lineups(slate, rosters, getter=lineup_getter)
    lib = library if library is not None else json.loads(
        COACH_LIB.read_text(encoding="utf-8"))
    review = {}
    for code in teams:
        roster = rosters.get(code) or {}
        coach = coach_for_team(code, day, lib)
        observation = (profiles.get("teams") or {}).get(code)
        blockers = []
        if not roster.get("forwards") or not roster.get("defensemen"):
            blockers.append("official_roster_unavailable")
        if not roster.get("last_game_date") or not roster.get("last_game_skaters"):
            blockers.append("official_previous_game_unavailable")
        if not observation:
            blockers.append("verified_observed_pp_pk_missing")
        if coach is None:
            blockers.append("dated_coaching_research_missing")
        elif coach.get("game_day_bench_status") == "unconfirmed":
            blockers.append("game_day_bench_unconfirmed")
        review[code] = {
            "status": "source_complete_for_probe" if not blockers else "incomplete",
            "blockers": blockers,
            "observed_date": ((observation or {}).get("special_teams_evidence")
                              or {}).get("observed_date"),
            "roster_last_game_date": roster.get("last_game_date"),
            "roster_error": roster.get("fetch_error"),
            "last_game_error": roster.get("last_game_fetch_error"),
            "lineup_error": audit.get("issues", {}).get(code),
            "lineup_issue_type": audit.get("issue_types", {}).get(code),
            "coaching_role_status": (coach or {}).get("role_status", "head_reviewed"),
            "coach_name": (coach or {}).get("name"),
            "coach_reviewed_on": (coach or {}).get("reviewed_on"),
            "coach_source_title": (coach or {}).get("source_title"),
            "coach_source_url": (coach or {}).get("url"),
            "coach_commentary": (coach or {}).get("commentary"),
            "coach_implication": (coach or {}).get("implication"),
            "lineup_source_url": ((observation or {}).get("special_teams_evidence")
                                  or {}).get("source_url"),
        }
    return {
        "schema": "mainer-current-slate-source-probe-v1",
        "date_eastern": day, "official_scoreboard": f"{SCORE_URL}/{day}",
        "game_ids": [game["id"] for game in games],
        "matchups": games,
        "games": len(games), "teams_expected": len(teams),
        "teams_with_source_evidence": sum(
            item["status"] == "source_complete_for_probe" for item in review.values()),
        "teams": review, "lineup_audit": audit,
        "publication_ready": False,
        "note": "Diagnostic source probe only; no player-history or full readiness certification.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--date", help="Eastern slate YYYY-MM-DD; defaults to today ET")
    parser.add_argument("--output", default="dist/current_slate_source_probe.json")
    args = parser.parse_args()
    day = args.date or datetime.now(timezone.utc).astimezone(
        EASTERN).date().isoformat()
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        scoreboard = json.loads(fetch(f"{SCORE_URL}/{day}").decode("utf-8"))
        games = official_games(scoreboard, day)
        clubs = sorted({g[k] for g in games for k in ("away", "home")})
        # Source requests are bounded; no secrets or staging endpoints involved.
        rosters = {}
        with ThreadPoolExecutor(max_workers=4) as executor:
            futures = {executor.submit(roster_evidence, team, day): team
                       for team in clubs}
            for future in as_completed(futures):
                rosters[futures[future]] = future.result()
        report = probe(day, scoreboard, lambda code, _: rosters[code])
        # A secondary diagnostic only for unresolved PP/PK observations.
        # NHL shift charts cannot establish ranked special-team units alone.
        report = add_shift_diagnostics(report, rosters)
        report = add_event_diagnostics(report, rosters)
    except Exception as exc:
        report = {"schema": "mainer-current-slate-source-probe-v1",
                  "date_eastern": day, "publication_ready": False,
                  "status": "source_error",
                  "issues": [f"{type(exc).__name__}: {str(exc)[:240]}"]}
    target.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(json.dumps({"date": day, "games": report.get("games"),
                      "teams_expected": report.get("teams_expected"),
                      "teams_with_source_evidence": report.get("teams_with_source_evidence"),
                      "official_shiftchart_games_checked": report.get("official_shiftchart_games_checked"),
                      "official_manpower_games_checked": report.get("official_manpower_games_checked"),
                      "official_manpower_sampled_teams": sum(v.get("overlap_status") in ("sampled", "sampled_partial")
                          for v in report.get("official_manpower_event_diagnostics", {}).values()),
                      "official_team_mapped_samples": sum(v.get("team_mapped_samples", 0)
                          for v in {str(x.get("game_id")): x for x in
                                  report.get("official_manpower_event_diagnostics", {}).values()}.values()),
                      "official_exact_instantaneous_count_samples": sum(
                          v.get("exact_instantaneous_count_samples", 0)
                          for v in {str(x.get("game_id")): x for x in
                                  report.get("official_manpower_event_diagnostics", {}).values()}.values()),
                      "official_manpower_status_by_team": {
                          team: {"event_state_status": status.get("event_state_status"),
                                 "manpower_event_count": status.get("manpower_event_count"),
                                 "overlap_status": status.get("overlap_status"),
                                 "excluded_shift_rows": status.get("excluded_shift_rows", 0),
                                 "team_mapping_status": status.get("team_mapping_status"),
                                 "team_mapped_samples": status.get("team_mapped_samples", 0),
                                 "exact_instantaneous_count_samples": status.get("exact_instantaneous_count_samples", 0),
                                 "instantaneous_count_patterns": status.get("instantaneous_count_patterns", {}),
                                 "issues": status.get("issues", [])}
                          for team, status in report.get("official_manpower_event_diagnostics", {}).items()},
                      "official_shiftchart_available": sum(v.get("status") == "available"
                            for v in report.get("official_shiftchart_diagnostics", {}).values()),
                      "source_error": report.get("issues"),
                      "missing": {team: {"blockers": row["blockers"],
                                          "lineup_error": row["lineup_error"],
                                          "lineup_issue_type": row["lineup_issue_type"],
                                          "roster_error": row["roster_error"],
                                          "last_game_error": row["last_game_error"]}
                                  for team, row in report.get("teams", {}).items()
                                  if row["blockers"]}},
                     ensure_ascii=False))
    print(f"Diagnostic report: {target}; publication_ready=false always")


if __name__ == "__main__":
    main()
