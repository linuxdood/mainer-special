"""Regression tests for daily readiness and verified roster provenance."""
import unittest

from src.daily_readiness import audit, normalized_name, official_roster_names


def slate(date="2026-11-16", candidates=None, lineups=None, coaches=None):
    return {
        "slate_date_eastern": date,
        "games": [{
            "game": {"away": "MTL", "home": "NYR"},
            "player_opportunities": candidates if candidates is not None else {
                "MTL": [{"player": "Sample Montreal", "market": "sog2"}],
                "NYR": [{"player": "Sample Ranger", "market": "sog2"}],
            },
        }],
        **({"lineup_profiles": lineups} if lineups is not None else {}),
        **({"coaching_profiles": coaches} if coaches is not None else {}),
    }


def source():
    return {
        "as_of": "2026-11-16",
        "players": [
            {"latest_team": "MTL", "l10": {"sog2": {"hits": 7}}, "player": "Sample Montreal"},
            {"latest_team": "NYR", "l10": {"sog2": {"hits": 8}}, "player": "Sample Ranger"},
        ],
    }


def rosters():
    return {
        "MTL": {"forwards": [{"firstName": {"default": "Sample"}, "lastName": {"default": "Montreal"}}]},
        "NYR": {"forwards": [{"firstName": {"default": "Sample"}, "lastName": {"default": "Ranger"}}]},
    }


def profiles():
    unit = {
        "forwards": [["A", "B", "C"]],
        "defense": [["D", "E"]],
        "goalies": ["G"],
        "special_teams": [["A"], ["B"], ["C"], ["D"]],
    }
    return {
        "as_of": "2026-11-16",
        "teams": {"MTL": unit, "NYR": unit},
    }


class DailyReadinessTests(unittest.TestCase):
    def test_normalized_names_and_rosters(self):
        self.assertEqual(normalized_name("  Émile  François-Joseph "), "emile francois joseph")
        self.assertIn("sample ranger", official_roster_names(rosters()["NYR"]))

    def test_november16_missing_data_must_block_publication(self):
        result = audit(source(), slate(candidates={"MTL": [], "NYR": [
            {"player": "Sample Ranger", "market": "sog2"}
        ]}), rosters())
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertEqual(result["teams"]["MTL"]["screened_player_market_records"], 0)
        self.assertTrue(any("MTL: zero players" in i for i in result["issues"]))
        self.assertTrue(any("lineup" in i for i in result["issues"]))
        self.assertTrue(any("coaching" in i for i in result["issues"]))

    def test_player_claims_require_independent_roster_match(self):
        result = audit(source(), slate(), {
            "MTL": {"forwards": [{"firstName": {"default": "Other"}, "lastName": {"default": "Player"}}]},
            "NYR": rosters()["NYR"],
        })
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertIn("sample montreal", result["teams"]["MTL"]["non_roster_candidates"])

    def test_old_date_lineups_cannot_pass(self):
        old = profiles()
        old["as_of"] = "2026-11-15"
        result = audit(source(), slate(lineups=old, coaches={"teams": {"MTL": {}, "NYR": {}}}), rosters())
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertTrue(any("lineup" in i for i in result["issues"]))

    def test_complete_sourced_fixture_is_ready(self):
        result = audit(source(), slate(
            lineups=profiles(),
            coaches={"teams": {"MTL": {"name": "Verified Coach"}, "NYR": {"name": "Other Verified Coach"}}},
        ), rosters())
        self.assertTrue(result["ready_for_auto_publish"])
        self.assertEqual(result["issues"], [])

    def test_no_roster_does_not_claim_verified(self):
        result = audit(source(), slate(lineups=profiles(),
                     coaches={"teams": {"MTL": {"name": "A"}, "NYR": {"name": "B"}}}))
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertEqual(result["teams"]["MTL"]["player_coverage"], "unverified")


if __name__ == "__main__":
    unittest.main()
