"""Detect loss of already delivered same-day research before a hobby upload."""


def _fields(value, prefix):
    if isinstance(value, dict):
        for key, child in value.items():
            yield from _fields(child, (*prefix, key))
    elif isinstance(value, list):
        for index, child in enumerate(value):
            yield from _fields(child, (*prefix, index))
    elif value is not None and value != "":
        yield prefix


def coverage(payload):
    briefing = payload["briefing"]
    for row in briefing["games"]:
        game = row["game"]
        key = (str(game["id"]), game["away"], game["home"])
        yield (*key, "schedule")
        for field in ("away_team", "home_team", "last10_form", "team_logos",
                      "all_situations_pressure"):
            yield from _fields(row.get(field), (*key, field))
        for team, candidates in row.get("player_opportunities", {}).items():
            for entry in candidates:
                player = entry.get("source_player_id") or entry.get("player")
                for field in ("l5_hits", "l10_hits", "deployment"):
                    yield from _fields(entry.get(field), (*key, team, player, entry["market"], field))
    for kind in ("lineup_profiles", "coaching_profiles"):
        for team, entry in briefing.get(kind, {}).get("teams", {}).items():
            yield from _fields(entry, (kind, team))


def require_nondegrading(current, candidate):
    old_day = current["slate_date_eastern"]
    new_day = candidate["slate_date_eastern"]
    if old_day > new_day:
        raise ValueError("Published hobby slate is newer than the upload candidate")
    if old_day == new_day:
        missing = set(coverage(current)) - set(coverage(candidate))
        if missing:
            counts = {}
            for key in missing:
                group = key[0] if key[0] in {"lineup_profiles", "coaching_profiles"} else key[3]
                counts[group] = counts.get(group, 0) + 1
            raise ValueError(f"Keeping published hobby briefing: candidate lost same-day evidence {counts}")
