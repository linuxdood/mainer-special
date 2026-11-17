"""Source coverage inventory never invents missing lineups or coach reviews."""
import unittest

from src.research_coverage import coverage


def slate():
    return {"slate_date_eastern": "2026-11-17",
            "games": [{"game": {"away": "MTL", "home": "NYR"}}],
            "lineup_profiles": {"teams": {"MTL": {"special_teams": []}}}}


class ResearchCoverageTests(unittest.TestCase):
    def test_reports_independent_blockers_by_team(self):
        history = {"teams": {"MTL": {"status": "official_verified"},
                             "NYR": {"status": "incomplete"}}}
        lineup = {"issues": {"NYR": "prior-game row unavailable"}}
        lib = {"reviewed_on": "2026-11-16", "teams": {
            "MTL": {"name": "Example", "style": "Source reviewed",
                    "commentary": "Source reviewed", "implication": "Context",
                    "source_title": "Review", "url": "https://example.org/source"}}}
        out = coverage(slate(), history, lineup, lib, {"MTL": {}, "NYR": {}})
        self.assertEqual(out["teams_expected"], 2)
        self.assertEqual(out["teams_with_sources"], 1)
        self.assertEqual(out["teams"]["MTL"]["status"], "source_complete")
        self.assertEqual(out["teams"]["NYR"]["blockers"],
                         ["official_player_history_incomplete",
                          "observed_lineup_and_pp_pk_missing",
                          "current_source_reviewed_coaching_missing"])
        self.assertEqual(out["teams"]["NYR"]["observed_lineup_error"],
                         "prior-game row unavailable")

    def test_expired_coaching_never_counted_as_complete(self):
        s = slate()
        h = {"teams": {x: {"status": "official_verified"} for x in ("MTL", "NYR")}}
        s["lineup_profiles"]["teams"]["NYR"] = {}
        lib = {"reviewed_on": "2026-11-01", "teams": {
            x: {"name": "Coach", "style": "style", "commentary": "text",
                "implication": "impact", "source_title": "title",
                "url": "https://example.com/coach"} for x in ("MTL", "NYR")}}
        report = coverage(s, h, {"issues": {}}, lib, {"MTL": {}, "NYR": {}})
        self.assertEqual(report["teams_with_sources"], 0)
        self.assertEqual(report["status"], "incomplete")


if __name__ == "__main__":
    unittest.main()
