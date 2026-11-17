"""Fail-closed, source-aware prepublication audit for daily NHL briefings.

The collector and the approved v2.5 renderer have separate responsibilities.
A green collector run does NOT establish a complete player/lineup/coach briefing.
This module produces a machine-readable coverage report; only a separately
approved publishing job should treat ready_for_auto_publish=True as permission
to deploy. Never infer a role, a coach, or a roster member from a prior date.
"""
from __future__ import annotations

import argparse
from datetime import date as calendar_date
import json
import re
import unicodedata
from pathlib import Path


UNITS = ("PP1", "PP2", "PK1", "PK2")


def normalized_name(value: str) -> str:
    value = unicodedata.normalize("NFKD", str(value))
    value = "".join(c for c in value if not unicodedata.combining(c)).casefold()
    return re.sub(r"[^a-z0-9]+", " ", value).strip()


def official_roster_names(roster: dict) -> set[str]:
    """Extract skater names from an NHL /v1/roster/TEAM/current response."""
    names = set()
    for group in ("forwards", "defensemen"):
        for player in roster.get(group, []):
            first = player.get("firstName", {})
            last = player.get("lastName", {})
            if isinstance(first, dict):
                first = first.get("default", "")
            if isinstance(last, dict):
                last = last.get("default", "")
            if first and last:
                names.add(normalized_name(f"{first} {last}"))
    return names


