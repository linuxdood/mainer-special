"""Read-only NHL gamecenter special-team *event* and shift-time intersection.

The play-by-play feed exposes event-level manpower snapshots. These are
instantaneous, not continuous manpower intervals. Therefore this module
reports sampled skater overlap only; it does NOT classify PP1/PP2/PK1/PK2
units, infer TOI, or change any publishing gate.
"""
from __future__ import annotations

from collections import defaultdict
import json
import re

from src.collect import fetch
from src.official_shiftcharts import shift_url, inspect_shiftcharts

GAMECENTER = "https://api-web.nhle.com/v1/gamecenter"


def clock_seconds(clock: str) -> int:
    if not isinstance(clock, str) or not re.fullmatch(r"\d{1,2}:\d{2}", clock):
        raise ValueError("Invalid game clock")
    minute, second = map(int, clock.split(":"))
    if minute > 20 or second > 59 or (minute == 20 and second):
        raise ValueError("Game clock outside regulation-period bounds")
    return 60 * minute + second


def event_manpower(payload: dict, game_id: str | int) -> dict:
    """Only 5v4 / 4v5 regulation snapshots with both goalies on ice."""
    if (not isinstance(payload, dict)
            or str(payload.get("id")) != str(game_id)
            or not isinstance(payload.get("plays"), list)):
        raise ValueError("NHL gamecenter play-by-play game ID or plays unavailable")
    known = {}
    invalid = 0
    for play in payload["plays"]:
        if not isinstance(play, dict):
            invalid += 1
            continue
        period = (play.get("periodDescriptor") or {}).get("number")
        situation = play.get("situationCode")
        if period not in (1, 2, 3) or not isinstance(situation, str):
            continue
        # Official NHL convention: away goalie/skaters, home skaters/goalie.
        if situation not in ("1541", "1451"):
            continue
        try:
            second = clock_seconds(play.get("timeInPeriod"))
        except ValueError:
            invalid += 1
            continue
        key = (period, second)
        if key in known and known[key] != situation:
            invalid += 1
            known.pop(key, None)
        else:
            known[key] = situation
    return {"source_url": f"{GAMECENTER}/{game_id}/play-by-play",
            "game_id": str(game_id),
            "manpower_events": [{"period": period, "second": second,
                                "situation": situation}
                               for (period, second), situation in sorted(known.items())],
            "invalid_events": invalid,
            "event_state_status": "sampled" if known else "unavailable",
            "full_manpower_intervals_verified": False}


def intersection(events: dict, shifts: dict) -> dict:
    """Count overlapping shifts at event instants; not a unit claim.

    The feed may contain extra/non-player shifts; only stable IDs with
    valid periods, times and unique source shift identifiers are counted.
    """
    if (events.get("event_state_status") != "sampled"
            or shifts.get("status") != "available"):
        return {"status": "unavailable", "samples": [], "units_verified": False}
    rows = shifts.get("rows")
    if not isinstance(rows, list):
        return {"status": "unavailable", "samples": [], "units_verified": False}
    intervals = defaultdict(list)
    invalid = []
    for row in rows:
        try:
            period = row["period"]
            ident = row["playerId"]
            start = clock_seconds(row["startTime"])
            end = clock_seconds(row["endTime"])
            if period not in (1, 2, 3) or not isinstance(ident, int) or end <= start:
                raise ValueError("Invalid period, player ID or shift range")
            intervals[period].append((start, end, ident))
        except (ValueError, KeyError, TypeError) as exc:
            invalid.append(str(exc)[:100])
    # A malformed/zero-duration shift does not invalidate unrelated *sampled*
    # intervals. Preserve the number of excluded rows and mark all findings
    # partial; these remain non-publishable and never authorize unit ranks.
    samples = []
    for point in events["manpower_events"]:
        pid = sorted({ident for start, end, ident in intervals[point["period"]]
                      if start <= point["second"] < end})
        samples.append({"period": point["period"], "second": point["second"],
                        "situation": point["situation"], "active_player_ids": pid})
    status = ("sampled_partial" if invalid else "sampled") if samples else "unavailable"
    return {"status": status, "samples": samples,
            "invalid_shift_rows": len(invalid), "issues": invalid[:8],
            "units_verified": False,
            "note": "Event instants only. Invalid shifts excluded; team mapping and unit ranking unverified."}



