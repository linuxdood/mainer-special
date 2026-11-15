"""Conservative rolling all-situations NHL team boxscore pressure.

Only exact last-N completed regular-season games enter a metric. Official team
shots are reconciled against every skater's SOG; any missing/ambiguous boxscore
suppresses that window instead of substituting an older game or a zero.
"""
from __future__ import annotations

import json
from datetime import date
from concurrent.futures import ThreadPoolExecutor, as_completed
from src.collect import canonical, fetch

ROOT = "https://api-web.nhle.com/v1"
METRICS = ("shots_for", "shots_against", "blocks_for", "blocks_against", "goals_for", "goals_against")
FINAL = {"OFF", "FINAL"}


def _integer(value):
    if isinstance(value, bool):
        return None
    try:
        result = float(value)
        if not result.is_integer() or result < 0 or result > 150:
            return None
        return int(result)
    except (TypeError, ValueError, OverflowError):
        return None


def schedule_last10(payload: dict, team: str, cutoff: str) -> list[dict]:
    games = payload.get("games")
    if not isinstance(games, list):
        raise ValueError("Official schedule missing games")
    selected = {}
    for g in games:
        if g.get("gameType") != 2 or str(g.get("gameState", "")).upper() not in FINAL:
            continue
        day = g.get("gameDate")
        if not isinstance(day, str) or day >= cutoff:
            continue
        game_id = g.get("id")
        sides = (canonical((g.get(side) or {}).get("abbrev", "")) for side in ("awayTeam", "homeTeam"))
        if team not in tuple(sides) or not isinstance(game_id, int):
            continue
        if game_id in selected:
            raise ValueError("Duplicate game in official season schedule")
        selected[game_id] = {"id": game_id, "date": day}
    return sorted(selected.values(), key=lambda x: (x["date"], x["id"]))[-10:]


def verified_game_boxscore(payload: dict, game_id: int) -> dict | None:
    if payload.get("id") != game_id or payload.get("gameType") != 2 or str(payload.get("gameState", "")).upper() not in FINAL:
        return None
    raw = payload.get("playerByGameStats")
    if not isinstance(raw, dict):
        return None
    out = {}
    for side in ("away", "home"):
        club = payload.get(side + "Team") or {}
        abbr = canonical(str(club.get("abbrev", "")))
        official_sog = _integer(club.get("sog"))
        skaters = (raw.get(side + "Team") or {})
        forwards = skaters.get("forwards")
        defense = skaters.get("defense")
        if not isinstance(forwards, list) or not isinstance(defense, list):
            return None
        roster = forwards + defense
        if not 15 <= len(roster) <= 21 or not abbr or official_sog is None:
            return None
        sums = {"shots": 0, "blocks": 0, "goals": 0}
        for row in roster:
            for field, key in (("sog", "shots"), ("blockedShots", "blocks"), ("goals", "goals")):
                value = _integer(row.get(field))
                if value is None:
                    return None
                sums[key] += value
        if sums["shots"] != official_sog:
            return None
        out[side] = {"team": abbr, **sums}
    if out["away"]["team"] == out["home"]["team"]:
        return None
    return {"away": out["away"], "home": out["home"], "date": payload.get("gameDate")}


def strict_window(game_ids: list[dict], boxes: dict, code: str, n: int) -> dict:
    expected = min(n, len(game_ids))
    missing = []
    dated = []
    for game in game_ids[-n:]:
        box = boxes.get(game["id"])
        if not isinstance(box, dict) or box.get("date") != game["date"]:
            missing.append(game["id"])
            continue
        a, h = box["away"], box["home"]
        if code == a["team"]:
            own, opp = a, h
        elif code == h["team"]:
            own, opp = h, a
        else:
            missing.append(game["id"])
            continue
        dated.append((game, own, opp))
    complete = len(game_ids) >= n and len(dated) == n and not missing
    metrics = None
    if complete:
        metrics = {}
        for name, column, is_opponent in (
            ("shots_for", "shots", False), ("shots_against", "shots", True),
            ("blocks_for", "blocks", False), ("blocks_against", "blocks", True),
            ("goals_for", "goals", False), ("goals_against", "goals", True),
        ):
            metrics[name] = round(sum((opp if is_opponent else own)[column] for _, own, opp in dated) / n, 2)
    return {"expected": n, "covered": len(dated), "complete": complete,
            "missing_game_ids": missing,
            "first_date": game_ids[-n]["date"] if len(game_ids) >= n else None,
            "last_date": game_ids[-1]["date"] if game_ids else None,
            "metrics": metrics}


def build(codes: list[str], season: str, cutoff_day: str, getter=None) -> dict:
    """Source-aware retrieval. Fail closed for any missing window, not whole slate."""
    date.fromisoformat(cutoff_day)
    get = getter or (lambda url: json.loads(fetch(url).decode("utf-8")))
    code_list = sorted({canonical(code) for code in codes})
    schedules, issues = {}, {}
    start_year = int(str(season)[:4])
    season_id = f"{start_year}{start_year + 1}"
    for code in code_list:
        try:
            selected = schedule_last10(get(f"{ROOT}/club-schedule-season/{code}/{season_id}"), code, cutoff_day)
            schedules[code] = selected
        except Exception as exc:
            schedules[code] = []
            issues[code] = f"Official schedule unavailable: {str(exc)[:120]}"
    game_ids = sorted({item["id"] for games in schedules.values() for item in games})
    boxes = {}
    def retrieve(game_id):
        try:
            return game_id, verified_game_boxscore(get(f"{ROOT}/gamecenter/{game_id}/boxscore"), game_id)
        except Exception:
            return game_id, None
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(retrieve, game_id) for game_id in game_ids]
        for result in as_completed(futures):
            game_id, box = result.result()
            boxes[game_id] = box
    teams = {code: {"l5": strict_window(games, boxes, code, 5),
                     "l10": strict_window(games, boxes, code, 10)}
             for code, games in schedules.items()}
    return {"schema_version": "mainer-all-situations-pressure-v1",
            "source": "NHL official club season schedule and gamecenter boxscore",
            "as_of": cutoff_day, "teams": teams,
            "audit": {"official_games_requested": len(game_ids),
                      "boxscores_verified": sum(box is not None for box in boxes.values()),
                      "issues": issues}}
