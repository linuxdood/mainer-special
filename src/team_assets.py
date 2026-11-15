"""Official NHL completed-game L10 results and bundled official team logo artwork.

Historical form is based on team schedules, not player appearance counts.
The workflow uses cached per-run results and embeds fetched logos as data URIs for offline HTML.
"""
from __future__ import annotations

import base64
import json
from datetime import date
from urllib.error import URLError, HTTPError
from src.collect import canonical, fetch

NHL_CLUB="https://api-web.nhle.com/v1/club-schedule-season"
LOGO_ROOT="https://assets.nhle.com/logos/nhl/svg"

def parse_last_ten(payload:dict, team:str, day:str):
    games=payload.get("games")
    if not isinstance(games,list):
        raise ValueError(f"Missing NHL team schedule games for {team}")
    completed=[]
    for g in games:
        if g.get("gameType")!=2 or str(g.get("gameState","")).upper() not in ("OFF","FINAL"):
            continue
        when=g.get("gameDate")
        if not isinstance(when,str) or when>=day:
            # A slate-day game cannot enter its own pregame L10 even if already completed.
            continue
        home=canonical(g.get("homeTeam",{}).get("abbrev",""))
        away=canonical(g.get("awayTeam",{}).get("abbrev",""))
        if team not in (home,away):
            continue
        own=g["homeTeam"] if team==home else g["awayTeam"]
        opp=g["awayTeam"] if team==home else g["homeTeam"]
        a,b=own.get("score"),opp.get("score")
        if not isinstance(a,int) or not isinstance(b,int) or a==b:
            raise ValueError(f"Missing final scores for {team} {g.get('id')}")
        outcome=g.get("gameOutcome")
        period=outcome.get("lastPeriodType") if isinstance(outcome,dict) else None
        if period not in ("REG","OT","SO"):
            raise ValueError(f"Missing verified final-period type for {team} {g.get('id')}")
        label="W" if a>b else ("OTL" if period in ("OT","SO") else "L")
        completed.append({"game_id":str(g.get("id")),"date":when,
                          "opponent":canonical(opp.get("abbrev","")),
                          "result":label,"score":f"{a}-{b}","finish":period})
    completed.sort(key=lambda x:(x["date"],x["game_id"]))
    # Avoid inventing full L10 when there are fewer completed games.
    return completed[-10:] if len(completed)>=10 else None

def collect(team_codes:list[str],season:str,day:str,download=fetch):
    result={"teams":{},"logo_assets":{},"audit":{"form_ok":[],"form_missing":{},
                                                  "logos_ok":[],"logos_missing":{}}}
    for team in sorted(set(team_codes)):
        try:
            payload=json.loads(download(f"{NHL_CLUB}/{team}/{season}{int(season)+1}").decode("utf-8"))
            form=parse_last_ten(payload,team,day)
            if form is None:
                result["audit"]["form_missing"][team]="Fewer than ten completed pre-slate regular-season games"
            else:
                result["teams"][team]=form
                result["audit"]["form_ok"].append(team)
        except (ValueError,KeyError,URLError,TimeoutError) as err:
            result["audit"]["form_missing"][team]=str(err)[:180]
        try:
            artwork=download(f"{LOGO_ROOT}/{team}_dark.svg")
            if len(artwork)>180_000 or b"<svg" not in artwork[:500]:
                raise ValueError("Team artwork was not valid SVG")
            result["logo_assets"][team]="data:image/svg+xml;base64,"+base64.b64encode(artwork).decode("ascii")
            result["audit"]["logos_ok"].append(team)
        except (ValueError,URLError,TimeoutError) as err:
            result["audit"]["logos_missing"][team]=str(err)[:180]
    return result