def official_game_skaters(payload: dict, game_id: str | int) -> dict:
    """Map stable NHL boxscore player IDs to the *game's* away/home sides.

    Do not use today's roster for historical team assignment or guess from
    surnames. Missing/duplicate IDs disqualify the mapping.
    """
    if not isinstance(payload, dict) or str(payload.get("id")) != str(game_id):
        raise ValueError("Official boxscore game ID mismatch")
    stats = payload.get("playerByGameStats")
    if not isinstance(stats, dict):
        raise ValueError("Official boxscore skater lists missing")
    sides = {}
    all_ids = set()
    for side in ("away", "home"):
        team = (payload.get(side + "Team") or {}).get("abbrev")
        data = stats.get(side + "Team") or {}
        forwards, defense = data.get("forwards"), data.get("defense")
        if not isinstance(team, str) or not team or not isinstance(forwards, list) or not isinstance(defense, list):
            raise ValueError(f"{side}: official boxscore team or skater list missing")
        players = {}
        for player in forwards + defense:
            player_id = player.get("playerId")
            if type(player_id) is not int or player_id <= 0 or player_id in all_ids:
                raise ValueError(f"{side}: duplicate or missing stable NHL player ID")
            all_ids.add(player_id)
            players[player_id] = player.get("name", {})
        if not 15 <= len(players) <= 21:
            raise ValueError(f"{side}: incomplete official previous-game skaters")
        goalies = data.get("goalies")
        if not isinstance(goalies, list) or not goalies:
            raise ValueError(f"{side}: official previous-game goalies missing")
        goalie_ids = []
        for goalie in goalies:
            player_id = goalie.get("playerId")
            if type(player_id) is not int or player_id <= 0 or player_id in all_ids:
                raise ValueError(f"{side}: invalid or duplicate official goalie player ID")
            all_ids.add(player_id)
            goalie_ids.append(player_id)
        sides[side] = {"team": team, "player_ids": sorted(players),
                       "goalie_ids": sorted(goalie_ids)}
    if sides["away"]["team"] == sides["home"]["team"]:
        raise ValueError("Official boxscore duplicated team identity")
    return {"game_id": str(game_id), "sides": sides,
            "source_url": f"{GAMECENTER}/{game_id}/boxscore"}


