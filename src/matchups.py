"""Build a date-scoped NHL matchup screening feed from independently sourced games.

No betting odds, predicted hit probabilities, verified goalies or line deployments.
"""
from __future__ import annotations
import argparse
import json
from datetime import datetime, timezone, date
from pathlib import Path
from zoneinfo import ZoneInfo
from src.collect import canonical, fetch
from src.team_assets import collect as collect_team_assets

NHL_SCORE="https://api-web.nhle.com/v1/score"
EASTERN=ZoneInfo("America/Toronto")
UPCOMING={"FUT","PRE"}
METRIC_FIT={"sog2":("ca60","cf60"),"blocks2":("cf60","ca60"),
            "points1":("xga60","xgf60"),"assists1":("xga60","xgf60")}

def parse_games(payload: dict, day: str, now: datetime) -> list[dict]:
    """Only future games by both NHL status and actual scheduled UTC time."""
    if not isinstance(payload.get("games"),list):
        raise ValueError("NHL score API did not provide a games array")
    upcoming=[]
    for game in payload["games"]:
        if int(game.get("gameType",2))!=2:
            continue
        game_id=game.get("id")
        away=canonical(game.get("awayTeam",{}).get("abbrev",""))
        home=canonical(game.get("homeTeam",{}).get("abbrev",""))
        status=str(game.get("gameState","")).upper()
        start=game.get("startTimeUTC")
        if not (game_id and away and home and start):
            raise ValueError(f"NHL game missing identity, teams, or scheduled time: {game_id}")
        dt=datetime.fromisoformat(start.replace("Z","+00:00"))
        if dt.tzinfo is None:
            raise ValueError(f"Unzoned start timestamp for {game_id}")
        eastern=dt.astimezone(EASTERN)
        if eastern.date().isoformat()!=day:
            continue
        if status not in UPCOMING or dt<=now:
            continue
        venue=game.get("venue") or {}
        upcoming.append({"id":str(game_id),"away":away,"home":home,
                         "start_utc":dt.astimezone(timezone.utc).isoformat(),
                         "start_eastern":eastern.isoformat(),
                         "game_state":status,
                         "venue":venue.get("default") if isinstance(venue,dict) else None})
    return sorted(upcoming,key=lambda x:(x["start_utc"],x["id"]))

def percent_rank(value, peers: list[float]):
    """Empirical rank; reference context, not a predictive probability."""
    if not isinstance(value,(float,int)) or not peers:
        return None
    return round(100*sum(x<=value for x in peers)/len(peers),1)

def classify_for_shots(off: dict, defensive: dict, peers: dict) -> list[str]:
    """League-relative concordance of recent offensive and defensive pressure.

    Percentile ranks describe team history among 32 teams, not future win/hit odds.
    """
    if not off or not defensive:
        return []
    checks=[
       ("cf60","ca60","shot-attempt pressure"),
       ("xgf60","xga60","expected-goal pressure"),
       ("ff60","fa60","unblocked-attempt pressure"),
       ("hdf60","hda60","high-danger chance pressure"),
    ]
    signals=[]
    for offensive_col,defensive_col,label in checks:
        o=percent_rank(off.get(offensive_col),peers.get(offensive_col,[]))
        d=percent_rank(defensive.get(defensive_col),peers.get(defensive_col,[]))
        if o is not None and d is not None and o>=60 and d>=60:
            signals.append(f"{label}: attacking team at league P{o:g} in {offensive_col}, "
                           f"defending opponent at P{d:g} in {defensive_col} "
                           "(higher against means more permissive)")
    return signals

def choose_players(players: list[dict], team: str, opponent: str,
                   team_5v5: dict|None, opp_5v5: dict|None, peers: dict,
                   limit: int=14) -> list[dict]:
    records=[]
    for player in players:
        if player.get("latest_team")!=team or player.get("l10") is None:
            continue
        for market, (defensive_col, offensive_col) in METRIC_FIT.items():
            ten=player["l10"].get(market)
            five=(player.get("l5") or {}).get(market)
            if ten is None:
                continue
            rate=ten["hits"]/ten["games"]
            # An evidence-first cutoff, not a projected probability.
            if rate<.6:
                continue
            dval=(opp_5v5 or {}).get(defensive_col)
            aval=(team_5v5 or {}).get(offensive_col)
            records.append({
                "player":player["player"],"source_player_id":player["source_player_id"],
                "team":team,"opponent":opponent,"market":market,
                "l10_hits":ten["hits"],"l10_games":ten["games"],
                "l5_hits":five["hits"] if five else None,
                "l5_games":five["games"] if five else None,
                "historical_rate_l10":round(rate,3),
                "opponent_5v5_column":defensive_col,"opponent_5v5_value":dval,
                "opponent_league_percentile":percent_rank(dval,peers.get(defensive_col,[])),
                "own_team_5v5_column":offensive_col,"own_team_5v5_value":aval,
                "opportunity_notes":[
                    "History threshold: at least 6 of last 10 recorded appearances",
                    "Opponent 5v5 profile is descriptive, not a player-specific projection",
                    "Lineup, minutes, PP deployment, goalie and odds unverified"
                ]})
    # Sort by observed consistency and sample-strength; not a model edge.
    return sorted(records,key=lambda x:(-x["l10_hits"],
                 -(x["l5_hits"] if x["l5_hits"] is not None else -1),
                 x["player"],x["market"]))[:limit]

