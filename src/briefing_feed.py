"""Build a dated, validation-gated, read-only briefing payload for static hosting.

The publisher of this JSON is deliberately separate from collection and Sites.
This command NEVER deploys or marks a public page refreshed.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path

SCHEMA = "mainer-verified-briefing-v1"


def _utc(value: str) -> datetime:
    time = datetime.fromisoformat(value.replace("Z", "+00:00"))
    if time.tzinfo is None or time.utcoffset() is None:
        raise ValueError("Timestamp must be timezone aware")
    return time.astimezone(timezone.utc)


def build_payload(slate: dict, readiness: dict, backtest: dict | None = None) -> dict:
    if slate.get("schema_version") != "mainer-matchups-v1":
        raise ValueError("Unsupported matchup schema")
    day = slate.get("slate_date_eastern")
    if not isinstance(day, str):
        raise ValueError("Missing slate day")
    from datetime import date
    date.fromisoformat(day)
    if (readiness.get("ready_for_auto_publish") is not True
            or readiness.get("issues")
            or readiness.get("slate_date_eastern") != day
            or readiness.get("snapshot_as_of") != day):
        raise ValueError("Independent daily readiness is incomplete or date-mismatched")
    if slate.get("data_snapshot_as_of") != day:
        raise ValueError("Matchup source snapshot is not from slate day")
    generated = _utc(slate["generated_at_utc"])
    if generated > datetime.now(timezone.utc):
        raise ValueError("Briefing generated timestamp is in the future")
    games = slate.get("games")
    if not isinstance(games, list) or not games:
        raise ValueError("Expected a nonempty verified upcoming NHL slate")
    if slate.get("games_upcoming") != len(games):
        raise ValueError("Game count does not match available slate games")
    seen = set()
    for entry in games:
        game = entry.get("game") or {}
        game_id = str(game.get("id") or "")
        away, home = game.get("away"), game.get("home")
        if (not game_id or game_id in seen or not away or not home or away == home
                or entry.get("data_status") != "ready"
                or game.get("game_state") not in ("FUT", "PRE")
                or _utc(game["start_utc"]) <= generated):
            raise ValueError(f"Inconsistent or already-started game in verified slate: {game_id}")
        seen.add(game_id)
        for team in (away, home):
            if team not in (entry.get("player_opportunities") or {}):
                raise ValueError(f"Missing player screening for {team}")
            if team not in (readiness.get("teams") or {}):
                raise ValueError(f"Missing readiness audit for {team}")
    copy = json.loads(json.dumps(slate))
    if backtest is not None:
        if backtest.get("schema_version") != "mainer-backtest-v1":
            raise ValueError("Invalid historical evaluation schema")
        copy["backtest_results"] = backtest
    return {
        "schema_version": SCHEMA,
        "slate_date_eastern": day,
        "generated_at_utc": slate["generated_at_utc"],
        "readiness": {
            "ready_for_auto_publish": True,
            "slate_date_eastern": day,
            "issues": [],
            "teams": readiness["teams"],
        },
        "briefing": copy,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slate", required=True)
    parser.add_argument("--readiness", required=True)
    parser.add_argument("--backtest")
    parser.add_argument("--output", required=True)
    args = parser.parse_args()
    slate = json.loads(Path(args.slate).read_text(encoding="utf-8"))
    readiness = json.loads(Path(args.readiness).read_text(encoding="utf-8"))
    backtest = json.loads(Path(args.backtest).read_text(encoding="utf-8")) if args.backtest else None
    payload = build_payload(slate, readiness, backtest)
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"Verified data delivery package: {target} ({target.stat().st_size:,} bytes); "
          f"date {payload['slate_date_eastern']}; no deployment performed")


if __name__ == "__main__":
    main()