def assign_sample_teams(overlap: dict, official: dict) -> dict:
    """Classify *sampled* shifts by official previous-game team.

    Never assert PP rank, whole-unit attendance or time-on-ice. An event may
    land on a shift boundary and have extra/missing shifts. Preserve these
    mismatches and never coerce counts into the expected 5-versus-4.
    """
    if overlap.get("status") not in ("sampled", "sampled_partial"):
        return {"status": "unavailable", "samples": [], "units_verified": False}
    sides = official["sides"]
    away = set(sides["away"]["player_ids"])
    home = set(sides["home"]["player_ids"])
    away_goalies = set(sides["away"]["goalie_ids"])
    home_goalies = set(sides["home"]["goalie_ids"])
    if (away | away_goalies) & (home | home_goalies):
        raise ValueError("Official player IDs overlap between teams")
    samples = []
    matched = 0
    count_patterns = defaultdict(int)
    for point in overlap["samples"]:
        ids = set(point["active_player_ids"])
        unknown = sorted(ids - away - home - away_goalies - home_goalies)
        away_ids = sorted(ids & away)
        home_ids = sorted(ids & home)
        observed_away_goalies = sorted(ids & away_goalies)
        observed_home_goalies = sorted(ids & home_goalies)
        # Code: away goalie, away skaters, home skaters, home goalie.
        expected = (5, 4) if point["situation"] == "1541" else (4, 5)
        goalies_present = len(observed_away_goalies) == len(observed_home_goalies) == 1
        exact = ((len(away_ids), len(home_ids)) == expected
                 and goalies_present and not unknown)
        matched += exact
        count_patterns[
            f"{len(away_ids)}-{len(home_ids)}-goalies{len(observed_away_goalies)}+{len(observed_home_goalies)}-unknown{len(unknown)}"
        ] += 1
        samples.append({
            "period": point["period"], "second": point["second"],
            "situation": point["situation"],
            "away_team": sides["away"]["team"],
            "home_team": sides["home"]["team"],
            "away_player_ids": away_ids, "home_player_ids": home_ids,
            "away_goalie_ids": observed_away_goalies,
            "home_goalie_ids": observed_home_goalies,
            "unresolved_player_ids": unknown,
            "expected_skaters": list(expected),
            "exact_instantaneous_counts": exact,
        })
    return {"status": "team_mapped_sampled" if matched else "incomplete_samples",
            "sample_count": len(samples),
            "exact_count_samples": matched,
            "unmatched_count_samples": len(samples) - matched,
            "count_patterns": dict(sorted(count_patterns.items())),
            "samples": samples,
            "units_verified": False,
            "note": "Momentary IDs are assigned to official last-game teams; no unit rank, complete deployment or TOI verified."}


def investigate_game(game_id: str | int, downloader=fetch) -> dict:
    """Source probe only. Never communicates approval to the daily renderer."""
    url = f"{GAMECENTER}/{game_id}/play-by-play"
    shift_source = shift_url(game_id)
    try:
        events = event_manpower(json.loads(downloader(url).decode()), game_id)
        shift_payload = json.loads(downloader(shift_source).decode())
        chart = inspect_shiftcharts(shift_payload, game_id)
        chart["rows"] = shift_payload.get("data", [])
        overlap = intersection(events, chart)
        official = official_game_skaters(
            json.loads(downloader(f"{GAMECENTER}/{game_id}/boxscore").decode()),
            game_id)
        assigned = assign_sample_teams(overlap, official)
        return {"game_id": str(game_id), "gamecenter_source": url,
                "shift_source": shift_source, "event_state_status": events["event_state_status"],
                "manpower_event_count": len(events["manpower_events"]),
                "invalid_events": events["invalid_events"],
                "overlap_status": overlap["status"],
                "sampled_events": len(overlap["samples"]),
                "team_mapping_status": assigned["status"],
                "team_mapped_samples": assigned.get("sample_count", 0),
                "exact_instantaneous_count_samples": assigned.get("exact_count_samples", 0),
                "incomplete_instantaneous_count_samples": assigned.get("unmatched_count_samples", 0),
                "instantaneous_count_patterns": assigned.get("count_patterns", {}),
                "official_boxscore_source": official["source_url"],
                "issues": overlap.get("issues", []),
                "excluded_shift_rows": overlap.get("invalid_shift_rows", 0),
                "units_verified": False}
    except Exception as exc:
        return {"game_id": str(game_id), "status": "source_error",
                "issues": [f"{type(exc).__name__}: {str(exc)[:180]}"],
                "units_verified": False}


def add_event_diagnostics(report: dict, rosters: dict, downloader=fetch) -> dict:
    pending = [team for team, row in report.get("teams", {}).items()
               if "verified_observed_pp_pk_missing" in row.get("blockers", [])]
    cache, result = {}, {}
    for team in pending:
        game_id = rosters.get(team, {}).get("last_game_id")
        if game_id is None:
            result[team] = {"status": "no_official_previous_game",
                            "units_verified": False}
            continue
        key = str(game_id)
        if key not in cache:
            cache[key] = investigate_game(key, downloader)
        result[team] = cache[key]
    return {**report, "official_manpower_event_diagnostics": result,
            "official_manpower_games_checked": len(cache),
            "publication_ready": False}
