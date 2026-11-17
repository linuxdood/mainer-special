"""Turn a date-scoped source probe into an unpublished *incomplete* v2.6 QA slate.

Never infer skater opportunities, PP/PK units, 5v5 pressure or coaching systems.
This is NOT a verified briefing and must never be consumed by auto-publish.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
from datetime import date, datetime, timezone
import json
from pathlib import Path

from src.team_assets import collect as collect_team_assets


def fetch_assets(report: dict, *, collect_one=collect_team_assets) -> dict:
    """Read only official NHL schedule/form and logo artwork, per club, bounded fanout."""
    day = report["date_eastern"]
    current = date.fromisoformat(day)
    # A calendar-year rollover occurs during the NHL season.
    year = current.year if current.month >= 8 else current.year - 1
    teams = sorted(report["teams"])
    output = {"teams": {}, "logo_assets": {},
              "audit": {"form_ok": [], "form_missing": {},
                        "logos_ok": [], "logos_missing": {}}}
    def load(team: str):
        return team, collect_one([team], str(year), day)
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(load, code) for code in teams]
        for future in as_completed(futures):
            try:
                code, result = future.result()
            except Exception:
                # A single bad source must never abort a separate team's real data.
                continue
            for key in ("teams", "logo_assets"):
                if code in result.get(key, {}):
                    output[key][code] = result[key][code]
            for key in output["audit"]:
                part = (result.get("audit") or {}).get(key)
                if isinstance(output["audit"][key], list) and isinstance(part, list):
                    output["audit"][key].extend(part)
                elif isinstance(output["audit"][key], dict) and isinstance(part, dict):
                    output["audit"][key].update(part)
    for code in teams:
        if code not in output["teams"] and code not in output["audit"]["form_missing"]:
            output["audit"]["form_missing"][code] = "Official source unavailable"
        if code not in output["logo_assets"] and code not in output["audit"]["logos_missing"]:
            output["audit"]["logos_missing"][code] = "Official artwork unavailable"
    return output


def build(report: dict, *, generated_at: str | None = None, assets: dict | None = None) -> dict:
    if not isinstance(report, dict) or report.get("schema") != "mainer-current-slate-source-probe-v1":
        raise ValueError("Current-slate probe schema required")
    day = report.get("date_eastern")
    games = report.get("matchups")
    if not isinstance(day, str) or not isinstance(games, list) or not games:
        raise ValueError("Dated official NHL matchups missing")
    if report.get("publication_ready") is not False:
        raise ValueError("Review must be explicitly nonpublishing")
    if report.get("games") != len(games):
        raise ValueError("Official game count mismatch")
    if not isinstance(report.get("teams"), dict):
        raise ValueError("Source coverage teams missing")
    assets = assets or {"teams": {}, "logo_assets": {},
                        "audit": {"form_ok": [], "form_missing": {},
                                  "logos_ok": [], "logos_missing": {}}}
    stamps = generated_at or datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")
    known_ids, known_teams = set(), set()
    slate = []
    for game in games:
        if not isinstance(game, dict):
            raise ValueError("Malformed NHL matchup")
        ident = str(game.get("id") or "")
        away, home = game.get("away"), game.get("home")
        if not ident.isdigit() or len(ident) != 10 or ident in known_ids:
            raise ValueError("Invalid or duplicate NHL game ID")
        if (not isinstance(away, str) or not isinstance(home, str) or not away or not home
                or away == home or away in known_teams or home in known_teams):
            raise ValueError("Invalid or duplicated matchup clubs")
        if away not in report["teams"] or home not in report["teams"]:
            raise ValueError("A matchup club has no coverage-status record")
        start = game.get("start_utc")
        if not isinstance(start, str) or not start:
            raise ValueError("Official NHL game start missing")
        known_ids.add(ident)
        known_teams.update((away, home))
        slate.append({
            "game": {"id": ident, "away": away, "home": home, "start_utc": start,
                     "game_state": game.get("game_state") or "unknown"},
            "data_status": "incomplete",
            "away_team": {}, "home_team": {},
            "player_opportunities": {away: [], home: []},
            "tactical_signals": {"away_attacking_home": [], "home_attacking_away": []},
            "last10_form": {"away": assets["teams"].get(away, []),
                            "home": assets["teams"].get(home, [])},
            "team_logos": {"away": assets["logo_assets"].get(away),
                           "home": assets["logo_assets"].get(home)},
            "matchup_assessment": {
                "status": "insufficient_data", "lean": None, "notes": [],
                "limitations": "Current review has no verified 5v5 matchup profile."},
            "review_interest": {"level": "unavailable", "label": "Research not yet verified",
                                "reasons": ["No independently verified player/matchup assessment"]},
        })
    if report.get("teams_expected") != len(known_teams):
        raise ValueError("Official club count mismatch")
    if set(report["teams"]) != known_teams:
        raise ValueError("Coverage club identities do not match slate")
    return {
        "schema_version": "mainer-matchups-v1",
        "slate_date_eastern": day,
        "data_snapshot_as_of": day,
        "generated_at_utc": stamps,
        "games_upcoming": len(slate),
        "games": slate,
        "slate_shortlist": [],
        "review_only": True,
        "publication_ready": False,
        "source_status": "incomplete_current_slate_coverage",
        "source_url": report.get("official_scoreboard"),
        "team_asset_audit": assets["audit"],
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", required=True)
    parser.add_argument("--fetch-team-assets", action="store_true",
                        help="Read NHL official completed-game form and official team SVG artwork")
    parser.add_argument("--output", default="dist/current_slate_review_matchups.json")
    args = parser.parse_args()
    report = json.loads(Path(args.report).read_text(encoding="utf-8"))
    assets = fetch_assets(report) if args.fetch_team_assets and report.get("status") != "source_error" else None
    result = build(report, assets=assets)
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"output": str(dest), "games": result["games_upcoming"],
                      "review_only": True, "publication_ready": False,
                      "official_l10_form_teams": len(result["team_asset_audit"]["form_ok"]),
                      "official_logo_teams": len(result["team_asset_audit"]["logos_ok"])}))


if __name__ == "__main__":
    main()
