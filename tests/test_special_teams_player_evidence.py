"""Regression coverage for historical special-teams player evidence in the HTML."""
import json
import unittest
from pathlib import Path
from src.render_matchups import render

ROOT = Path(__file__).resolve().parents[1]

class SpecialTeamsPlayerEvidenceTests(unittest.TestCase):
    def test_rendered_player_evidence_is_source_gated(self):
        data = json.loads((ROOT / "data/matchups.json").read_text())
        data["lineup_profiles"] = json.loads((ROOT / "data/lineups_2026-11-15.json").read_text())
        html = render(data)
        for token in ("specialTeamsForPlayer", "specialTeamsEvidence", "Observed ", "Projected",
                      "PP / PK role not verified", "candidateDetails(p,teamCode)",
                      "roster(game.player_opportunities[g.away]||[],marketFilter,g.away)",
                      "roster(game.player_opportunities[g.home]||[],marketFilter,g.home)"):
            self.assertIn(token, html)
        self.assertIn("profiles?.as_of!==DATA.slate_date_eastern", html)
        self.assertIn("evidence.observed_date>=DATA.slate_date_eastern", html)
        self.assertIn("names.includes(p.player)", html)
        self.assertIn("PK membership alone does not predict blocks", html)

    def test_future_slate_does_not_embed_historical_lineups(self):
        data = json.loads((ROOT / "data/matchups.json").read_text())
        data["slate_date_eastern"] = "2026-11-16"
        html = render(data)
        self.assertNotIn('"lineup_profiles":', html)

if __name__ == "__main__":
    unittest.main()
