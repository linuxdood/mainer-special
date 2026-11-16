"""Collect independent NHL current rosters for daily lineup/player integrity QA.

Current roster membership corroborates team assignment; it does not prove a
player will dress, play on a specific line, or remain on PP/PK units.
"""
import argparse
import json
import urllib.request
from pathlib import Path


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
            result[code] = fetch_team(code)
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
