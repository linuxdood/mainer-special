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
        return {"game_id": str(game_id), "gamecenter_source": url,
                "shift_source": shift_source, "event_state_status": events["event_state_status"],
                "manpower_event_count": len(events["manpower_events"]),
                "invalid_events": events["invalid_events"],
                "overlap_status": overlap["status"],
                "sampled_events": len(overlap["samples"]),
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
