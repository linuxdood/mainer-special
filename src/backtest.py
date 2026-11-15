"""Immutable pregame shortlist archives and conservative retrospective result audit.

Archives store ONLY information visible at collection time. Historical hit rates are
NOT treated as forecasts. Never reconstruct past selections from newer data.
Settlement is conditional on finalized NHL games and exact source player IDs,
date, team and opponent in the subsequently published skater log.
"""
from __future__ import annotations
import argparse
import json
from collections import defaultdict
from datetime import date, datetime, timezone
from pathlib import Path
from src.collect import canonical, discover, fetch, read_csv_bytes

OUTCOME_FIELDS={"sog2":("Shots",2),"blocks2":("Blocked Shots",2),
                "points1":(None,1),"assists1":("Assists",1)}
FINAL_STATES={"OFF","FINAL"}
ARCHIVE_VERSION="mainer-pregame-v1"

def freeze(data:dict, archive_dir:Path)->tuple[Path|None,bool]:
    """First pregame observation for an ET date wins, regardless of later rebuilds."""
    if data.get("schema_version")!="mainer-matchups-v1":
        raise ValueError("Unknown matchup feed version")
    entries=data.get("slate_shortlist") or []
    if not entries:
        return None,False
    day=data["slate_date_eastern"]
    date.fromisoformat(day)
    generated=datetime.fromisoformat(data["generated_at_utc"].replace("Z","+00:00"))
    if generated.utcoffset() is None:
        raise ValueError("Generated timestamp must be timezone aware")
    games={g["game"]["id"]:g for g in data.get("games",[])}
    frozen=[]
    for item in entries:
        game=games.get(item["game_id"])
        if not game or game["data_status"]!="ready" or game["game"]["game_state"] not in ("FUT","PRE"):
            continue
        start=datetime.fromisoformat(game["game"]["start_utc"].replace("Z","+00:00"))
        if start.utcoffset() is None or generated>=start:
            continue
        frozen.append({
            "game_id":item["game_id"],"start_utc":game["game"]["start_utc"],
            "away":item["away"],"home":item["home"],
            "team":item["team"],"player":item["player"],
            "source_player_id":str(item.get("source_player_id") or ""),
            "market":item["market"],"l10_hits":item["l10_hits"],
            "l10_games":item["l10_games"],"l5_hits":item.get("l5_hits"),
            "l5_games":item.get("l5_games"),
            "evidence_tier":item.get("evidence_tier"),
            "momentum":item.get("momentum"),
            "opponent_percentile":item.get("opponent_percentile")})
    if not frozen:
        return None,False
    target=archive_dir/f"{day}.json"
    # Existing files are immutable. Never revise recorded candidates in-place.
    if target.exists():
        existing=json.loads(target.read_text(encoding="utf-8"))
        if existing.get("schema_version")!=ARCHIVE_VERSION:
            raise ValueError(f"Unexpected existing archive schema: {target}")
        return target,False
    archive={"schema_version":ARCHIVE_VERSION,"slate_date_eastern":day,
             "captured_at_utc":data["generated_at_utc"],
             "data_snapshot_as_of":data["data_snapshot_as_of"],
             "method":data.get("slate_shortlist_method",""),
             "rules":"First saved pregame snapshot only. Do not retroactively backfill past days.",
             "candidates":frozen}
    archive_dir.mkdir(parents=True,exist_ok=True)
    with target.open("x",encoding="utf-8") as handle:
        json.dump(archive,handle,ensure_ascii=False,indent=2)
    return target,True

def skater_index(rows:list[dict], season:str):
    """Use source's stable ID only; refuse ambiguous duplicate appearances."""
    indexed=defaultdict(list)
    for row in rows:
        if row.get("Season")!=season:
            continue
        date_string=row.get("Date","")
        if not date_string:
            continue
        key=(str(row.get("ID","")),date_string,canonical(row.get("Team","")),
             canonical(row.get("Opp","")))
        indexed[key].append(row)
    return indexed

def resolve_candidate(candidate:dict,day:str,rows:dict,final_games:set[str],today:str)->dict:
    """Conservatively settle: missing skater rows are NEVER interpreted as misses."""
    result={**candidate,"slate_date_eastern":day,"status":"pending",
            "hit":None,"actual":None,"reason":None}
    if day>=today:
        result["reason"]="Slate date is not in the past"
        return result
    if candidate["game_id"] not in final_games:
        result["reason"]="Final NHL game verification unavailable"
        return result
    team=candidate["team"]
    opp=candidate["home"] if team==candidate["away"] else candidate["away"]
    found=rows.get((str(candidate["source_player_id"]),day,canonical(team),canonical(opp)),[])
    if len(found)!=1:
        result["status"]="unverified"
        result["reason"]="No unique matching player game in the published source (DNP, lag or ambiguity)"
        return result
    row=found[0]
    try:
        if candidate["market"] not in OUTCOME_FIELDS:
            raise ValueError("Unknown player market")
        field,threshold=OUTCOME_FIELDS[candidate["market"]]
        if field is None:
            actual=int(row["Goals"])+int(row["Assists"])
        else:
            actual=int(row[field])
        if actual<0:
            raise ValueError("Negative game stat")
    except (TypeError,ValueError,KeyError) as exc:
        result["status"]="unverified"
        result["reason"]=f"Invalid game-stat source: {str(exc)[:90]}"
        return result
    result.update({"status":"hit" if actual>=threshold else "miss",
                   "hit":actual>=threshold,"actual":actual,
                   "reason":"Final NHL game verified; one player appearance matched by source ID/date/teams"})
    return result

