"""Re-screen the frozen historical slate without accidentally switching to today's games.

Only intended for PR visual QA. Build the original game pairings against
independently verified official player history and copy the candidate fields.
Do not rewrite archived matchups or use postgame stats.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
from src.matchups import build


def rescreen(frozen: dict, snapshot: dict) -> dict:
    if frozen.get("slate_date_eastern") != snapshot.get("as_of"):
        raise ValueError("Frozen slate/source date mismatch")
    generated = datetime.fromisoformat(frozen["generated_at_utc"].replace("Z", "+00:00"))
    if generated.tzinfo is None:
        raise ValueError("Frozen source timestamp must be timezone aware")
    games = frozen.get("games") or []
    if not games:
        raise ValueError("Historical fixture has no games")
    scheduled = []
    for row in games:
        game = row["game"]
        when = datetime.fromisoformat(game["start_utc"].replace("Z", "+00:00"))
        if generated >= when:
            raise ValueError("Frozen matchup is not a genuinely pregame record")
        scheduled.append({
            "id": int(game["id"]), "gameType": 2, "gameState": "FUT",
            "startTimeUTC": game["start_utc"],
            "awayTeam": {"abbrev": game["away"]},
            "homeTeam": {"abbrev": game["home"]},
        })
    rebuilt = build(snapshot, {"games": scheduled}, frozen["slate_date_eastern"], generated)
    if {r["game"]["id"] for r in rebuilt["games"]} != {r["game"]["id"] for r in games}:
        raise ValueError("Regenerated slate did not match frozen source game IDs")
    result = json.loads(json.dumps(frozen))
    by_id = {r["game"]["id"]: r for r in rebuilt["games"]}
    for row in result["games"]:
        candidate = by_id[row["game"]["id"]]
        if candidate["data_status"] != "ready":
            raise ValueError("Original game did not pass fresh team-data quality requirements")
        row["player_opportunities"] = candidate["player_opportunities"]
    result["slate_shortlist"] = rebuilt["slate_shortlist"]
    result["slate_shortlist_method"] = rebuilt["slate_shortlist_method"]
    return result


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--snapshot",required=True)
    p.add_argument("--output",required=True)
    args=p.parse_args()
    frozen=json.loads(Path(args.input).read_text(encoding="utf-8"))
    source=json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    output=rescreen(frozen,source)
    dest=Path(args.output)
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(output,ensure_ascii=False,separators=(",",":")),encoding="utf-8")
    print("Frozen historical pregame game IDs re-screened:",[x["game"]["id"] for x in output["games"]])


if __name__=="__main__":
    main()
