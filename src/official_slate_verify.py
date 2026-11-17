"""Re-fetch and reconcile the complete date-scoped NHL pregame scoreboard.

This is an independent HTTP retrieval from the NHL's scoreboard, not a second
independent data publisher. Collection failures and started games fail closed.
An officially empty date is identified explicitly, never passed as a briefing.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
from zoneinfo import ZoneInfo

from src.collect import canonical, fetch

SCORE_URL = "https://api-web.nhle.com/v1/score"
EASTERN = ZoneInfo("America/Toronto")
PREGAME = {"FUT", "PRE"}


def utc(value: str) -> datetime:
    result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if result.tzinfo is None or result.utcoffset() is None:
        raise ValueError("NHL game start has no timezone")
    return result.astimezone(timezone.utc)


def official_games(payload: dict, day: str) -> list[dict]:
    if not isinstance(payload, dict) or not isinstance(payload.get("games"), list):
        raise ValueError("NHL scoreboard missing games list")
    rows = []
    ids = set()
    clubs = set()
    for raw in payload["games"]:
        if not isinstance(raw, dict):
            raise ValueError("Malformed NHL scoreboard game")
        if raw.get("gameType") != 2:  # NHL regular season
            continue
        start = utc(raw["startTimeUTC"])
        if start.astimezone(EASTERN).date().isoformat() != day:
            continue
        gid = str(raw.get("id") or "")
        away = canonical((raw.get("awayTeam") or {}).get("abbrev") or "")
        home = canonical((raw.get("homeTeam") or {}).get("abbrev") or "")
        state = str(raw.get("gameState") or "").upper()
        if not gid or not away or not home or away == home or not state:
            raise ValueError(f"Incomplete official matchup {gid}")
        if gid in ids or away in clubs or home in clubs:
            raise ValueError(f"Duplicate official NHL game/team for {gid}")
        ids.add(gid)
        clubs.update((away, home))
        rows.append({"id": gid, "away": away, "home": home,
                     "start_utc": start.isoformat(), "game_state": state})
    return sorted(rows, key=lambda g: g["id"])


def reconcile(slate: dict, official: dict, checked_at: datetime | None = None) -> dict:
    day = slate.get("slate_date_eastern")
    date.fromisoformat(day)
    checked = checked_at or datetime.now(timezone.utc)
    if checked.tzinfo is None or checked.utcoffset() is None:
        raise ValueError("Verification timestamp must be timezone aware")
    checked = checked.astimezone(timezone.utc)
    expected = official_games(official, day)
    observed = slate.get("games")
    if not isinstance(observed, list):
        raise ValueError("Matchup slate missing games list")
    issues = []
    declared = slate.get("games_upcoming")
    if declared != len(observed):
        issues.append("Generated slate declared game count differs from its actual game records")
    by_id = {g["id"]: g for g in expected}
    seen = set()
    comparisons = []
    for entry in observed:
        game = (entry or {}).get("game") or {}
        gid = str(game.get("id") or "")
        problems = []
        if not gid or gid in seen:
            problems.append("missing or repeated generated game ID")
        seen.add(gid)
        match = by_id.get(gid)
        if match is None:
            problems.append("game absent from independent official date scoreboard")
        else:
            for key in ("away", "home"):
                if canonical(str(game.get(key) or "")) != match[key]:
                    problems.append(f"{key} team disagrees with official NHL scoreboard")
            try:
                if utc(game["start_utc"]) != utc(match["start_utc"]):
                    problems.append("scheduled UTC start differs from official NHL scoreboard")
            except (KeyError, TypeError, ValueError):
                problems.append("generated start timestamp missing or invalid")
            if game.get("game_state") != match["game_state"]:
                problems.append("game state differs from official NHL scoreboard")
        if problems:
            issues.append(f"{gid or 'unknown'}: {', '.join(problems)}")
        comparisons.append({"game_id": gid or None,
                            "verified": not problems, "issues": problems})
    for game in expected:
        if game["id"] not in seen:
            issues.append(f"{game['id']}: official NHL game missing from generated slate")
        if game["game_state"] not in PREGAME or utc(game["start_utc"]) <= checked:
            issues.append(f"{game['id']}: official game is no longer safely pregame")
    if not expected:
        status = "verified_empty" if not issues and not observed else "incomplete"
    else:
        status = "verified" if not issues else "incomplete"
    return {"slate_date_eastern": day, "source_url": f"{SCORE_URL}/{day}",
            "checked_at_utc": checked.isoformat(), "official_game_count": len(expected),
            "generated_game_count": len(observed), "status": status,
            "verified": status == "verified", "games": comparisons,
            "issues": issues}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slate", required=True)
    parser.add_argument("--output", default="dist/official_schedule_audit.json")
    parser.add_argument("--require-complete", action="store_true")
    args = parser.parse_args()
    slate = json.loads(Path(args.slate).read_text(encoding="utf-8"))
    day = slate["slate_date_eastern"]
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        source = json.loads(fetch(f"{SCORE_URL}/{day}").decode("utf-8"))
        result = reconcile(slate, source)
    except (ValueError, KeyError, TypeError, OSError, json.JSONDecodeError) as exc:
        result = {"slate_date_eastern": day, "source_url": f"{SCORE_URL}/{day}",
                  "status": "source_error", "verified": False,
                  "issues": [f"{type(exc).__name__}: {str(exc)[:180]}"]}
    target.write_text(json.dumps(result, indent=2, ensure_ascii=False) + "\n",
                      encoding="utf-8")
    print(json.dumps({"status": result["status"], "issues": result["issues"],
                      "output": str(target)}))
    if args.require_complete and not result["verified"]:
        raise SystemExit("Official NHL date-scoped scoreboard reconciliation incomplete")


if __name__ == "__main__":
    main()
