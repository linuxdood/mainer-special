"""Build the same full-slate research package in production and in PR review."""
import argparse
from datetime import date, datetime, timezone
import json
from pathlib import Path
import subprocess
import sys

from scripts.build_current_slate_review import fetch_assets
from scripts.build_hobby_briefing import EASTERN, build, write
from src.collect import fetch
from src.fetch_official_rosters import collect as collect_rosters
from src.matchups import prior_day
from src.observed_lineups import collect as collect_lineups
from src.official_slate_verify import SCORE_URL, official_games


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--day", default=datetime.now(timezone.utc).astimezone(EASTERN).date().isoformat())
    parser.add_argument("--output-dir", type=Path, default=Path("dist"))
    args = parser.parse_args()
    day = date.fromisoformat(args.day).isoformat()
    out = args.output_dir
    out.mkdir(parents=True, exist_ok=True)
    raw = fetch(f"{SCORE_URL}/{day}")
    scoreboard = json.loads(raw)
    games = official_games(scoreboard, day)
    research = lineups = assets = None
    if games:
        scoreboard_path = out / "hobby_scoreboard.json"
        scoreboard_path.write_bytes(raw)
        snapshot_path = out / "hobby_latest.json"
        research_path = out / "hobby_matchups.json"
        slate_date = date.fromisoformat(day)
        season = str(slate_date.year - (slate_date.month < 8))
        snapshot_path.unlink(missing_ok=True)
        # The stricter collector can emit a usable partial snapshot and still fail
        # its comprehensive coverage threshold. Only consume newly written data.
        subprocess.run([sys.executable, "-m", "src.collect", "--season", season,
                        "--as-of", prior_day(day), "--output", str(snapshot_path)], check=False)
        try:
            if snapshot_path.exists():
                subprocess.run([sys.executable, "-m", "src.matchups", "--full-slate",
                            "--date", day, "--scoreboard", str(scoreboard_path),
                            "--input", str(snapshot_path), "--output", str(research_path)], check=True)
                research = json.loads(research_path.read_bytes())
        except subprocess.CalledProcessError as error:
            print(f"Optional player and 5v5 research unavailable: {error}")
        slate = {"slate_date_eastern": day, "games": [{"game": game} for game in games]}
        rosters = collect_rosters(slate)
        lineups, audit = collect_lineups(slate, rosters, allow_partial_units=True)
        (out / "hobby_lineup_audit.json").write_text(json.dumps(audit, indent=2), encoding="utf-8")
        teams = {game[side]: {} for game in games for side in ("away", "home")}
        assets = fetch_assets({"date_eastern": day, "teams": teams})

    # Refresh game states for the shortlist after potentially lengthy collection.
    current = json.loads(fetch(f"{SCORE_URL}/{day}")) if games else scoreboard
    briefing = build(day, current, assets=assets, research=research, lineups=lineups, strict_history=True)
    write(briefing, out / "hobby_briefing.json", out / "Mainer_Special_Hobby_Briefing.html")


if __name__ == "__main__":
    main()
