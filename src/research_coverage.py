"""Per-team, source-explicit research coverage inventory for current NHL slates.

Diagnostics only; a coverage report is NOT independent validation or a permit
to deliver. Publishing still requires the strict daily readiness gate.
"""
from __future__ import annotations

import argparse
from datetime import date
import json
from pathlib import Path

from src.verified_coaches import coaching_for_slate


def coverage(slate: dict, history: dict, lineup_audit: dict,
             coaching_library: dict, official_rosters: dict) -> dict:
    day = slate["slate_date_eastern"]
    date.fromisoformat(day)
    codes = sorted({entry["game"][side] for entry in slate.get("games", [])
                    for side in ("away", "home")})
    # Verify each team's coach review independently. A missing opponent
    # cannot erase an otherwise valid, source-reviewed team profile.
    coach_teams = {}
    for code in codes:
        one_team = {"slate_date_eastern": day,
                    "games": [{"game": {"away": code, "home": code}}]}
        profile = coaching_for_slate(one_team, coaching_library)
        if profile and code in profile.get("teams", {}):
            coach_teams[code] = profile["teams"][code]
    lineups = (slate.get("lineup_profiles") or {}).get("teams") or {}
    observed = set(lineups)
    lineup_errors = (lineup_audit or {}).get("issues") or {}
    official_history = (history or {}).get("teams") or {}
    roster_set = set(official_rosters or {})
    reports = {}
    for code in codes:
        blockers = []
        if code not in roster_set:
            blockers.append("official_roster_missing")
        if official_history.get(code, {}).get("status") != "official_verified":
            blockers.append("official_player_history_incomplete")
        if code not in observed:
            blockers.append("observed_lineup_and_pp_pk_missing")
        if code not in coach_teams:
            blockers.append("current_source_reviewed_coaching_missing")
        reports[code] = {
            "status": "source_complete" if not blockers else "incomplete",
            "blockers": blockers,
            "official_history_status": official_history.get(code, {}).get("status", "missing"),
            "official_roster_present": code in roster_set,
            "observed_lineup_present": code in observed,
            "observed_lineup_error": lineup_errors.get(code),
            "coaching_review_present": code in coach_teams,
        }
    return {
        "slate_date_eastern": day,
        "games": len(slate.get("games", [])),
        "teams_expected": len(codes),
        "teams_with_sources": sum(x["status"] == "source_complete" for x in reports.values()),
        "coaching_library_reviewed_on": coaching_library.get("reviewed_on"),
        "teams": reports,
        "status": "source_complete" if codes and all(
            x["status"] == "source_complete" for x in reports.values()) else "incomplete",
        "note": "Inventory only. Final readiness requires independent full-slate checks.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slate", required=True)
    parser.add_argument("--history-audit", required=True)
    parser.add_argument("--lineup-audit", required=True)
    parser.add_argument("--rosters", required=True)
    parser.add_argument("--coaching-library", default="data/verified_coaching_library.json")
    parser.add_argument("--output", default="dist/research_coverage.json")
    args = parser.parse_args()
    def read(path):
        return json.loads(Path(path).read_text(encoding="utf-8"))
    report = coverage(read(args.slate), read(args.history_audit),
                      read(args.lineup_audit), read(args.coaching_library),
                      read(args.rosters))
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n",
                      encoding="utf-8")
    print(json.dumps({"date": report["slate_date_eastern"],
                      "teams_with_sources": report["teams_with_sources"],
                      "teams_expected": report["teams_expected"],
                      "incomplete": {k: v["blockers"] for k,v in report["teams"].items()
                                     if v["blockers"]}}, ensure_ascii=False))


if __name__ == "__main__":
    main()
