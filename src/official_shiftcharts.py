"""Non-publishing official NHL shift-chart evidence diagnostics.

The NHL stats API supplies *player shifts*, not PP1/PP2/PK1/PK2 groups.
Never turn a shift into a claim of special-teams unit membership without
independently verified manpower and overlapping personnel analysis.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from urllib.parse import urlencode

from src.collect import fetch

BASE = "https://api.nhle.com/stats/rest/en/shiftcharts"


def shift_url(game_id: str | int) -> str:
    value = str(game_id)
    if not value.isdigit() or len(value) != 10:
        raise ValueError("Invalid official NHL game ID")
    return BASE + "?" + urlencode({"cayenneExp": f"gameId={value}"})


def inspect_shiftcharts(payload: dict, game_id: str | int) -> dict:
    """Verify source envelope, game match and player shift identity only."""
    url = shift_url(game_id)
    if not isinstance(payload, dict) or not isinstance(payload.get("data"), list):
        raise ValueError("NHL shiftcharts response missing data array")
    entries = payload["data"]
    issues = []
    seen = set()
    players = set()
    for index, row in enumerate(entries):
        if not isinstance(row, dict):
            issues.append(f"row {index}: malformed shift record")
            continue
        if str(row.get("gameId", "")) != str(game_id):
            issues.append(f"row {index}: shift belongs to a different game")
        ident = row.get("playerId")
        if not isinstance(ident, int) or ident <= 0:
            issues.append(f"row {index}: missing stable NHL player ID")
        else:
            players.add(ident)
        key = row.get("id")
        if not isinstance(key, int) or key in seen:
            issues.append(f"row {index}: missing or duplicate shift row ID")
        seen.add(key)
    if not entries:
        issues.append("NHL official shiftchart has no rows")
    return {"source_url": url, "game_id": str(game_id),
            "shift_rows": len(entries), "player_ids": sorted(players),
            "status": "available" if not issues else "unverified",
            "issues": issues,
            "pp_pk_units_verified": False,
            "note": "Shift rows alone never verify manpower, exact PP/PK groups or unit ranking."}


def collect_shiftchart(game_id: str | int, downloader=fetch) -> dict:
    url = shift_url(game_id)
    try:
        return inspect_shiftcharts(json.loads(downloader(url).decode("utf-8")),
                                   game_id)
    except Exception as exc:
        return {"source_url": url, "game_id": str(game_id),
                "status": "source_error", "shift_rows": 0, "player_ids": [],
                "issues": [f"{type(exc).__name__}: {str(exc)[:180]}"],
                "pp_pk_units_verified": False}


def add_shift_diagnostics(report: dict, rosters: dict,
                          downloader=fetch) -> dict:
    """Investigate previous games only for teams missing observation evidence.

    Shared previous-game IDs fetched once. New evidence cannot change
    source_complete_for_probe or publication_ready.
    """
    pending = {code: row for code, row in report.get("teams", {}).items()
               if "verified_observed_pp_pk_missing" in row.get("blockers", [])}
    by_game = {}
    games = {}
    for team in pending:
        game_id = rosters.get(team, {}).get("last_game_id")
        if game_id is None:
            by_game[team] = {"status": "no_official_previous_game",
                             "pp_pk_units_verified": False}
            continue
        try:
            key = str(game_id)
            if key not in games:
                games[key] = collect_shiftchart(key, downloader)
            source = games[key]
            by_game[team] = {
                "status": source["status"],
                "game_id": key, "source_url": source["source_url"],
                "shift_rows": source["shift_rows"],
                "issues": source["issues"],
                "pp_pk_units_verified": False,
            }
        except (ValueError, TypeError) as exc:
            by_game[team] = {"status": "source_error",
                             "issues": [str(exc)[:180]],
                             "pp_pk_units_verified": False}
    return {**report, "official_shiftchart_diagnostics": by_game,
            "official_shiftchart_games_checked": len(games),
            "publication_ready": False}


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--game-id", required=True)
    ap.add_argument("--output", default="dist/official_shiftchart_diagnostic.json")
    args = ap.parse_args()
    result = collect_shiftchart(args.game_id)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"game_id": result["game_id"],
                      "status": result["status"],
                      "shift_rows": result["shift_rows"],
                      "pp_pk_units_verified": False}))


if __name__ == "__main__":
    main()
