"""Immutable pregame research evidence for future prospective analysis.

This is NOT a wager journal. It captures which research candidates, team
measurements, coaching source dates, and observed special-team units were
available when the verified daily briefing was first frozen.

Only fully verified, still-upcoming regular-season games are archived.
Never backfill yesterday from today's observations, never replace prior evidence.
"""
from __future__ import annotations

import argparse
from datetime import date, datetime, timezone
import hashlib
import json
from pathlib import Path

SCHEMA="mainer-research-evidence-v1"


def _utc(value: str) -> datetime:
    stamp=datetime.fromisoformat(value.replace("Z","+00:00"))
    if stamp.tzinfo is None or stamp.utcoffset() is None:
        raise ValueError("Timestamps must include UTC offset")
    return stamp.astimezone(timezone.utc)


def _digest(payload: dict) -> str:
    content=json.dumps(payload,sort_keys=True,separators=(",",":"),ensure_ascii=False)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


def evidence(slate: dict, readiness: dict) -> dict:
    day=slate["slate_date_eastern"]
    date.fromisoformat(day)
    if readiness.get("ready_for_auto_publish") is not True or readiness.get("issues"):
        raise ValueError("Cannot freeze evidence from unverified briefing")
    if readiness.get("slate_date_eastern")!=day:
        raise ValueError("Readiness audit doesn't match slate date")
    captured=slate["generated_at_utc"]
    captured_at=_utc(captured)
    games=[]
    for item in slate.get("games",[]):
        game=item["game"]
        if item.get("data_status")!="ready" or game.get("game_state") not in ("FUT","PRE"):
            continue
        if captured_at>=_utc(game["start_utc"]):
            continue
        # Maintain only verified descriptive material; no inferred odds.
        games.append({
            "game":game,
            "source_freshness":item.get("source_freshness"),
            "team_5v5":{"away":item.get("away_team"),"home":item.get("home_team")},
            "last10_form":item.get("last10_form"),
            "tactical_signals":item.get("tactical_signals"),
            "matchup_assessment":item.get("matchup_assessment"),
            "review_interest":item.get("review_interest"),
            "player_opportunities":item.get("player_opportunities",{}),
        })
    if not games:
        raise ValueError("No verified future pregame records eligible to freeze")
    teams={code for row in games for code in (row["game"]["away"],row["game"]["home"])}
    lineups=slate.get("lineup_profiles") or {}
    coaching=slate.get("coaching_profiles") or {}
    if lineups.get("as_of")!=day or coaching.get("as_of")!=day:
        raise ValueError("Profile dates do not match verified slate")
    body={
        "schema_version":SCHEMA,
        "slate_date_eastern":day,
        "captured_at_utc":captured,
        "data_snapshot_as_of":slate.get("data_snapshot_as_of"),
        "principle":"Immutable first verified pregame snapshot, not a probability forecast or evidence of profitability",
        "games":games,
        "coaching_profiles":{"as_of":coaching["as_of"],
                             "reviewed_on":coaching.get("reviewed_on"),
                             "teams":{k:coaching["teams"][k] for k in sorted(teams)}},
        "lineup_profiles":{"as_of":lineups["as_of"],"status":lineups.get("status"),
                           "teams":{k:lineups["teams"][k] for k in sorted(teams)}},
        "shortlist":slate.get("slate_shortlist",[]),
        "readiness_summary":{"issues":[],"teams":readiness.get("teams",{})},
    }
    return {**body,"integrity_sha256":_digest(body)}


def freeze(slate:dict,readiness:dict,folder:Path)->tuple[Path,bool]:
    day=slate["slate_date_eastern"]
    date.fromisoformat(day)
    dest=folder/f"{day}.json"
    # First successful verified pregame snapshot wins. Do not replace it with
    # newer knowledge or silently repurpose it as a retrospective forecast.
    if dest.exists():
        record=json.loads(dest.read_text(encoding="utf-8"))
        expected=record.pop("integrity_sha256",None)
        if record.get("schema_version")!=SCHEMA or expected!=_digest(record):
            raise ValueError(f"Existing research evidence was altered: {dest}")
        return dest,False
    record=evidence(slate,readiness)
    folder.mkdir(parents=True,exist_ok=True)
    with dest.open("x",encoding="utf-8") as output:
        json.dump(record,output,indent=2,ensure_ascii=False)
        output.write("\n")
    return dest,True


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--slate",required=True)
    parser.add_argument("--readiness",required=True)
    parser.add_argument("--archive-dir",default="data/research_evidence")
    args=parser.parse_args()
    slate=json.loads(Path(args.slate).read_text(encoding="utf-8"))
    readiness=json.loads(Path(args.readiness).read_text(encoding="utf-8"))
    target,created=freeze(slate,readiness,Path(args.archive_dir))
    print(json.dumps({"frozen_evidence":str(target),"created":created}))


if __name__=="__main__":
    main()