def report(archives:list[dict],rows:list[dict],final_games:set[str],today:str)->dict:
    # Source seasons differ by league year; derive exact season from first
    # published player-game records instead of using dates to guess.
    seasons={row.get("Season") for row in rows if row.get("Season")}
    if len(seasons)==1:
        indexed=skater_index(rows,next(iter(seasons)))
    else:
        indexed=defaultdict(list)
        for season in seasons:
            part=skater_index(rows,season)
            for key,value in part.items():
                indexed[key].extend(value)
    results=[]
    for archive in sorted(archives,key=lambda x:x["slate_date_eastern"]):
        if archive.get("schema_version")!=ARCHIVE_VERSION:
            raise ValueError("Invalid frozen slate archive version")
        day=archive["slate_date_eastern"]
        for cand in archive["candidates"]:
            results.append(resolve_candidate(cand,day,indexed,final_games,today))
    def aggregate(items):
        hits=sum(x["status"]=="hit" for x in items)
        misses=sum(x["status"]=="miss" for x in items)
        resolved=hits+misses
        return {"screened":len(items),"resolved":resolved,"hits":hits,"misses":misses,
                "unverified":sum(x["status"]=="unverified" for x in items),
                "pending":sum(x["status"]=="pending" for x in items),
                "observed_hit_rate":round(hits/resolved,3) if resolved else None}
    return {"schema_version":"mainer-backtest-v1",
            "through_date":today,
            "evaluation":"Prospective frozen pregame shortlist only. Observed hit frequency, not model accuracy, implied probability, or profitability.",
            "archive_days":len(archives),
            "summary":aggregate(results),
            "by_market":{market:aggregate([x for x in results if x["market"]==market])
                         for market in OUTCOME_FIELDS},
            "by_evidence_tier":{tier:aggregate([x for x in results if x["evidence_tier"]==tier])
                                for tier in sorted({x["evidence_tier"] for x in results if x["evidence_tier"]})},
            "entries":results[-150:]}

def read_archives(folder:Path):
    archives=[]
    for file in sorted(folder.glob("????-??-??.json")) if folder.exists() else []:
        archives.append(json.loads(file.read_text(encoding="utf-8")))
    return archives

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--matchups",default="data/matchups.json")
    parser.add_argument("--snapshot",default="data/latest.json")
    parser.add_argument("--archive-dir",default="data/pregame_archive")
    parser.add_argument("--output",default="data/backtest_results.json")
    args=parser.parse_args()
    feed=json.loads(Path(args.matchups).read_text(encoding="utf-8"))
    snapshot=json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    folder=Path(args.archive_dir)
    path,created=freeze(feed,folder)
    archives=read_archives(folder)
    today=feed["slate_date_eastern"]
    past_ids={str(x["game_id"]) for a in archives if a["slate_date_eastern"]<today
              for x in a["candidates"]}
    prior_path=Path(args.output)
    prior={}
    if prior_path.exists():
        try:
            prior=json.loads(prior_path.read_text(encoding="utf-8"))
        except (ValueError,OSError):
            prior={}
    # A game already verified as final can be safely reused forever.
    final_games=set(prior.get("verified_final_game_ids",[])) & past_ids if prior.get("schema_version")=="mainer-backtest-v1" else set()
    for gid in sorted(past_ids-final_games):
        try:
            game=json.loads(fetch(f"https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore").decode("utf-8"))
            if game.get("gameState") in FINAL_STATES and str(game.get("id"))==gid:
                final_games.add(gid)
        except (ValueError,TimeoutError,OSError):
            continue
    rows=[]
    if past_ids:
        try:
            # Prefer current verified source location. Never read only the L10
            # snapshot, because past outcomes would eventually fall out of it.
            info=snapshot["audit"]["skater_source"]
            rows=read_csv_bytes(fetch(info["url"]))
        except (KeyError,ValueError,TimeoutError,OSError) as exc:
            print("Historical skater source unavailable:",str(exc)[:130])
    result=report(archives,rows,final_games,today)
    result["source_as_of"]=snapshot.get("as_of")
    result["final_games_verified"]=len(final_games)
    result["verified_final_game_ids"]=sorted(final_games)
    output=Path(args.output)
    output.parent.mkdir(parents=True,exist_ok=True)
    output.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"new_archive":str(path) if created else None,
                      "archive_days":len(archives),
                      "resolved":result["summary"]["resolved"],
                      "pending":result["summary"]["pending"],
                      "unverified":result["summary"]["unverified"]}))

if __name__=="__main__":
    main()
