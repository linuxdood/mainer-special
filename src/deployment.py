"""Best-effort official NHL boxscore deployment evidence, separate from betting screens.

Scans the last ten completed TEAM games in the existing MoneyPuck window. The
historical source uses unrelated player IDs, so we only match an NHL short
boxscore name when its initial + surname is unambiguous on that team's roster.
All TOI and shifts are all-situations; no power-play allocation is inferred.
"""
from __future__ import annotations
import json
import re
import time
import unicodedata
from collections import defaultdict
from statistics import mean
from urllib.error import URLError
from src.collect import fetch, TEAMS

BOX_ROOT="https://api-web.nhle.com/v1/gamecenter"
NAMESPACES=("forwards","defense")
MAX_GAMES=115

def normalize(text: str) -> str:
    text=unicodedata.normalize("NFKD",text or "")
    text="".join(c for c in text if not unicodedata.combining(c))
    return re.sub(r"[^a-z]","",text.lower())

def abbreviated_key(name: str):
    """E.g. 'Connor McDavid' and 'C. McDavid' -> 'c:mcdavid'."""
    parts=(name or "").split()
    if len(parts)<2:
        return None
    first=normalize(parts[0])
    surname=normalize("".join(parts[1:]))
    if not first or not surname:
        return None
    return first[0]+":"+surname

def toi_minutes(value):
    if not isinstance(value,str) or not re.fullmatch(r"\d{1,2}:\d{2}",value):
        return None
    mm,ss=map(int,value.split(":"))
    if ss>=60 or mm>=60:
        return None
    return round(mm+ss/60,4)

def boxscore_team_rows(payload:dict, team:str):
    if str(payload.get("gameState","")).upper() not in ("OFF","FINAL"):
        raise ValueError("Game not final")
    sides=payload.get("playerByGameStats")
    if not isinstance(sides,dict):
        raise ValueError("Missing official playerByGameStats")
    away=payload.get("awayTeam",{})
    home=payload.get("homeTeam",{})
    selected=None
    for side,meta in (("awayTeam",away),("homeTeam",home)):
        if meta.get("abbrev")==team or (isinstance(meta.get("abbrev"),dict) and meta["abbrev"].get("default")==team):
            selected=side
            break
    if selected is None:
        raise ValueError("Requested team not identified in boxscore")
    players=sides.get(selected) or {}
    if not isinstance(players,dict):
        raise ValueError("Missing team skater rows")
    result={}
    for section in NAMESPACES:
        for row in players.get(section,[]):
            name=row.get("name",{})
            display=name.get("default","") if isinstance(name,dict) else str(name)
            key=abbreviated_key(display)
            mins=toi_minutes(row.get("toi"))
            shifts=row.get("shifts")
            if not key or mins is None or isinstance(shifts,bool) or not isinstance(shifts,int) or shifts<0:
                continue
            # Multiple skaters with the same initial/surname must not be guessed.
            if key in result:
                result[key]=None
            else:
                result[key]={"minutes":mins,"shifts":shifts,"nhl_player_id":row.get("playerId")}
    if not result:
        raise ValueError("No verified skater TOI in team boxscore")
    return result

def summarize_usage(game_records: list[dict], listed_games: list[str]):
    """Only actual appearances in the last 10 team games; do not fill absent games."""
    ordered=[x for gid in listed_games for x in game_records if x["game_id"]==gid]
    recent_ids=set(listed_games[-5:])
    earlier_ids=set(listed_games[:5])
    recent=[v for v in ordered if v["game_id"] in recent_ids]
    earlier=[v for v in ordered if v["game_id"] in earlier_ids]
    def avg(records,col):
        return round(mean(v[col] for v in records),2) if records else None
    delta=None
    if len(recent)>=3 and len(earlier)>=3:
        delta=round(avg(recent,"minutes")-avg(earlier,"minutes"),2)
    return {"source":"NHL official gamecenter boxscores",
            "scope":"all-situations time on ice, within last 10 completed team 5v5 games",
            "games_available":len(ordered),"team_games_checked":len(listed_games),
            "recent_5_team_games_appearances":len(recent),
            "prior_5_team_games_appearances":len(earlier),
            "avg_toi_min":avg(ordered,"minutes"),
            "avg_toi_last5_team_games_min":avg(recent,"minutes"),
            "avg_toi_previous5_team_games_min":avg(earlier,"minutes"),
            "toi_recent_change_min":delta,
            "avg_shifts":avg(ordered,"shifts"),
            "latest_game_id":ordered[-1]["game_id"] if ordered else None}

def gather(snapshot:dict, slate_games:list[dict], download=fetch, pause=0.25, *, max_games=MAX_GAMES):
    teams=sorted({team for g in slate_games for team in (g["away"],g["home"])})
    all_players=defaultdict(list)
    for player in snapshot.get("players",[]):
        if player["latest_team"] in teams:
            key=abbreviated_key(player["player"])
            if key:
                all_players[(player["latest_team"],key)].append(player)
    unique_names={k:v[0] for k,v in all_players.items() if len(v)==1}
    wanted={}
    for team in teams:
        source=snapshot["teams"].get(team,{})
        window=source.get("l10")
        if window is not None and len(window.get("game_ids",[]))==10:
            wanted[team]=[str(v) for v in window["game_ids"]]
    game_ids=sorted({id for ids in wanted.values() for id in ids})
    if len(game_ids)>max_games:
        raise ValueError(f"Deployment requested {len(game_ids)} boxscores; limit {max_games}")
    cache={}
    failed={}
    for index,gid in enumerate(game_ids):
        if pause and index:
            time.sleep(pause)
        try:
            cache[gid]=json.loads(download(f"{BOX_ROOT}/{gid}/boxscore").decode("utf-8"))
        except (ValueError,URLError,TimeoutError) as e:
            failed[gid]=str(e)[:160]
    records=defaultdict(list)
    for team,ids in wanted.items():
        for gid in ids:
            if gid not in cache:
                continue
            try:
                roster=boxscore_team_rows(cache[gid],team)
            except (ValueError,TypeError,KeyError) as e:
                failed[f"{team}/{gid}"]=str(e)[:120]
                continue
            for key,obs in roster.items():
                if obs is not None and (team,key) in unique_names:
                    player=unique_names[(team,key)]
                    records[(team,player["source_player_id"])].append({
                        "game_id":gid,"minutes":obs["minutes"],"shifts":obs["shifts"],"nhl_player_id":obs["nhl_player_id"]})
    output={}
    for (team,pid),rows in records.items():
        output[f"{team}:{pid}"]=summarize_usage(rows,wanted[team])
        output[f"{team}:{pid}"]["_appearances"]=rows
    return {"source":BOX_ROOT,
            "team_game_window":"latest 10 team 5v5 regular-season games",
            "player_identity":"unique initial + surname on team; no guessed IDs",
            "players":output,
            "audit":{"games_requested":len(game_ids),"games_downloaded":len(cache),
                     "boxscore_failures":failed,
                     "players_matched":len(output),
                     "ambiguous_skater_names":sum(len(v)>1 for v in all_players.values())}}
