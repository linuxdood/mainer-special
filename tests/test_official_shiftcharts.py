"""Official shift evidence is useful diagnostics, not a unit-membership source."""
import json
import unittest

from src.official_shiftcharts import (
    shift_url, inspect_shiftcharts, collect_shiftchart, add_shift_diagnostics,
)

GAME = 2026020291


def shift(game=GAME, player=8471214, ident=100):
    return {"id": ident, "gameId": game, "playerId": player,
            "period": 1, "startTime": "01:30", "endTime": "02:01"}


class ShiftChartTests(unittest.TestCase):
    def test_exact_game_and_player_ids_are_source_checked(self):
        result = inspect_shiftcharts({"data": [shift(), shift(player=8471215, ident=101)]}, GAME)
        self.assertEqual(result["status"], "available")
        self.assertEqual(result["player_ids"], [8471214, 8471215])
        self.assertFalse(result["pp_pk_units_verified"])
        self.assertIn("cayenneExp=gameId%3D", result["source_url"])

    def test_wrong_game_id_and_duplicate_shift_fails_closed(self):
        result = inspect_shiftcharts({"data": [shift(2026020292), shift()]}, GAME)
        self.assertEqual(result["status"], "unverified")
        self.assertTrue(any("different game" in issue for issue in result["issues"]))
        self.assertTrue(any("duplicate" in issue for issue in result["issues"]))

    def test_absent_shift_data_cannot_be_pretended_to_be_zero_deployment(self):
        report = collect_shiftchart(GAME, downloader=lambda _: json.dumps({"data": []}).encode())
        self.assertEqual(report["status"], "unverified")
        self.assertFalse(report["pp_pk_units_verified"])
        report = collect_shiftchart(GAME, downloader=lambda _: b"broken")
        self.assertEqual(report["status"], "source_error")

    def test_invalid_game_id_never_contacts_source(self):
        with self.assertRaises(ValueError):
            shift_url("other")

    def test_missing_unit_audit_keeps_coverage_and_readiness_unchanged(self):
        report = {"teams": {
            "ANA": {"blockers": ["verified_observed_pp_pk_missing"],
                    "status": "incomplete"},
            "BOS": {"blockers": ["verified_observed_pp_pk_missing"],
                    "status": "incomplete"},
            "NYR": {"blockers": [], "status": "source_complete_for_probe"},
        }, "publication_ready": False, "teams_with_source_evidence": 1}
        rosters = {"ANA": {"last_game_id": GAME},
                   "BOS": {"last_game_id": GAME},
                   "NYR": {"last_game_id": 2026020292}}
        result = add_shift_diagnostics(
            report, rosters,
            downloader=lambda _: json.dumps({"data": [shift()]}).encode())
        self.assertEqual(result["official_shiftchart_games_checked"], 1)
        self.assertEqual(set(result["official_shiftchart_diagnostics"]), {"ANA", "BOS"})
        self.assertEqual(result["teams_with_source_evidence"], 1)
        self.assertFalse(result["publication_ready"])
        self.assertFalse(result["official_shiftchart_diagnostics"]["ANA"]["pp_pk_units_verified"])


if __name__ == "__main__":
    unittest.main()
