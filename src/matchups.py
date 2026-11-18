"""Build a date-scoped NHL matchup screening feed from independently sourced games.

No betting odds, predicted hit probabilities, verified goalies or line deployments.
"""
from __future__ import annotations
import argparse
import json
from functools import lru_cache
from datetime import datetime, timezone, date, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo
from src.collect import TEAMS, canonical, fetch
from src.team_assets import collect as collect_team_assets
from src.deployment import gather as gather_deployment
from src.situational_toi import gather_situational
from src.momentum import classify_momentum
from src.shortlist import shortlist as build_shortlist
from src.rolling_pressure import build as gather_rolling_pressure

NHL_SCORE="https://api-web.nhle.com/v1/score"
EASTERN=ZoneInfo("America/Toronto")
UPCOMING={"FUT","PRE"}
METRIC_FIT={"sog2":("ca60","cf60"),"blocks2":("cf60","ca60"),
            "points1":("xga60","xgf60"),"assists1":("xga60","xgf60")}

def parse_games(payload: dict, day: str, now: datetime, *, full_slate=False) -> list[dict]:
    """Default to pregame evidence collection; opt in to full-day research."""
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
        if not full_slate and (status not in UPCOMING or dt<=now):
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

def assess_matchup(away5: dict|None, home5: dict|None,
                   away_l5: dict|None, home_l5: dict|None,
                   away_form: list|None, home_form: list|None,
                   away: str, home: str) -> dict:
    """Descriptive, auditable comparison; NOT a prediction or estimated win probability."""
    if not away5 or not home5:
        return {"status":"insufficient_data","lean":None,"notes":[]}
    notes=[]
    # Compare direct, directionally interpretable 5v5 team metrics.
    comparable=[
        ("xg_share","expected-goal share",True,0.06),
        ("xgf60","expected goals generated per 60",True,0.50),
        ("xga60","expected goals conceded per 60",False,0.50),
    ]
    advantages={away:0,home:0}
    for key,label,higher,threshold in comparable:
        av=away5.get(key)
        hv=home5.get(key)
        if not isinstance(av,(int,float)) or not isinstance(hv,(int,float)):
            continue
        # positive means home team is better
        delta=(hv-av) if higher else (av-hv)
        if abs(delta)>=threshold:
            favored=home if delta>0 else away
            advantages[favored]+=1
            if key=="xg_share":
                notes.append(f"L10 5v5 {label}: {home} {hv*100:.1f}% vs {away} {av*100:.1f}%")
            else:
                notes.append(f"L10 5v5 {label}: {home} {hv:.2f} vs {away} {av:.2f}")
    for code, form in ((away,away_form),(home,home_form)):
        if form and len(form)==10:
            last5=form[-5:]
            wins=sum(x.get("result")=="W" for x in last5)
            losses=sum(x.get("result")=="L" for x in last5)
            otl=sum(x.get("result")=="OTL" for x in last5)
            notes.append(f"{code} recent form: {wins}-{losses}-{otl} over last 5 games")
    # Trends are context: an L5 downturn can undercut L10 superiority.
    for code, recent in ((away,away_l5),(home,home_l5)):
        if recent and isinstance(recent.get("xg_share"),(int,float)) and recent["xg_share"]<0.5:
            notes.append(f"{code} L5 5v5 xG share is below 50% ({recent['xg_share']*100:.1f}%)")
    away_score,home_score=advantages[away],advantages[home]
    if home_score>=2 and home_score>away_score:
        lean=home
    elif away_score>=2 and away_score>home_score:
        lean=away
    else:
        lean=None
    return {"status":"descriptive_only","lean":lean,"advantages":advantages,
            "notes":notes,
            "limitations":"Not a win probability, betting recommendation, or home/away-adjusted model. Goalies, injuries, lineups, and odds unverified."}

