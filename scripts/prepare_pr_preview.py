"""Produce a pregame-cutoff preview from committed matchup feed without changing source data.

Fetch only official NHL gamecenter information before the historical slate date.
Do not alter immutable pregame candidates, retrospective audit, or committed JSON.
"""
import argparse
import json
from pathlib import Path

from src.collect import canonical
from src.rolling_pressure import build as official_pressure


def enrich(data, pressure):
    games = data.get("games", [])
    for game in games:
        away = canonical(game["game"]["away"])
        home = canonical(game["game"]["home"])
        game["all_situations_pressure"] = {
            "away": pressure["teams"].get(away),
            "home": pressure["teams"].get(home),
            "source": pressure["source"],
            "as_of": pressure["as_of"],
        }
    data["all_situations_pressure_audit"] = pressure["audit"]
    return data


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--input", default="data/matchups.json")
    parser.add_argument("--snapshot", default="data/latest.json")
    parser.add_argument("--output", default="dist/pr_preview_matchups.json")
    args = parser.parse_args()
    data = json.loads(Path(args.input).read_text(encoding="utf-8"))
    snapshot = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    codes = sorted({
        canonical(code) for game in data.get("games", [])
        for code in (game["game"]["away"], game["game"]["home"])
    })
    if codes:
        pressure = official_pressure(codes, snapshot["season"], data["slate_date_eastern"])
        data = enrich(data, pressure)
        coverage = {
            code: {w: bool(pressure["teams"].get(code, {}).get(w, {}).get("complete"))
                   for w in ("l5", "l10")}
            for code in codes
        }
        print("Official all-situations preview coverage:", json.dumps(coverage, sort_keys=True))
    dest = Path(args.output)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(data, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    print(f"Safe preview JSON: {dest} ({len(codes)} relevant teams)")


if __name__ == "__main__":
    main()