def audit(snapshot: dict, slate: dict, rosters: dict | None = None,
          history_audit: dict | None = None,
          schedule_audit: dict | None = None) -> dict:
    date = slate.get("slate_date_eastern")
    source_date = snapshot.get("as_of")
    issues = []
    teams = {}
    game_checks = []
    roster_data = rosters or {}
    if history_audit is None:
        issues.append("Independent official player-history audit missing")
    if (not isinstance(schedule_audit, dict)
            or schedule_audit.get("status") != "verified"
            or schedule_audit.get("verified") is not True
            or schedule_audit.get("slate_date_eastern") != date):
        issues.append("Independent date-scoped official NHL schedule reconciliation missing or incomplete")
    if isinstance(schedule_audit, dict):
        issues.extend(f"Official schedule: {item}" for item in schedule_audit.get("issues", []))
    seen_game_ids = set()
    seen_clubs = set()
    for entry in slate.get("games", []):
        game = entry.get("game") or {}
        gid = str(game.get("id") or "")
        away, home = game.get("away"), game.get("home")
        problems = []
        if not gid or gid in seen_game_ids:
            problems.append("missing or duplicate NHL game ID")
        if not away or not home or away == home:
            problems.append("invalid participating teams")
        if away in seen_clubs or home in seen_clubs:
            problems.append("team appears in multiple slate games")
        if entry.get("data_status") != "ready":
            problems.append("matchup data incomplete or stale")
        if not isinstance(entry.get("player_opportunities"), dict) or not all(
            team in entry["player_opportunities"] for team in (away, home)
        ):
            problems.append("player screening missing for one or both teams")
        if gid:
            seen_game_ids.add(gid)
        seen_clubs.update(team for team in (away, home) if team)
        if problems:
            issues.append(f"{away}@{home} ({gid or 'unknown'}): {', '.join(problems)}")
        game_checks.append({"game_id": gid or None, "away": away, "home": home,
                            "status": "incomplete" if problems else "structure_verified",
                            "issues": problems})
    declared_count = slate.get("games_upcoming")
    if declared_count is not None and declared_count != len(game_checks):
        issues.append("Declared upcoming game count does not match slate games")

    for game in slate.get("games", []):
        match = game.get("game", {})
        for team in (match.get("away"), match.get("home")):
            if not team or team in teams:
                continue
            candidates = (game.get("player_opportunities") or {}).get(team, [])
            source_players = [
                p for p in snapshot.get("players", [])
                if p.get("latest_team") == team and p.get("l10")
            ]
            source_names = {normalized_name(p.get("player", "")) for p in source_players}
            roster_names = official_roster_names(roster_data[team]) if team in roster_data else set()
            candidate_names = {normalized_name(p.get("player", "")) for p in candidates}
            overlap = len(source_names & roster_names) if roster_names else None
            bad_candidates = sorted(candidate_names - roster_names) if roster_names else []
            matched_ratio = round(overlap / len(roster_names), 3) if roster_names else None
            player_status = "unverified"
            if roster_names:
                player_status = (
                    "invalid" if bad_candidates or matched_ratio < 0.5
                    else "verified"
                )
            official = ((history_audit or {}).get("teams") or {}).get(team, {})
            if official.get("status") != "official_verified":
                issues.append(f"{team}: independent official player-history collection incomplete")
            if not source_players:
                issues.append(f"{team}: no L10 skater histories in source")
            if not candidates:
                issues.append(
                    f"{team}: zero players pass default screening; "
                    "check source team assignments, freshness, and eligibility"
                )
            if bad_candidates:
                issues.append(f"{team}: candidates not on verified official current roster: {bad_candidates}")
            if roster_names and matched_ratio < 0.5:
                issues.append(
                    f"{team}: only {overlap}/{len(roster_names)} official skaters "
                    "found in provider L10 player history"
                )
            if not roster_names:
                issues.append(f"{team}: no independently verified current NHL roster")
            teams[team] = {
                "provider_l10_skaters": len(source_players),
                "screened_player_market_records": len(candidates),
                "screened_unique_players": len(candidate_names),
                "official_roster_skaters": len(roster_names) if roster_names else None,
                "provider_official_overlap": overlap,
                "provider_official_ratio": matched_ratio,
                "non_roster_candidates": bad_candidates,
                "player_coverage": player_status,
            }
    if not date or date != source_date:
        issues.append(f"Slate date {date} differs from source snapshot date {source_date}")
    if not slate.get("games"):
        issues.append("No upcoming games in slate")

    # Historical v2.5 renderer includes these ONLY when explicitly source-gated.
    # Their absence must not be silently described as 'complete'.
    lineups = slate.get("lineup_profiles") or {}
    coaches = slate.get("coaching_profiles") or {}
    lineups_ok = lineups.get("as_of") == date and bool(lineups.get("teams"))
    coaches_ok = coaches.get("as_of") == date and bool(coaches.get("teams"))
    for team in teams:
        lineup = (lineups.get("teams") or {}).get(team) if lineups_ok else None
        units = lineup.get("special_teams") if isinstance(lineup, dict) else None
        if not lineup:
            issues.append(f"{team}: current slate lineup is not verified")
        elif (
            not lineup.get("forwards") or not lineup.get("defense")
            or not lineup.get("goalies")
        ):
            issues.append(f"{team}: lineup positions/goalie evidence incomplete")
        unit_evidence=lineup.get("special_teams_evidence") if isinstance(lineup,dict) else None
        expected=(5,5,4,4)
        if (not isinstance(units,list) or len(units)!=4
                or any(not isinstance(unit,list) or len(unit)!=count
                       or len(set(unit))!=count for unit,count in zip(units,expected))
                or not isinstance(unit_evidence,dict)
                or not str(unit_evidence.get("source_url","")).startswith("https://")
                or unit_evidence.get("scope") not in ("observed_previous_game","projected")):
            issues.append(f"{team}: sourced PP1/PP2/PK1/PK2 coverage or provenance incomplete")
        if isinstance(unit_evidence, dict):
            observed = unit_evidence.get("observed_date")
            if unit_evidence.get("scope") == "observed_previous_game":
                try:
                    if not (calendar_date.fromisoformat(observed) <
                            calendar_date.fromisoformat(date)):
                        raise ValueError("observation is not before slate")
                    official_prior = roster_data.get(team, {}).get("last_game_date")
                    if official_prior and observed != official_prior:
                        raise ValueError("observation does not match official last game")
                except (TypeError, ValueError):
                    issues.append(f"{team}: previous-game PP/PK observation date missing, "
                                  "future, or inconsistent with official last game")
        profile=((coaches.get("teams") or {}).get(team) if coaches_ok else None)
        if not isinstance(profile,dict) or not all(
            isinstance(profile.get(field),str) and profile[field].strip()
            for field in ("name","style","commentary","implication","source_title","url")
        ) or not str(profile.get("url","")).startswith("https://"):
            issues.append(f"{team}: source-linked current coaching intelligence unavailable")
        elif profile.get("game_day_bench_status") == "unconfirmed":
            issues.append(f"{team}: acting coach identified but game-day bench unconfirmed")
        if isinstance(profile, dict) and profile.get("reviewed_on") is not None:
            try:
                age = (calendar_date.fromisoformat(date) -
                       calendar_date.fromisoformat(profile["reviewed_on"])).days
                if not 0 <= age <= 7:
                    raise ValueError("coach source review too old or future")
            except (ValueError, TypeError):
                issues.append(f"{team}: coaching evidence has invalid or expired individual review date")
    result = {
        "slate_date_eastern": date,
        "snapshot_as_of": source_date,
        "games": len(slate.get("games", [])),
        "teams": teams,
        "game_checks": game_checks,
        "official_schedule": schedule_audit or {"status": "unverified", "verified": False},
        "lineups_source_dated": lineups_ok,
        "coaching_profiles_present": coaches_ok,
        "issues": issues,
        "ready_for_auto_publish": len(issues) == 0,
        "explanation": (
            "Collection success is not publication readiness. Historical/projection "
            "status and independently sourced rosters, units and coaches are required."
        ),
    }
    return result


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--snapshot", required=True)
    ap.add_argument("--slate", required=True)
    ap.add_argument("--rosters", help="Optional JSON object of independently retrieved NHL roster responses")
    ap.add_argument("--history-audit", help="Official gamecenter history verification report")
    ap.add_argument("--schedule-audit", help="Independent official NHL date-scoped schedule reconciliation")
    ap.add_argument("--output", default="data/daily_readiness.json")
    ap.add_argument("--require-complete", action="store_true")
    args = ap.parse_args()
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    slate = json.loads(Path(args.slate).read_text(encoding="utf-8"))
    rosters = json.loads(Path(args.rosters).read_text(encoding="utf-8")) if args.rosters else None
    history = json.loads(Path(args.history_audit).read_text(encoding="utf-8")) if args.history_audit else None
    schedule = json.loads(Path(args.schedule_audit).read_text(encoding="utf-8")) if args.schedule_audit else None
    result = audit(snapshot, slate, rosters, history, schedule)
    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"Daily briefing ready: {result['ready_for_auto_publish']}; "
          f"issues: {len(result['issues'])}; report: {output}")
    if not result["ready_for_auto_publish"]:
        print(json.dumps({"readiness_issues": result["issues"], "teams": result["teams"]}, ensure_ascii=False))
    if args.require_complete and not result["ready_for_auto_publish"]:
        raise SystemExit("Incomplete daily briefing: publication blocked")


if __name__ == "__main__":
    main()
