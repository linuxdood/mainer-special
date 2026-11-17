"""Current-day source probe is diagnostic and never ready for delivery."""
import unittest

from scripts.probe_current_slate import probe
from tests.test_observed_lineups import roster, page


class CurrentSlateSourceProbeTests(unittest.TestCase):
    def test_two_teams_with_source_claims_are_diagnostic_only(self):
        game = {"id": 2026020331, "gameType": 2, "gameState": "FUT",
                "startTimeUTC": "2026-11-17T23:00:00Z",
                "awayTeam": {"abbrev": "MTL"}, "homeTeam": {"abbrev": "NYR"}}
        def official(code, day):
            item = roster(code)
            item["last_game_date"] = "2026-11-14" if code == "MTL" else "2026-11-13"
            item["last_game_skaters"] = []
            return item
        lib = {"reviewed_on": "2026-11-17", "teams": {
            code: {"name": "Source Coach", "style": "source", "commentary": "source",
                   "implication": "source", "source_title": "official",
                   "url": "https://example.org/verified"}
            for code in ("MTL", "NYR")}}
        report = probe("2026-11-17", {"games": [game]}, official,
                       lineup_getter=lambda _: page(), library=lib)
        self.assertEqual(report["games"], 1)
        self.assertEqual(report["teams_expected"], 2)
        self.assertFalse(report["publication_ready"])
        self.assertEqual(report["teams"]["MTL"]["observed_date"], "2026-11-14")
        self.assertIn("official_previous_game_unavailable",
                      report["teams"]["MTL"]["blockers"])

    def test_acting_bench_unknown_cannot_be_marked_fully_sourced(self):
        game = {"id": 2026020331, "gameType": 2, "gameState": "FUT",
                "startTimeUTC": "2026-11-17T23:00:00Z",
                "awayTeam": {"abbrev": "MTL"}, "homeTeam": {"abbrev": "NYR"}}
        lib = {"reviewed_on": "2026-11-17", "teams": {
            code: {"name": "Acting Coach", "style": "source", "commentary": "source",
                   "implication": "source", "source_title": "official",
                   "url": "https://example.org/verified",
                   **({"game_day_bench_status": "unconfirmed"} if code == "MTL" else {})}
            for code in ("MTL", "NYR")}}
        report = probe("2026-11-17", {"games": [game]},
                       lambda code, _: roster(code),
                       lineup_getter=lambda _: page(), library=lib)
        self.assertIn("game_day_bench_unconfirmed",
                      report["teams"]["MTL"]["blockers"])
        self.assertFalse(report["publication_ready"])


if __name__ == "__main__":
    unittest.main()
