"""Governance contract: keep release facts and approved feature safeguards visible.

These are lightweight source-contract assertions, not a substitute for browser
interaction, deployment verification, source freshness, or user approval.
"""
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class GovernanceContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.project = (ROOT / "PROJECT_STATE.md").read_text(encoding="utf-8")
        cls.protected = (ROOT / "docs/PROTECTED_FEATURES.md").read_text(encoding="utf-8")
        cls.history = (ROOT / "docs/RELEASE_HISTORY.md").read_text(encoding="utf-8")
        cls.renderer = (ROOT / "src/render_matchups.py").read_text(encoding="utf-8")
        cls.smoke = (ROOT / "scripts/smoke_matchups.cjs").read_text(encoding="utf-8")

    def test_governance_distinguishes_publication_from_commit(self):
        for phrase in ("User-reported", "NOT independently verified",
                       "before edits", "No merges", "Last validated application baseline"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase.lower(), self.project.lower())
        self.assertIn("Reported published", self.history)
        self.assertIn("unknown", self.history.lower())
        self.assertIn("1b66d3e1ced528d04220cc7f44c5f77199aa6c02", self.history)

    def test_protection_register_has_all_twelve_ids(self):
        for n in range(1, 13):
            self.assertIn(f"PF-{n:02d}", self.protected)
        for phrase in ("PP1", "PP2", "PK1", "PK2", "Corsi/Fenwick/xG",
                       "source", "observed-versus-projected", "Matchup Interpretation"):
            self.assertIn(phrase.lower(), self.protected.lower())

    def test_renderer_retains_approved_major_sections(self):
        for phrase in ("Daily research shortlist", "Team profile · contextual matchup lens",
                       "Matchup interpretation · evidence-based, not a bet",
                       "Recent tactical pressure · rolling team results",
                       "Player opportunity intelligence",
                       "Cross-market opportunities", "Lineups ·",
                       "PP1", "PP2", "PK1", "PK2",
                       "Coaching systems · sourced matchup intelligence",
                       "data-short-market", "shortlist-minimum"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, self.renderer)

    def test_existing_interaction_smoke_remains_present(self):
        for marker in ("data-shortlist-game", "id=\"player-team\"",
                       "id=\"player-search\"", "protected-interpretation",
                       "protected-pressure", "lineups"):
            with self.subTest(marker=marker):
                self.assertIn(marker, self.smoke)


if __name__ == "__main__":
    unittest.main()
