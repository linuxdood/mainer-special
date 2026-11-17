"""Incomplete current NHL slate review must not invent analysis or be publishable."""
import unittest
from scripts.build_current_slate_review import build
from src.render_matchups import render, eligible_coverage


def probe():
    return {"schema": "mainer-current-slate-source-probe-v1",
            "date_eastern": "2026-11-17",
            "publication_ready": False,
            "official_scoreboard": "https://api-web.nhle.com/v1/score/2026-11-17",
            "games": 1, "teams_expected": 2,
            "matchups": [{"id": "2026020301", "away": "ANA", "home": "BOS",
                          "start_utc": "2026-11-17T23:00:00+00:00", "game_state": "FUT"}],
            "teams": {"ANA": {"status": "incomplete", "blockers": ["verified_observed_pp_pk_missing"]},
                      "BOS": {"status": "source_complete_for_probe", "blockers": []}}}


class CurrentSlateMatchupsTests(unittest.TestCase):
    def test_build_all_matchups_without_fabrication(self):
        report = probe()
        data = build(report, generated_at="2026-11-17T17:00:00Z")
        self.assertTrue(data["review_only"])
        self.assertFalse(data["publication_ready"])
        self.assertEqual(data["games_upcoming"], 1)
        self.assertEqual(data["slate_shortlist"], [])
        row = data["games"][0]
        self.assertEqual(row["game"]["home"], "BOS")
        self.assertEqual(row["player_opportunities"], {"ANA": [], "BOS": []})
        self.assertEqual(row["data_status"], "incomplete")
        self.assertEqual(row["away_team"], {})
        self.assertEqual(row["review_interest"]["level"], "unavailable")
        self.assertIsNotNone(eligible_coverage(data, report))
        html = render(data, coverage_review=report)
        self.assertIn("UNPUBLISHED SOURCE-COVERAGE REVIEW", html)
        self.assertIn('"review_only":true', html)
        self.assertIn('"publication_ready":false', html)
        self.assertIn("Research source coverage", html)
        self.assertIn('id="section-slate"', html)
        self.assertIn('id="lineups"', html)

    def test_different_game_or_team_fails_closed(self):
        for kind in ("game", "duplicate", "missing_team", "ready"):
            report = probe()
            if kind == "game":
                report["games"] = 2
            elif kind == "duplicate":
                report["matchups"][0]["home"] = "ANA"
            elif kind == "missing_team":
                del report["teams"]["BOS"]
            elif kind == "ready":
                report["publication_ready"] = True
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                build(report)

    def test_source_report_is_not_mutated(self):
        report = probe()
        old = dict(report)
        build(report)
        self.assertEqual(report, old)


if __name__ == "__main__":
    unittest.main()
