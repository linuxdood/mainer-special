"""Load date-correct research profiles with explicit freshness and provenance.

Coaching identity/source commentary is longer-lived than daily projected lines,
but never reuse silently: reviewed date must be <= slate date, no older than
seven days, with a visible original review date. Team coverage is all-or-nothing
per slate; a partial coach review must not masquerade as complete.
"""
import argparse
from datetime import date
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MAX_COACH_REVIEW_AGE_DAYS = 7


def coach_for_team(team: str, slate_day: str, library: dict,
                   max_age: int = MAX_COACH_REVIEW_AGE_DAYS) -> dict | None:
    """Accept only independently source-reviewed, date-current team evidence.

    Existing library-level review dates remain supported; an individual team's
    reviewed_on field takes precedence for incremental research updates.
    """
    record = (library.get("teams") or {}).get(team)
    if not isinstance(record, dict):
        return None
    reviewed = record.get("reviewed_on", library.get("reviewed_on"))
    try:
        age = (date.fromisoformat(slate_day) - date.fromisoformat(reviewed)).days
    except (TypeError, ValueError):
        return None
    if not (0 <= age <= max_age):
        return None
    published = record.get("source_published_on")
    if published is not None:
        try:
            if calendar_source := date.fromisoformat(published):
                if calendar_source > date.fromisoformat(reviewed):
                    return None
        except (ValueError, TypeError):
            return None
    mandatory = ("name", "style", "commentary", "implication",
                 "source_title", "url")
    if not all(isinstance(record.get(field), str) and record[field].strip()
               for field in mandatory):
        return None
    if not record["url"].startswith("https://"):
        return None
    # Show the actual per-team research date rather than a slate-wide date
    # that could misrepresent older individual source review.
    return {**record, "reviewed_on": reviewed, "review_age_days": age}


def coaching_for_slate(slate: dict, library: dict,
                       max_age: int = MAX_COACH_REVIEW_AGE_DAYS, *,
                       allow_partial: bool = False) -> dict | None:
    day = slate.get("slate_date_eastern")
    try:
        date.fromisoformat(day)
        teams = {game["game"][side] for game in slate.get("games", [])
                 for side in ("away", "home")}
    except (TypeError, ValueError, KeyError):
        return None
    if not teams:
        return None
    selected = {team: coach_for_team(team, day, library, max_age)
                for team in teams}
    if allow_partial:
        selected = {team: profile for team, profile in selected.items() if profile is not None}
    if not selected or any(profile is None for profile in selected.values()):
        return None
    reviewed_dates = {profile["reviewed_on"] for profile in selected.values()}
    result = {"as_of": day,
              "note": library.get("source_policy", ""),
              "teams": selected}
    # Legacy fields represent a single common review date only; do not
    # mislabel a mixed-date slate with a single date.
    if len(reviewed_dates) == 1:
        result["reviewed_on"] = next(iter(reviewed_dates))
        result["review_age_days"] = next(iter(selected.values()))["review_age_days"]
    else:
        result["reviewed_on_by_team"] = {team: profile["reviewed_on"]
                                          for team, profile in selected.items()}
    return result


def enrich(slate: dict, library: dict | None = None, *, allow_partial=False) -> dict:
    result = dict(slate)
    if library is None:
        path = ROOT / "data/verified_coaching_library.json"
        library = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    profiles = coaching_for_slate(result, library, allow_partial=allow_partial)
    if profiles:
        result["coaching_profiles"] = profiles
    return result


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--output", required=True)
    args = ap.parse_args()
    source = Path(args.input)
    result = enrich(json.loads(source.read_text(encoding="utf-8")))
    target = Path(args.output)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(result, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    print(json.dumps({
        "date": result.get("slate_date_eastern"),
        "coaching_reviewed_on": result.get("coaching_profiles", {}).get("reviewed_on"),
        "coach_teams": sorted(result.get("coaching_profiles", {}).get("teams", {})),
    }))


if __name__ == "__main__":
    main()