def build(snapshot: dict, payload: dict, day: str, now: datetime, team_assets: dict|None=None) -> dict:
    if snapshot.get("schema_version")!="mainer-collector-v1":
        raise ValueError("Invalid source snapshot version")
    if date.fromisoformat(snapshot["as_of"])>date.fromisoformat(day):
        raise ValueError("Snapshot claims future data relative to slate")
    teams=snapshot["teams"]
    peers={}
    for metric in {"cf60","ca60","xgf60","xga60","ff60","fa60","hdf60","hda60"}:
        peers[metric]=[t["l10"][metric] for t in teams.values()
                       if t.get("l10") is not None and isinstance(t["l10"].get(metric),(int,float))]
    out=[]
    assets=team_assets or {"teams":{},"logo_assets":{},"audit":{"form_ok":[],"form_missing":{},"logos_ok":[],"logos_missing":{}}}
    for game in parse_games(payload,day,now):
        a=teams.get(game["away"],{})
        h=teams.get(game["home"],{})
        away5=a.get("l10")
        home5=h.get("l10")
        # No false guarantees when a late-arriving date changes the source.
        freshness={}
        for code,team in ((game["away"],a),(game["home"],h)):
            last=team.get("last_date")
            age=(date.fromisoformat(day)-date.fromisoformat(last)).days if last else None
            freshness[code]={"last_game_date":last,"days_old":age,
                              "ok":age is not None and 0<=age<=7}
        data_ready=all(x["ok"] for x in freshness.values()) and away5 is not None and home5 is not None
        matchup={"game":game,
                 "data_status":"ready" if data_ready else "stale_or_incomplete",
                 "source_freshness":freshness,
                 "last10_form":{"away":assets["teams"].get(game["away"]),
                                "home":assets["teams"].get(game["home"])},
                 "team_logos":{"away":assets["logo_assets"].get(game["away"]),
                               "home":assets["logo_assets"].get(game["home"])},
                 "away_team":{"l5":a.get("l5"),"l10":away5},
                 "home_team":{"l5":h.get("l5"),"l10":home5},
                 "tactical_signals":{
                   "away_attacking_home":classify_for_shots(away5,home5,peers) if data_ready else [],
                   "home_attacking_away":classify_for_shots(home5,away5,peers) if data_ready else []},
                 "player_opportunities":{
                   game["away"]:choose_players(snapshot["players"],game["away"],game["home"],away5,home5,peers) if data_ready else [],
                   game["home"]:choose_players(snapshot["players"],game["home"],game["away"],home5,away5,peers) if data_ready else []},
                 "unverified":["confirmed starting goalies","injury report","line combinations",
                               "power-play usage","sportsbook lines/odds"]}
        out.append(matchup)
    return {"schema_version":"mainer-matchups-v1","slate_date_eastern":day,
            "generated_at_utc":now.astimezone(timezone.utc).isoformat(),
            "data_snapshot_as_of":snapshot["as_of"],
            "schedule_source":f"{NHL_SCORE}/{day}",
            "screening_definition":"at least 6/10 observed hits; not a prediction, recommendation, or bet",
            "team_asset_audit":assets["audit"],
            "games":out,"games_upcoming":len(out)}

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/latest.json")
    p.add_argument("--output",default="data/matchups.json")
    p.add_argument("--date",default=None,help="ET date YYYY-MM-DD; default current Eastern date")
    args=p.parse_args()
    now=datetime.now(timezone.utc)
    day=args.date or now.astimezone(EASTERN).date().isoformat()
    snapshot=json.loads(Path(args.input).read_text(encoding="utf-8"))
    payload=json.loads(fetch(f"{NHL_SCORE}/{day}").decode("utf-8"))
    games=parse_games(payload,day,now)
    codes=sorted({code for g in games for code in (g["away"],g["home"])})
    # Season always comes from the validated statistics, not calendar-year guessing.
    season=snapshot["season"][:4]
    assets=collect_team_assets(codes,season,day)
    print("Team form/logo asset coverage:",json.dumps(assets["audit"],separators=(",",":")))
    result=build(snapshot,payload,day,now,team_assets=assets)
    dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"date_et":day,"games_upcoming":result["games_upcoming"],
                      "with_ready_tactics":sum(g["data_status"]=="ready" for g in result["games"])}))
if __name__=="__main__":
    main()
