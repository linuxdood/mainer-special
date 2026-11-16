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


def coaching_for_slate(slate: dict, library: dict, max_age: int = MAX_COACH_REVIEW_AGE_DAYS) -> dict | None:
    day = slate.get("slate_date_eastern")
    reviewed = library.get("reviewed_on")
    try:
        age = (date.fromisoformat(day) - date.fromisoformat(reviewed)).days
    except (TypeError, ValueError):
        return None
    if not (0 <= age <= max_age):
        return None
    teams = {
        game["game"][side]
        for game in slate.get("games", []) for side in ("away", "home")
    }
    source = library.get("teams") or {}
    if not teams or not teams.issubset(source):
        return None
    selected = {}
    for team in teams:
        p = source[team]
        if not all(isinstance(p.get(k), str) and p[k].strip()
                   for k in ("name", "style", "commentary", "implication", "source_title", "url")):
            return None
        if not p["url"].startswith("https://"):
            return None
        selected[team] = p
    return {
        "as_of": day,
        "reviewed_on": reviewed,
        "review_age_days": age,
        "note": library.get("source_policy", ""),
        "teams": selected,
    }


def enrich(slate: dict, library: dict | None = None) -> dict:
    result = dict(slate)
    if library is None:
        path = ROOT / "data/verified_coaching_library.json"
        library = json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}
    profiles = coaching_for_slate(result, library)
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
