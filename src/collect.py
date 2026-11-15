"""Mainer Special: conservative public-data collection and L5/L10 summaries.

Python 3.11+ standard library; no keys required.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import math
import os
import re
import sys
import time
import urllib.error
import urllib.request
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

REPO = "xtheredshirtx/fanduel-player-data"
CSV_LIST = f"https://api.github.com/repos/{REPO}/contents/NHL/csv"
MONEY_ROOT = "https://moneypuck.com/moneypuck/playerData/teamGameByGame"
TEAMS = ("ANA","BOS","BUF","CAR","CBJ","CGY","CHI","COL","DAL","DET",
         "EDM","FLA","LAK","MIN","MTL","NJD","NSH","NYI","NYR","OTT",
         "PHI","PIT","SEA","SJS","STL","TBL","TOR","UTA","VAN","VGK","WPG","WSH")
# MoneyPuck uses standard NHL abbreviations, while some source datasets use TB/SJ/LA.
ALIASES = {"TB":"TBL","SJ":"SJS","LA":"LAK","ANH":"ANA","UTAH":"UTA"}
METRICS = {
    "xgf60": ("xGoalsFor", True),
    "xga60": ("xGoalsAgainst", True),
    "cf60": ("shotAttemptsFor", True),
    "ca60": ("shotAttemptsAgainst", True),
    "ff60": ("unblockedShotAttemptsFor", True),
    "fa60": ("unblockedShotAttemptsAgainst", True),
    "hdf60": ("highDangerShotsFor", True),
    "hda60": ("highDangerShotsAgainst", True),
    "xg_share": ("xGoalsPercentage", False),
    "corsi_share": ("corsiPercentage", False),
    "fenwick_share": ("fenwickPercentage", False),
}
HEADERS = {"User-Agent":"MainerSpecial/1.0 (personal NHL research)", "Accept":"application/json,text/csv,*/*"}

def fetch(url: str, timeout: int = 35) -> bytes:
    request = urllib.request.Request(url, headers=HEADERS)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = response.read(14_000_000)
                if len(data) >= 14_000_000:
                    raise ValueError("Source exceeds 14 MB safety limit")
                return data
        except urllib.error.HTTPError as exc:
            if exc.code != 429 or attempt == 3:
                raise
            retry_header = exc.headers.get("Retry-After")
            try:
                delay = min(60, max(1, float(retry_header))) if retry_header else (5, 15, 35)[attempt]
            except (ValueError, TypeError):
                delay = (5, 15, 35)[attempt]
            print(f"Rate-limited by source: retrying after {delay:g}s ({attempt+1}/3)", file=sys.stderr, flush=True)
            time.sleep(delay)
    raise RuntimeError("Unexpected download retry exhaustion")

def canonical(name: str) -> str:
    return ALIASES.get(name.strip().upper(), name.strip().upper())

def integer(value, field: str) -> int:
    x = float(value)
    if not math.isfinite(x) or x < 0 or not x.is_integer():
        raise ValueError(f"Invalid {field}: {value!r}")
    return int(x)

def number(value):
    if value is None or value == "":
        return None
    v = float(value)
    return v if math.isfinite(v) else None

def discover(directory: list, prefix: str, season: str):
    pattern = re.compile(rf"^{re.escape(prefix)}_game_log_{re.escape(season)}_as_of_(\d{{4}}-\d{{2}}-\d{{2}})\.csv$")
    matches = [(m.group(1), entry) for entry in directory
               if (m := pattern.match(entry.get("name", ""))) and entry.get("download_url")]
    if not matches:
        raise RuntimeError(f"No current {season} {prefix} game-log CSV in repository")
    release_date, entry = max(matches, key=lambda t:t[0])
    return {"release_date":release_date, "url":entry["download_url"],
            "sha":entry["sha"], "name":entry["name"]}

def read_csv_bytes(data: bytes) -> list[dict]:
    content = data.decode("utf-8-sig")
    reader = csv.DictReader(io.StringIO(content))
    if not reader.fieldnames:
        raise ValueError("CSV missing headers")
    rows = list(reader)
    if not rows:
        raise ValueError("CSV empty")
    return rows

def parse_skaters(rows: list[dict], season: str, asof: str) -> list[dict]:
    required = {"Date","Player","ID","Team","Opp","Season","Assists","Blocked Shots","Goals","Shots"}
    if not required.issubset(rows[0]):
        raise ValueError(f"Missing skater columns: {sorted(required - set(rows[0]))}")
    records, seen = [], set()
    for r in rows:
        if r["Season"] != season or r["Date"] > asof:
            continue
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", r["Date"]):
            raise ValueError("Bad game date")
        key = (r["ID"],r["Date"], canonical(r["Team"]))
        if key in seen:
            raise ValueError(f"Duplicate skater game: {key}")
        seen.add(key)
        goals = integer(r["Goals"], "goals")
        assists = integer(r["Assists"], "assists")
        records.append({
            "date":r["Date"],"player":r["Player"],"source_player_id":r["ID"],
            "team":canonical(r["Team"]),"opponent":canonical(r["Opp"]),
            "position":r.get("Pos",""),"goals":goals,"assists":assists,
            "points":goals+assists,"shots":integer(r["Shots"],"shots"),
            "blocks":integer(r["Blocked Shots"],"blocks")
        })
    if not records:
        raise ValueError("No eligible skater rows")
    return records

def player_windows(records: list[dict], minimum: int = 10):
    by_player=defaultdict(list)
    for r in records:
        # Source ID is stable within this provider, NOT the official NHL player ID.
        by_player[r["source_player_id"]].append(r)
    result=[]
    for pid, items in by_player.items():
        items.sort(key=lambda x:(x["date"], x["team"]))
        last=items[-1]
        def window(n):
            if len(items)<n:
                return None
            subset=items[-n:]
            return {metric:{
                "hits":sum(r[field]>=threshold for r in subset),
                "games":n, "rate":round(sum(r[field]>=threshold for r in subset)/n,3),
                "mean":round(sum(r[field] for r in subset)/n,3)}
                for metric,field,threshold in (
                    ("sog2","shots",2),("blocks2","blocks",2),
                    ("points1","points",1),("assists1","assists",1))}
        result.append({"player":last["player"],"source_player_id":pid,
                       "latest_team":last["team"],"position":last["position"],
                       "last_date":last["date"],"games_in_source":len(items),
                       "l5":window(5),"l10":window(10),
                       "recent_games":items[-10:]})
    return sorted(result, key=lambda x:(x["latest_team"],x["player"]))

def parse_team_games(rows: list[dict], team: str, season: str, asof: str):
    if not rows:
        raise ValueError("Empty MoneyPuck CSV")
    required={"gameId","gameDate"}
    if not required.issubset(rows[0]):
        raise ValueError(f"Missing MoneyPuck columns: {sorted(required-set(rows[0]))}; available={list(rows[0])[:55]}")
    # MoneyPuck team-by-game uses iceTime (camelCase); player-by-game uses icetime.
    time_column=next((column for column in ("iceTime","icetime","timeOnIce","time_on_ice")
                      if column in rows[0]), None)
    if time_column is None:
        raise ValueError(f"No recognized 5v5 time column; available={list(rows[0])[:75]}")
    selected={}
    for r in rows:
        if r.get("situation") != "5on5":
            continue
        if r.get("season") and str(r["season"]) != season.replace("-",""):
            # MoneyPuck may encode season as starting year, not 202627.
            if str(r["season"]) != season[:4]:
                continue
        date=str(r["gameDate"]).replace("-","")[:8]
        if not re.fullmatch(r"\d{8}",date):
            continue
        parsed=f"{date[:4]}-{date[4:6]}-{date[6:8]}"
        if parsed>asof:
            continue
        if r.get("position") not in ("Team Level", "Team", "", None):
            # MoneyPuck team files often have position='Team Level'.
            continue
        gameid=r["gameId"]
        if gameid in selected:
            raise ValueError(f"Duplicate 5v5 row for {team} game {gameid}")
        seconds=number(r[time_column])
        if not seconds or seconds <= 0:
            raise ValueError(f"Missing 5v5 TOI for {team} {gameid}")
        selected[gameid]={"date":parsed,"game_id":gameid,"seconds":seconds,"raw":r}
    if not selected:
        situations = sorted({str(r.get("situation")) for r in rows[:200]})
        positions = sorted({str(r.get("position")) for r in rows[:200]})
        raise ValueError(
            f"No eligible 5v5 rows for {team}; rows={len(rows)}, "
            f"situations={situations[:12]}, positions={positions[:12]}, "
            f"columns={list(rows[0])[:35]}"
        )
    sample=next(iter(selected.values()))["raw"]
    needed=("xGoalsFor","xGoalsAgainst","shotAttemptsFor","shotAttemptsAgainst",
            "unblockedShotAttemptsFor","unblockedShotAttemptsAgainst",
            "highDangerShotsFor","highDangerShotsAgainst")
    absent=[column for column in needed if column not in sample]
    if absent:
        raise ValueError(f"Missing mandatory MoneyPuck tactical metrics {absent}; available={list(sample)[:75]}")
    return sorted(selected.values(), key=lambda r:(r["date"],r["game_id"]))

def team_window(games: list[dict], n: int):
    if len(games)<n:
        return None
    chosen=games[-n:]
    seconds=sum(g["seconds"] for g in chosen)
    if seconds<=0:
        return None
    out={"games":n,"first_date":chosen[0]["date"],"last_date":chosen[-1]["date"],
         "game_ids":[g["game_id"] for g in chosen]}
    for label,(column,per60) in METRICS.items():
        vals=[number(g["raw"].get(column)) for g in chosen]
        if any(v is None for v in vals):
            out[label]=None
        elif per60:
            out[label]=round(sum(vals)*3600/seconds,3)
        else:
            # IMPORTANT: Shares are calculated from event totals when available.
            pair={"xg_share":("xGoalsFor","xGoalsAgainst"),
                  "corsi_share":("shotAttemptsFor","shotAttemptsAgainst"),
                  "fenwick_share":("unblockedShotAttemptsFor","unblockedShotAttemptsAgainst")}[label]
            a=[number(g["raw"].get(pair[0])) for g in chosen]
            b=[number(g["raw"].get(pair[1])) for g in chosen]
            denominator=sum(a)+sum(b) if all(v is not None for v in a+b) else 0
            out[label]=round(sum(a)/denominator,4) if denominator else None
    return out

def build(season: str, asof: str | None=None, money_root: str=MONEY_ROOT,
          download=fetch) -> dict:
    asof=asof or datetime.now(timezone.utc).date().isoformat()
    now=datetime.now(timezone.utc).isoformat()
    listing=json.loads(download(CSV_LIST).decode("utf-8"))
    sk_info=discover(listing,"NHL_skaters",f"{season}-{int(season[-2:])+1:02d}")
    # Example: 2026 -> 2026-27
    goal_info=discover(listing,"NHL_goalies",f"{season}-{int(season[-2:])+1:02d}")
    skaters=parse_skaters(read_csv_bytes(download(sk_info["url"])),
                         f"{season}-{int(season[-2:])+1:02d}",asof)
    goalie_rows=read_csv_bytes(download(goal_info["url"]))
    goalie_rows=[r for r in goalie_rows if r.get("Date","")<=asof]
    audit={"generated_at_utc":now,"as_of":asof,
           "skater_source":sk_info,"goalie_source":goal_info,
           "skater_rows":len(skaters),"goalie_rows":len(goalie_rows),
           "team_5v5_sources":{},"warnings":[]}
    teams={}
    for index, team in enumerate(TEAMS):
        # MoneyPuck throttles bursts: pace the 32 team downloads.
        if index:
            time.sleep(1.15)
        url=f"{money_root}/{season}/regular/{team}.csv"
        try:
            games=parse_team_games(read_csv_bytes(download(url)),team,season,asof)
            teams[team]={"l5":team_window(games,5),"l10":team_window(games,10),
                         "available_games":len(games),"last_date":games[-1]["date"]}
            audit["team_5v5_sources"][team]={"status":"ok","url":url,"games":len(games),
                                             "last_date":games[-1]["date"]}
        except (ValueError, KeyError, urllib.error.URLError, TimeoutError, UnicodeDecodeError) as exc:
            teams[team]={"l5":None,"l10":None,"available_games":0,"last_date":None}
            audit["team_5v5_sources"][team]={"status":"missing","url":url,"error":str(exc)[:240]}
            audit["warnings"].append(f"{team} MoneyPuck unavailable: {str(exc)[:120]}")
    return {"schema_version":"mainer-collector-v1","season":f"{season}-{int(season[-2:])+1:02d}",
            "as_of":asof,"audit":audit,"players":player_windows(skaters),"teams":teams,
            "goalie_rows":goalie_rows}

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--season",default="2026",help="Starting season year, e.g. 2026")
    parser.add_argument("--as-of",default=None,help="Maximum game date YYYY-MM-DD")
    parser.add_argument("--output",default="data/latest.json")
    parser.add_argument("--reuse-current-day",action="store_true",
                        help="For code-only pushes, avoid redownloading an existing valid same-day snapshot")
    args=parser.parse_args()
    result=None
    expected_asof=args.as_of or datetime.now(timezone.utc).date().isoformat()
    existing=Path(args.output)
    if args.reuse_current_day and existing.exists():
        try:
            candidate=json.loads(existing.read_text(encoding="utf-8"))
            good_count=sum(x["status"]=="ok" for x in candidate["audit"]["team_5v5_sources"].values())
            if (candidate.get("as_of")==expected_asof and
                candidate.get("season")==f"{args.season}-{int(args.season[-2:])+1:02d}" and
                good_count==32 and len(candidate["players"])>=100):
                print("Reusing verified same-day source snapshot for code-only validation")
                result=candidate
        except (ValueError, KeyError, TypeError):
            pass
    if result is None:
        result=build(args.season,args.as_of)
    Path(args.output).parent.mkdir(parents=True,exist_ok=True)
    Path(args.output).write_text(json.dumps(result,separators=(",",":"),ensure_ascii=False),encoding="utf-8")
    print(json.dumps({"player_count":len(result["players"]),"skater_rows":result["audit"]["skater_rows"],
                      "money_teams_ok":sum(v["status"]=="ok" for v in result["audit"]["team_5v5_sources"].values()),
                      "warnings":len(result["audit"]["warnings"]),"as_of":result["as_of"]}))
    failed = [(team, meta["error"]) for team, meta in
              result["audit"]["team_5v5_sources"].items()
              if meta["status"] != "ok"]
    if failed:
        print("MoneyPuck source diagnostics (one error per team):", file=sys.stderr)
        for team, reason in failed:
            print(f"  {team}: {reason}", file=sys.stderr)
    if len(result["players"])<100:
        raise SystemExit("Unusually few players; fail pipeline")
    if sum(v["status"]=="ok" for v in result["audit"]["team_5v5_sources"].values())<28:
        raise SystemExit("Insufficient MoneyPuck team coverage (<28/32); do not publish")
if __name__=="__main__":
    main()
