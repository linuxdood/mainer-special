"""Independent official-NHL historical skater records for daily player screening.

Use official season schedules and reconciled NHL gamecenter boxscores, before
the chosen slate date. Only replace a provider's team history when a fully
validated last-20-game window yields a meaningful eligible L10 sample.
Never create projected stats, invent matches or use games at/after cutoff.
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path

from src.collect import canonical, fetch, player_windows
from src.daily_readiness import normalized_name
from src.rolling_pressure import ROOT, FINAL, _integer, verified_game_boxscore


def completed_games(payload: dict, team: str, cutoff: str, limit: int = 20) -> list[dict]:
    games = {}
    for g in payload.get("games", []):
        if g.get("gameType") != 2 or g.get("gameState", "").upper() not in FINAL:
            continue
        date = g.get("gameDate", "")
        identifier = g.get("id")
        participants = {canonical((g.get(side) or {}).get("abbrev", ""))
                        for side in ("awayTeam", "homeTeam")}
        if not date or date >= cutoff or not isinstance(identifier, int) or team not in participants:
            continue
        games[identifier] = {"id": identifier, "date": date}
    return sorted(games.values(), key=lambda g: (g["date"], g["id"]))[-limit:]


def player_records(payload: dict, gid: int, game_date: str) -> list[dict] | None:
    if not verified_game_boxscore(payload, gid):
        return None
    raw = payload.get("playerByGameStats", {})
    output = []
    for side in ("away", "home"):
        own = canonical(payload.get(side + "Team", {}).get("abbrev", ""))
        other_side = "away" if side == "home" else "home"
        opponent = canonical(payload.get(other_side + "Team", {}).get("abbrev", ""))
        stats = raw.get(side + "Team") or {}
        for category in ("forwards", "defense"):
            for p in stats.get(category) or []:
                pid = p.get("playerId")
                nm = p.get("name") or {}
                name = nm.get("default", "") if isinstance(nm, dict) else str(nm)
                shots, blocks, goals, assists = (
                    _integer(p.get("sog")), _integer(p.get("blockedShots")),
                    _integer(p.get("goals")), _integer(p.get("assists"))
                )
                if not isinstance(pid, int) or not name or None in (shots, blocks, goals, assists):
                    return None
                output.append({
                    "date": game_date, "player": name,
                    "source_player_id": f"nhl:{pid}", "team": own,
                    "opponent": opponent, "position": "D" if category == "defense" else "F",
                    "goals": goals, "assists": assists, "points": goals + assists,
                    "shots": shots, "blocks": blocks,
                })
    return output


def enrich(snapshot: dict, slate: dict, getter=None, min_eligible: int = 8) -> tuple[dict, dict]:
    get = getter or (lambda url: json.loads(fetch(url).decode("utf-8")))
    date = slate["slate_date_eastern"]
    year = int(snapshot.get("season", "2026")[:4])
    season_id = f"{year}{year + 1}"
    teams = sorted({
        canonical(g["game"][side]) for g in slate.get("games", [])
        for side in ("away", "home")
    })
    calendars = {}
    report = {"as_of": date, "source": "Official NHL regular-season gamecenter boxscores",
              "teams": {}, "boxscores_requested": 0}
    for team in teams:
        try:
            games = completed_games(
                get(f"{ROOT}/club-schedule-season/{team}/{season_id}"), team, date
            )
            calendars[team] = games
        except Exception as exc:
            calendars[team] = []
            report["teams"][team] = {"status": "source_error", "reason": str(exc)[:160]}
    all_ids = {g["id"] for games in calendars.values() for g in games}
    report["boxscores_requested"] = len(all_ids)
    boxes = {}

    def retrieve(gameid):
        try:
            box = get(f"{ROOT}/gamecenter/{gameid}/boxscore")
            rows = player_records(box, gameid, box.get("gameDate", ""))
            return gameid, rows
        except Exception:
            return gameid, None

    with ThreadPoolExecutor(max_workers=5) as pool:
        for job in as_completed([pool.submit(retrieve, gid) for gid in all_ids]):
            gid, rows = job.result()
            boxes[gid] = rows

    base = snapshot.get("players") or []
    used = set()
    replacement = []
    for team, games in calendars.items():
        if team in report["teams"]:
            continue
        missing = [g["id"] for g in games if boxes.get(g["id"]) is None]
        # The last ten team games are non-negotiable. Earlier games are
        # supplemental to obtain 10 *player appearances* and can be omitted
        # if the NHL service has an isolated older schema/source failure.
        recent_ids = {g["id"] for g in games[-10:]}
        critical_missing = [gid for gid in missing if gid in recent_ids]
        team_entries = []
        if len(games) >= 10 and not critical_missing:
            seen = set()
            for game in games:
                if game["id"] in missing:
                    continue
                for entry in boxes[game["id"]]:
                    if entry["team"] != team:
                        continue
                    key = (game["id"], entry["source_player_id"])
                    if key in seen:
                        critical_missing.append(game["id"])
                        break
                    seen.add(key)
                    team_entries.append(entry)
        if critical_missing or len(games) < 10:
            report["teams"][team] = {
                "status": "incomplete", "games": len(games),
                "unverified_game_ids": sorted(set(critical_missing)),
            }
            continue
        official = player_windows(team_entries)
        eligible = [p for p in official if p.get("l10")]
        if len(eligible) < min_eligible:
            report["teams"][team] = {
                "status": "insufficient_history", "eligible_l10": len(eligible)
            }
            continue
        # Preserve provider IDs for the existing deployment join when name
        # matches one-to-one; otherwise retain explicit NHL-prefixed IDs.
        provider = defaultdict(list)
        for p in base:
            if p.get("latest_team") == team:
                provider[normalized_name(p.get("player", ""))].append(p)
        for p in official:
            match = provider.get(normalized_name(p["player"]), [])
            if len(match) == 1:
                p["source_player_id"] = match[0]["source_player_id"]
            p["historical_source"] = "NHL official gamecenter, last 20 completed team games"
            p["historical_cutoff"] = date
        replacement.extend(official)
        used.add(team)
        report["teams"][team] = {
            "status": "official_verified", "team_games": len(games),
            "players_with_l10": len(eligible),
            "official_players": len(official),
            "older_game_ids_excluded": sorted(set(missing)),
            "last_game_date": games[-1]["date"],
        }
    result = dict(snapshot)
    result["players"] = [p for p in base if p.get("latest_team") not in used] + replacement
    result["official_player_enrichment"] = report
    return result, report


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--snapshot", required=True)
    parser.add_argument("--slate", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--audit-output", default="dist/official_player_audit.json")
    args = parser.parse_args()
    snap = json.loads(Path(args.snapshot).read_text(encoding="utf-8"))
    slate = json.loads(Path(args.slate).read_text(encoding="utf-8"))
    output, report = enrich(snap, slate)
    path = Path(args.output)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(output, separators=(",", ":"), ensure_ascii=False), encoding="utf-8")
    audit_file = Path(args.audit_output)
    audit_file.parent.mkdir(parents=True, exist_ok=True)
    audit_file.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False))


if __name__ == "__main__":
    main()
