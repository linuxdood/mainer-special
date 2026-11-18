"""Collect independent NHL current rosters for daily lineup/player integrity QA.

Current roster membership corroborates team assignment; it does not prove a
player will dress, play on a specific line, or remain on PP/PK units.
"""
import argparse
import json
import urllib.request
from pathlib import Path

from src.rolling_pressure import ROOT, schedule_last10, verified_game_boxscore


def fetch_team(team: str) -> dict:
    url = f"https://api-web.nhle.com/v1/roster/{team}/current"
    req = urllib.request.Request(url, headers={
        "User-Agent": "MainerSpecial/1.0 personal research",
        "Accept": "application/json",
    })
    with urllib.request.urlopen(req, timeout=25) as resp:
        data = json.load(resp)
    if not isinstance(data, dict) or not data.get("forwards") or not data.get("defensemen"):
        raise ValueError(f"{team}: unexpected NHL roster shape")
    return data


def last_completed_game_skaters(team: str, cutoff: str) -> dict:
    """Use a reconciled official previous game, not a current-roster guess."""
    year = int(cutoff[:4]) - (int(cutoff[5:7]) < 8)
    season=f"{year}{year+1}"
    from src.collect import fetch
    schedule=json.loads(fetch(f"{ROOT}/club-schedule-season/{team}/{season}").decode("utf-8"))
    last=schedule_last10(schedule,team,cutoff)
    if not last:
        raise ValueError(f"{team}: no completed official game before {cutoff}")
    selected=last[-1]
    game=json.loads(fetch(f"{ROOT}/gamecenter/{selected['id']}/boxscore").decode("utf-8"))
    if not verified_game_boxscore(game,selected["id"]) or game.get("gameDate")!=selected["date"]:
        raise ValueError(f"{team}: last completed boxscore not reconciled")
    side=next((side for side in ("away","home")
               if (game.get(side+"Team") or {}).get("abbrev")==team),None)
    if not side:
        raise ValueError(f"{team}: team not in last game")
    players=game["playerByGameStats"][side+"Team"]
    skaters=[]
    for position,category in (("F","forwards"),("D","defense")):
        for p in players.get(category,[]):
            name=p.get("name",{})
            name=name.get("default","") if isinstance(name,dict) else str(name)
            sweater=p.get("sweaterNumber")
            if not name or sweater is None:
                raise ValueError(f"{team}: incomplete official last-game player identity")
            skaters.append({"name":name,"sweaterNumber":sweater,"position":position,
                            "playerId": p.get("playerId")})
    return {
        "last_game_date":selected["date"],"last_game_id":selected["id"],
        "last_game_roster_source":f"{ROOT}/gamecenter/{selected['id']}/boxscore",
        "last_game_skaters":skaters,
    }


def collect(slate: dict) -> dict:
    team_codes = sorted({
        game["game"][side]
        for game in slate.get("games", [])
        for side in ("away", "home")
    })
    result = {}
    for code in team_codes:
        # A source failure must not be confused with confirmed absence.
        try:
            current=fetch_team(code)
            try:
                current.update(last_completed_game_skaters(code,slate["slate_date_eastern"]))
            except Exception as exc:
                current["last_game_fetch_error"]=f"{type(exc).__name__}: {exc}"[:280]
            result[code] = current
        except Exception as exc:
            result[code] = {"fetch_error": f"{type(exc).__name__}: {exc}"[:300]}
    return result


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--slate", required=True)
    parser.add_argument("--output", default="dist/official_rosters.json")
    args = parser.parse_args()
    slate = json.loads(Path(args.slate).read_text(encoding="utf-8"))
    result = collect(slate)
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({
        "teams": len(result),
        "verified": sum(bool(x.get("forwards")) and bool(x.get("defensemen")) for x in result.values()),
        "errors": {team: x.get("fetch_error") for team, x in result.items() if x.get("fetch_error")},
    }))


if __name__ == "__main__":
    main()