def classify_interest(assessment: dict, away_l5: dict|None, home_l5: dict|None,
                      away_form: list|None, home_form: list|None,
                      tactical: dict, away: str, home: str) -> dict:
    """Evidence alignment for review priority only; no betting probability or value claim.

    Strong alignment requires a clear L10 lean (>=2 of 3 comparisons),
    the same direction in recent L5 xG share, winner-side xG share >50%,
    and supporting L5 game results. Conflicts stay visible.
    """
    if assessment.get("status")!="descriptive_only":
        return {"level":"unavailable","label":"Data incomplete","reasons":[]}
    lean=assessment.get("lean")
    tactical_count=sum(len(v) for v in tactical.values())
    if not lean:
        if tactical_count:
            return {"level":"watch","label":"Specific pressure signal",
                    "reasons":[f"{tactical_count} offense-versus-defense pressure signal(s), but no clear overall L10 advantage"]}
        return {"level":"neutral","label":"No strong alignment","reasons":["No clear multi-metric L10 advantage"]}
    favored_is_home=lean==home
    favored_l5=home_l5 if favored_is_home else away_l5
    opposing_l5=away_l5 if favored_is_home else home_l5
    form=home_form if favored_is_home else away_form
    reasons=[]
    favored_share=(favored_l5 or {}).get("xg_share")
    opposing_share=(opposing_l5 or {}).get("xg_share")
    recent_consistent=(isinstance(favored_share,(float,int)) and
                       isinstance(opposing_share,(float,int)) and
                       favored_share>0.5 and favored_share>opposing_share)
    if not recent_consistent:
        reasons.append("Recent L5 5v5 xG share does not strongly confirm the L10 advantage")
    results_consistent=False
    if form is not None and len(form)==10:
        recent=form[-5:]
        wins=sum(g.get("result")=="W" for g in recent)
        results_consistent=wins>=3
        if not results_consistent:
            reasons.append(f"{lean} won only {wins} of its last five games")
    else:
        reasons.append("Last-five result record unavailable")
    if recent_consistent and results_consistent:
        return {"level":"strong","label":"Strong alignment",
                "reasons":[f"{lean} leads multiple L10 5v5 comparisons",
                           f"{lean} also controls more than 50% of L5 expected goals",
                           "At least three wins in the last five completed games"]}
    return {"level":"mixed","label":"Mixed evidence",
            "reasons":[f"{lean} leads multiple L10 5v5 comparisons"]+reasons}


def screen_player_evidence(ten: dict, five: dict|None, opponent_percentile: float|None,
                           own_team_percentile: float|None, market: str) -> dict:
    """Auditable sorting label, never a predicted hit probability or value assessment.

    Percentiles refer to TEAM 5v5 rates; skater histories are individual all-situations
    games. These data cannot establish TOI, shifts, lineup status or pricing edges.
    """
    ten_hits=ten["hits"]
    five_hits=five["hits"] if five else None
    notes=[f"Recorded {ten_hits}/{ten['games']} hits in L10 appearances"]
    cautions=[]
    if five_hits is not None:
        notes.append(f"Recent L5: {five_hits}/{five['games']} hits")
        if five_hits<=2:
            cautions.append("Recent L5 results do not reinforce longer-term consistency")
    else:
        cautions.append("L5 skater history unavailable")
    if opponent_percentile is not None:
        notes.append(f"Opponent defensive context: league P{opponent_percentile:g} in relevant 5v5 event rate")
        if opponent_percentile<40:
            cautions.append("Opponent's recent team rate is less permissive than most of the league")
    else:
        cautions.append("Opponent 5v5 context unavailable")
    if own_team_percentile is not None:
        notes.append(f"Own-team supporting 5v5 rate: league P{own_team_percentile:g}")
    else:
        cautions.append("Own-team supporting rate unavailable")
    # Avoid treating 5v5 team pressure as a player-level projection.
    strong_history=ten_hits>=8 and five_hits is not None and five_hits>=4
    defensive_support=opponent_percentile is not None and opponent_percentile>=60
    team_support=own_team_percentile is not None and own_team_percentile>=50
    if strong_history and defensive_support and team_support and not cautions:
        tier="aligned"
        label="History + matchup aligned"
    elif strong_history:
        tier="history"
        label="History-led"
    elif defensive_support and ten_hits>=7 and five_hits is not None and five_hits>=3:
        tier="context"
        label="Matchup-supported"
    else:
        tier="mixed"
        label="Mixed / monitor"
    if market in ("points1","assists1"):
        cautions.append("Points/assists may occur on special teams; matchup context is only 5v5")
    return {"tier":tier,"label":label,"evidence":notes,"cautions":cautions,
            "method":"Qualitative screening based on actual L10/L5 game hits plus team 5v5 league percentiles. No probability or odds calibration."}


