"""Auditable, diversified research shortlist; never betting recommendations.

Selection order is lexicographic (not a calibrated score):
1. evidence alignment tier, 2. rising/mixed/stable/declining usage,
3. observed L10 hits, 4. L5 hits.
Use no more than two player-markets per matchup, three per market, or one
per player. Seed one entry per eligible matchup before filling remaining slots.
"""
from __future__ import annotations
from collections import defaultdict

TIER_PRIORITY={"aligned":0,"history":1,"context":2,"mixed":3}
MOMENTUM_PRIORITY={"rising":0,"stable":1,"mixed":2,"declining":3,"unavailable":4}
MAX_SHORTLIST=8
MAX_PER_GAME=2
MAX_PER_MARKET=3

def candidate_order(row:dict):
    p=row["player"]
    return (TIER_PRIORITY.get(p.get("screening",{}).get("tier"),4),
            MOMENTUM_PRIORITY.get(p.get("opportunity_momentum",{}).get("level"),5),
            -p.get("l10_hits",0),
            -(p.get("l5_hits") if isinstance(p.get("l5_hits"),int) else -1),
            p.get("player",""),
            p.get("market",""),
            row["game_index"])

def shortlist(games:list[dict],limit:int=MAX_SHORTLIST)->list[dict]:
    if limit<=0:
        return []
    candidates=[]
    for index,game in enumerate(games):
        if game.get("data_status")!="ready":
            continue
        game_info=game["game"]
        for team in (game_info["away"],game_info["home"]):
            for player in game.get("player_opportunities",{}).get(team,[]):
                if player.get("l10_games")!=10 or player.get("l10_hits",0)<6:
                    continue
                candidates.append({"game_index":index,"game_id":game_info["id"],
                                   "away":game_info["away"],"home":game_info["home"],
                                   "team":team,"player":player})
    candidates.sort(key=candidate_order)
    result=[]
    game_counts=defaultdict(int)
    market_counts=defaultdict(int)
    player_keys=set()
    selected=set()
    def try_add(item):
        p=item["player"]
        key=(item["team"],p.get("source_player_id") or p["player"])
        if (game_counts[item["game_index"]]>=MAX_PER_GAME or
            market_counts[p["market"]]>=MAX_PER_MARKET or
            key in player_keys):
            return False
        copied={
            "game_index":item["game_index"],"game_id":item["game_id"],
            "away":item["away"],"home":item["home"],
            "team":item["team"],"player":p["player"],
            "source_player_id":p.get("source_player_id"),
            "market":p["market"],"l10_hits":p["l10_hits"],
            "l10_games":p["l10_games"],"l5_hits":p.get("l5_hits"),
            "l5_games":p.get("l5_games"),
            "evidence_tier":p.get("screening",{}).get("tier","mixed"),
            "momentum":p.get("opportunity_momentum",{}).get("level","unavailable"),
            "opponent_percentile":p.get("opponent_league_percentile"),
            "opponent_metric":p.get("opponent_5v5_column"),
        }
        result.append(copied)
        game_counts[item["game_index"]]+=1
        market_counts[p["market"]]+=1
        player_keys.add(key)
        selected.add((item["game_index"],p["market"],key))
        return True
    # One representative per game, when possible; never fabricate a candidate.
    for game_idx in range(len(games)):
        if len(result)>=limit:
            break
        for item in candidates:
            if item["game_index"]==game_idx and try_add(item):
                break
    # Fill remaining slots by deterministic evidence order with diversity gates.
    for item in candidates:
        if len(result)>=limit:
            break
        if (item["game_index"],item["player"]["market"],
            (item["team"],item["player"].get("source_player_id") or item["player"]["player"])) in selected:
            continue
        try_add(item)
    return result
