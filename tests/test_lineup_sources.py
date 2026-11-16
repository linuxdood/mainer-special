"""Regression assertions for the fixed, source-attributed pregame lineup snapshot."""
import json
import unittest
from pathlib import Path

from src.render_matchups import render


ROOT = Path(__file__).resolve().parents[1]
UNITS = ("PP1", "PP2", "PK1", "PK2")


class LineupSourcesTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.snapshot = json.loads((ROOT / "data/lineups_2026-11-15.json").read_text())
        cls.matchups = json.loads((ROOT / "data/matchups.json").read_text())

    def test_all_reference_slate_teams_have_four_source_attributed_units(self):
        # The 2026-11-15 historical fixture is immutable. Never derive its
        # club roster from data/matchups.json, which updates every new slate.
        expected = {"EDM", "PHI", "FLA", "DAL", "CGY", "ANA", "VAN", "VGK", "NSH", "SJS"}
        self.assertEqual(expected, set(self.snapshot["teams"]))
        for team, data in self.snapshot["teams"].items():
            with self.subTest(team=team):
                units = data["special_teams"]
                self.assertEqual(len(units), 4)
                evidence = data["special_teams_evidence"]
                self.assertEqual(evidence["scope"], "observed_previous_game")
                self.assertTrue(evidence["source_url"].startswith("https://"))
                for key, players in zip(UNITS, units):
                    self.assertEqual(len(players), 5 if key.startswith("PP") else 4)
                    self.assertEqual(len(set(players)), len(players))
                    unit_source = evidence.get("unit_overrides", {}).get(key, evidence)
                    self.assertTrue(unit_source["source_url"].startswith("https://"))
                    self.assertIn(unit_source["scope"], ("projected", "observed_previous_game"))

    def test_exact_source_exception_is_explicit(self):
        evidence = self.snapshot["teams"]["FLA"]["special_teams_evidence"]
        self.assertEqual(evidence["unit_overrides"]["PP2"]["scope"], "projected")
        self.assertEqual(self.snapshot["as_of"], "2026-11-15")

    def test_lineups_not_carried_into_other_dates(self):
        other = json.loads(json.dumps(self.matchups))
        other["slate_date_eastern"] = "2026-11-16"
        html = render(other)
        self.assertIn("No dated, source-verified projected lines", html)


if __name__ == "__main__":
    unittest.main()