def choose_players(players: list[dict], team: str, opponent: str,
                   team_5v5: dict|None, opp_5v5: dict|None, peers: dict,
                   limit_per_market: int=8, deployment:dict|None=None) -> list[dict]:
    """Select strongest candidate histories within each market, not just globally.

    A market-specific cap prevents points from crowding out SOG or blocks.
    """
    grouped={market:[] for market in METRIC_FIT}
    tier_rank={"aligned":0,"history":1,"context":2,"mixed":3}
    for player in players:
        if player.get("latest_team")!=team or player.get("l10") is None:
            continue
        for market,(defensive_col,offensive_col) in METRIC_FIT.items():
            ten=player["l10"].get(market)
            five=(player.get("l5") or {}).get(market)
            if ten is None or ten["games"]!=10 or ten["hits"]<6:
                continue
            if five is not None and five["games"]!=5:
                five=None
            dval=(opp_5v5 or {}).get(defensive_col)
            aval=(team_5v5 or {}).get(offensive_col)
            opp_p=percent_rank(dval,peers.get(defensive_col,[]))
            team_p=percent_rank(aval,peers.get(offensive_col,[]))
            screening=screen_player_evidence(ten,five,opp_p,team_p,market)
            usage=(deployment or {}).get(f"{team}:{player['source_player_id']}")
            momentum=classify_momentum(player,usage)
            grouped[market].append({
                "player":player["player"],"source_player_id":player["source_player_id"],
                "team":team,"opponent":opponent,"market":market,
                "l10_hits":ten["hits"],"l10_games":ten["games"],
                "l5_hits":five["hits"] if five else None,
                "l5_games":five["games"] if five else None,
                "historical_rate_l10":round(ten["hits"]/ten["games"],3),
                "opponent_5v5_column":defensive_col,"opponent_5v5_value":dval,
                "opponent_league_percentile":opp_p,
                "own_team_5v5_column":offensive_col,"own_team_5v5_value":aval,
                "own_team_league_percentile":team_p,
                "screening":screening,
                "deployment":usage,
                "opportunity_momentum":momentum,
                "opportunity_notes":[
                    "History threshold: at least 6 of last 10 recorded appearances",
                    "Opponent and own-team 5v5 rates are contextual, not player-level predictions",
                    "Lineup, minutes, PP deployment, goalie and odds unverified"
                ]})
    selected=[]
    for market,records in grouped.items():
        records.sort(key=lambda x:(tier_rank[x["screening"]["tier"]],
                                   -x["l10_hits"],
                                   -(x["l5_hits"] if x["l5_hits"] is not None else -1),
                                   x["player"],x["source_player_id"]))
        selected.extend(records[:limit_per_market])
    selected.sort(key=lambda x:(tier_rank[x["screening"]["tier"]],-x["l10_hits"],
                                 -(x["l5_hits"] if x["l5_hits"] is not None else -1),
                                 x["player"],x["market"]))
    return selected

def build(snapshot: dict, payload: dict, day: str, now: datetime, team_assets: dict|None=None,
          usage_data:dict|None=None, *, full_slate=False) -> dict:
    if snapshot.get("schema_version")!="mainer-collector-v1":
        raise ValueError("Invalid source snapshot version")
    if date.fromisoformat(snapshot["as_of"])>date.fromisoformat(day):
        raise ValueError("Snapshot claims future data relative to slate")
    if full_slate and snapshot["as_of"] != prior_day(day):
        raise ValueError("Full-slate research requires a prior-day historical cutoff")
    teams=snapshot["teams"]
    peers={}
    for metric in {"cf60","ca60","xgf60","xga60","ff60","fa60","hdf60","hda60"}:
        peers[metric]=[t["l10"][metric] for t in teams.values()
                       if t.get("l10") is not None and isinstance(t["l10"].get(metric),(int,float))]
    out=[]
    usage=(usage_data or {}).get("players",{})
    assets=team_assets or {"teams":{},"logo_assets":{},"audit":{"form_ok":[],"form_missing":{},"logos_ok":[],"logos_missing":{}}}
    for game in parse_games(payload,day,now,full_slate=full_slate):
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
        tactical={
            "away_attacking_home":classify_for_shots(away5,home5,peers) if data_ready else [],
            "home_attacking_away":classify_for_shots(home5,away5,peers) if data_ready else []}
        assessment=(assess_matchup(
            away5,home5,a.get("l5"),h.get("l5"),
            assets["teams"].get(game["away"]),assets["teams"].get(game["home"]),
            game["away"],game["home"]) if data_ready else
            {"status":"insufficient_data","lean":None,"notes":[]})
        interest=classify_interest(
            assessment,a.get("l5"),h.get("l5"),
            assets["teams"].get(game["away"]),assets["teams"].get(game["home"]),
            tactical,game["away"],game["home"])
        matchup={"game":game,
                 "data_status":"ready" if data_ready else "stale_or_incomplete",
                 "source_freshness":freshness,
                 "last10_form":{"away":assets["teams"].get(game["away"]),
                                "home":assets["teams"].get(game["home"])},
                 "team_logos":{"away":assets["logo_assets"].get(game["away"]),
                               "home":assets["logo_assets"].get(game["home"])},
                 "away_team":{"l5":a.get("l5"),"l10":away5},
                 "home_team":{"l5":h.get("l5"),"l10":home5},
                 "tactical_signals":tactical,
                 "matchup_assessment":assessment,
                 "review_interest":interest,
                 "player_opportunities":{
                   game["away"]:choose_players(snapshot["players"],game["away"],game["home"],away5,home5,peers,deployment=usage) if data_ready else [],
                   game["home"]:choose_players(snapshot["players"],game["home"],game["away"],home5,away5,peers,deployment=usage) if data_ready else []},
                 "unverified":["confirmed starting goalies","injury report","line combinations",
                               "power-play usage","sportsbook lines/odds"]}
        out.append(matchup)
    # Keep original slate indices when excluding already started research rows.
    upcoming_ids = {g["id"] for g in parse_games(payload, day, now)}
    eligible = [row if row["game"]["id"] in upcoming_ids else
                {**row, "data_status": "started"} for row in out]
    return {"schema_version":"mainer-matchups-v1","slate_date_eastern":day,
            "generated_at_utc":now.astimezone(timezone.utc).isoformat(),
            "data_snapshot_as_of":snapshot["as_of"],
            "schedule_source":f"{NHL_SCORE}/{day}",
            "screening_definition":"at least 6/10 observed hits; not a prediction, recommendation, or bet",
            "team_asset_audit":assets["audit"],
            "deployment_audit":(usage_data or {}).get("audit",{"status":"unavailable"}),
            "slate_shortlist":build_shortlist(eligible),
            "slate_shortlist_method":"Up to 8 historical player-market screens: evidence alignment, usage momentum, then observed L10/L5; maximum 2 per matchup, 3 per market, 1 per player. No odds or projected probabilities.",
            "games":out,"games_upcoming":len(out)}

