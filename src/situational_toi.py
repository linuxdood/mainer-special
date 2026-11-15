"""NHL per-skater 5v5 / power-play TOI from published MoneyPuck team skater CSV.

Use exact official NHL player ID from verified boxscores, plus game ID and team.
Do not infer PP participation from points, shifts or all-situations TOI.
Unavailable or stale team CSV => unavailable split, not zero PP minutes.
"""
from __future__ import annotations
from collections import defaultdict
from datetime import date
from urllib.error import URLError
from src.collect import read_csv_bytes, fetch

SKATER_ROOT="https://moneypuck.com/moneypuck/playerData/teamPlayerGameByGame"
SITUATIONS={"5on5":"even_strength_5v5","5on4":"power_play_5v4"}

def parse_team_skater_toi(rows:list[dict],team:str,allowed_games:set[str]):
    if not rows:
        raise ValueError("Empty skater game table")
    sample=rows[0]
    required={"playerId","gameId","situation","icetime"}
    if not required.issubset(sample):
        raise ValueError("Missing required player ID/game/situation/icetime columns")
    records=defaultdict(dict)
    for row in rows:
        gid=str(row.get("gameId",""))
        if gid not in allowed_games or row.get("situation") not in SITUATIONS:
            continue
        team_value=row.get("playerTeam")
        if team_value is not None and team_value!=team:
            continue
        pid=str(row.get("playerId",""))
        if not pid.isdigit():
            continue
        raw=row.get("icetime")
        try:
            seconds=float(raw)
        except (TypeError,ValueError):
            continue
        if not (0<=seconds<=4000):
            continue
        key=(gid,pid)
        kind=SITUATIONS[row["situation"]]
        if kind in records[key]:
            # Never allow duplicate rows to inflate measured minutes.
            raise ValueError(f"Duplicate {kind} for team {team} game {gid} player {pid}")
        records[key][kind]=seconds
    if not records:
        raise ValueError("No eligible player situation rows")
    return dict(records)

def attach_split(usage:dict, team:str, parsed:dict, recent_ids:list[str], team_updated_date:str|None=None):
    """Update existing official-TOI structure using NHL IDs retained per appearance.

    Only match official boxscore player ID, game ID, and same team's CSV.
    Missing 5on4 row is unknown rather than zero: provider row omissions vary.
    """
    observations=usage.get("_appearances",[])
    matched=[]
    for entry in observations:
        key=(str(entry["game_id"]),str(entry.get("nhl_player_id","")))
        result=parsed.get(key)
        if result and "even_strength_5v5" in result and "power_play_5v4" in result:
            matched.append((str(entry["game_id"]),result))
    recent=set(recent_ids[-5:])
    earlier=set(recent_ids[:-5])
    recent_matched=[r for gid,r in matched if gid in recent]
    earlier_matched=[r for gid,r in matched if gid in earlier]
    from statistics import mean
    usage["situational_source"]="MoneyPuck published team skater game-by-game; ice time in seconds"
    usage["situational_games_verified"]=len(matched)
    usage["situational_recent_appearances"]=len(recent_matched)
    usage["situational_prior_appearances"]=len(earlier_matched)
    if len(recent_matched)>=3:
        usage["avg_5v5_toi_last5_min"]=round(mean(r["even_strength_5v5"] for r in recent_matched)/60,2)
        usage["avg_pp_5v4_toi_last5_min"]=round(mean(r["power_play_5v4"] for r in recent_matched)/60,2)
    else:
        usage["avg_5v5_toi_last5_min"]=None
        usage["avg_pp_5v4_toi_last5_min"]=None
    if len(recent_matched)>=3 and len(earlier_matched)>=3:
        usage["pp_5v4_recent_change_min"]=round(
            (mean(r["power_play_5v4"] for r in recent_matched)-
             mean(r["power_play_5v4"] for r in earlier_matched))/60,2)
        usage["toi_5v5_recent_change_min"]=round(
            (mean(r["even_strength_5v5"] for r in recent_matched)-
             mean(r["even_strength_5v5"] for r in earlier_matched))/60,2)
    else:
        usage["pp_5v4_recent_change_min"]=None
        usage["toi_5v5_recent_change_min"]=None
    # Never report 'all other time' as necessarily PK: 4v4, 3v3, etc exist.
    return usage

def gather_situational(snapshot:dict, slate_games:list[dict], deployment:dict,download=fetch):
    season=snapshot["season"][:4]
    codes=sorted({c for g in slate_games for c in (g["away"],g["home"])})
    audit={"teams_ok":[],"teams_missing":{},"players_with_split":0}
    mapping=deployment.get("players",{})
    for team in codes:
        window=(snapshot.get("teams",{}).get(team,{}) or {}).get("l10")
        if not window or len(window.get("game_ids",[]))!=10:
            audit["teams_missing"][team]="Insufficient team-game window"
            continue
        ids=[str(x) for x in window["game_ids"]]
        try:
            blob=download(f"{SKATER_ROOT}/{season}/regular/skaters/{team}.csv")
            table=parse_team_skater_toi(read_csv_bytes(blob),team,set(ids))
            audit["teams_ok"].append(team)
        except (ValueError,KeyError,URLError,TimeoutError,UnicodeDecodeError) as exc:
            audit["teams_missing"][team]=str(exc)[:170]
            continue
        for key,usage in mapping.items():
            if key.startswith(team+":"):
                attach_split(usage,team,table,ids)
                if usage["avg_5v5_toi_last5_min"] is not None:
                    audit["players_with_split"]+=1
    for usage in mapping.values():
        usage.pop("_appearances",None)
    return audit