def prior_day(day: str) -> str:
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",default="data/latest.json")
    p.add_argument("--output",default="data/matchups.json")
    p.add_argument("--date",default=None,help="ET date YYYY-MM-DD; default current Eastern date")
    p.add_argument("--full-slate", action="store_true")
    p.add_argument("--scoreboard", type=Path, help="Reuse an official NHL scoreboard response")
    args=p.parse_args()
    now=datetime.now(timezone.utc)
    day=args.date or now.astimezone(EASTERN).date().isoformat()
    snapshot=json.loads(Path(args.input).read_text(encoding="utf-8"))
    payload=json.loads(args.scoreboard.read_bytes() if args.scoreboard else fetch(f"{NHL_SCORE}/{day}"))
    games=parse_games(payload,day,now,full_slate=args.full_slate)
    codes=sorted({code for g in games for code in (g["away"],g["home"])})
    # Season always comes from the validated statistics, not calendar-year guessing.
    season=snapshot["season"][:4]
    # Reuse official schedules and boxscores across form, TOI, and pressure.
    download = lru_cache(maxsize=len(TEAMS) * 11)(fetch) if args.full_slate else fetch
    assets=collect_team_assets(codes,season,day,download=download)
    print("Team form/logo asset coverage:",json.dumps(assets["audit"],separators=(",",":")))
    try:
        # Each club contributes at most ten distinct prior games.
        usage = (gather_deployment(snapshot, games, download=download, max_games=len(codes) * 10)
                 if args.full_slate else gather_deployment(snapshot, games))
        print("Official player deployment coverage:",json.dumps(usage["audit"],separators=(",",":"))[:1800])
    except Exception as exc:
        # Deployment is supplemental; a source outage cannot fabricate values or
        # invalidate an otherwise verified game/team snapshot.
        usage={"players":{},"audit":{"status":"unavailable","error":str(exc)[:180]}}
        print("Official player deployment unavailable:",str(exc)[:180])
    if usage.get("players"):
        try:
            split_audit=gather_situational(snapshot,games,usage)
            usage["audit"]["situational"]=split_audit
            print("5v5/PP deployment coverage:",json.dumps(split_audit,separators=(",",":"))[:2000])
        except Exception as exc:
            usage["audit"]["situational"]={"status":"unavailable","error":str(exc)[:160]}
            for record in usage["players"].values():
                record.pop("_appearances",None)
    result=build(snapshot,payload,day,now,team_assets=assets,usage_data=usage,full_slate=args.full_slate)
    # Supplemental official all-situations totals. Fail closed if NHL boxscore
    # reconciliation cannot confirm a complete 5/10-game window.
    try:
        pressure=gather_rolling_pressure(codes,season,day, getter=lambda url: json.loads(download(url)))
        result["all_situations_pressure_audit"]=pressure["audit"]
        for entry in result["games"]:
            away=canonical(entry["game"]["away"])
            home=canonical(entry["game"]["home"])
            entry["all_situations_pressure"]={
                "away":pressure["teams"].get(away),
                "home":pressure["teams"].get(home),
                "source":pressure["source"],"as_of":pressure["as_of"]}
    except Exception as exc:
        result["all_situations_pressure_audit"]={
            "status":"unavailable","error":str(exc)[:180]}
        print("Official all-situations pressure unavailable:",str(exc)[:180])
    if args.full_slate:
        result["source_snapshot_collected_at_utc"] = snapshot["audit"]["generated_at_utc"]
    dest=Path(args.output);dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"date_et":day,"games_upcoming":result["games_upcoming"],
                      "with_ready_tactics":sum(g["data_status"]=="ready" for g in result["games"])}))
if __name__=="__main__":
    main()
