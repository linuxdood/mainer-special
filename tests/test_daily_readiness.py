"""Regression tests for daily readiness and verified roster provenance."""
import copy
import unittest

from src.daily_readiness import audit, normalized_name, official_roster_names


def slate(date="2026-11-16", candidates=None, lineups=None, coaches=None):
    return {
        "slate_date_eastern": date,
        "games": [{
            "game": {"id": "2026020300", "away": "MTL", "home": "NYR"},
            "data_status": "ready",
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


def schedule_audit():
    return {"status": "verified", "verified": True, "slate_date_eastern": "2026-11-16", "issues": []}


def profiles():
    unit = {
        "forwards": [["A", "B", "C"]],
        "defense": [["D", "E"]],
        "goalies": ["G"],
        "special_teams": [["A","B","C","D","E"], ["F","G","H","I","J"],
                          ["K","L","M","N"], ["O","P","Q","R"]],
        "special_teams_evidence": {
            "scope":"observed_previous_game","source_url":"https://example.org/verified-unit",
            "observed_date":"2026-11-15"
        },
    }
    return {
        "as_of": "2026-11-16",
        "teams": {"MTL": unit, "NYR": unit},
    }


def coaches():
    return {
        "as_of":"2026-11-16",
        "teams":{
            team:{"name":"Coach "+team,"style":"Source-quoted priority",
                  "commentary":"Source-reviewed tactical context",
                  "implication":"Compare against observed Corsi and expected goals",
                  "source_title":"Source review",
                  "url":"https://example.org/coach"}
            for team in ("MTL","NYR")
        }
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
            coaches=coaches(),
        ), rosters(), history_audit={"teams": {"MTL": {"status": "official_verified"},
                                                 "NYR": {"status": "official_verified"}}}, schedule_audit=schedule_audit())
        self.assertTrue(result["ready_for_auto_publish"])
        self.assertEqual(result["issues"], [])

    def test_missing_schedule_audit_blocks_otherwise_complete_fixture(self):
        result = audit(source(), slate(lineups=profiles(), coaches=coaches()), rosters(),
                       {"teams": {"MTL": {"status": "official_verified"},
                                  "NYR": {"status": "official_verified"}}})
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertTrue(any("schedule reconciliation" in x for x in result["issues"]))

    def test_missing_independent_history_blocks_otherwise_complete_fixture(self):
        result = audit(source(), slate(lineups=profiles(), coaches=coaches()), rosters())
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertIn("Independent official player-history audit missing", result["issues"])

    def test_duplicate_game_and_team_are_detected(self):
        feed = slate(lineups=profiles(), coaches=coaches())
        feed["games"].append(dict(feed["games"][0]))
        report = audit(source(), feed, rosters(),
                       {"teams": {"MTL": {"status": "official_verified"},
                                  "NYR": {"status": "official_verified"}}})
        self.assertFalse(report["ready_for_auto_publish"])
        self.assertEqual(report["game_checks"][1]["status"], "incomplete")
        self.assertTrue(any("duplicate NHL game ID" in x for x in report["issues"]))

    def test_previous_game_unit_date_must_match_official_last_game(self):
        lineups = copy.deepcopy(profiles())
        roster = rosters()
        roster["MTL"]["last_game_date"] = "2026-11-14"
        out = audit(source(), slate(lineups=lineups, coaches=coaches()),
                    roster, {"teams": {"MTL": {"status": "official_verified"},
                                       "NYR": {"status": "official_verified"}}},
                    schedule_audit())
        self.assertFalse(out["ready_for_auto_publish"])
        self.assertTrue(any("observation date" in issue for issue in out["issues"]))
        lineups["teams"]["MTL"]["special_teams_evidence"]["observed_date"] = "2026-11-16"
        out = audit(source(), slate(lineups=lineups, coaches=coaches()),
                    rosters(), {"teams": {"MTL": {"status": "official_verified"},
                                          "NYR": {"status": "official_verified"}}},
                    schedule_audit())
        self.assertFalse(out["ready_for_auto_publish"])

    def test_reported_acting_coach_does_not_confirm_game_day_bench(self):
        coach_data=copy.deepcopy(coaches())
        coach_data["teams"]["MTL"]["role_status"]="acting_reported"
        coach_data["teams"]["MTL"]["game_day_bench_status"]="unconfirmed"
        official={"teams":{"MTL":{"status":"official_verified"},
                           "NYR":{"status":"official_verified"}}}
        report=audit(source(), slate(lineups=profiles(),coaches=coach_data),
                     rosters(), official, schedule_audit())
        self.assertFalse(report["ready_for_auto_publish"])
        self.assertTrue(any("game-day bench unconfirmed" in issue for issue in report["issues"]))
        self.assertTrue(report["coaching_profiles_present"])

    def test_expired_individual_coach_review_blocks_publication(self):
        coach = copy.deepcopy(coaches())
        coach["teams"]["MTL"]["reviewed_on"] = "2026-11-01"
        out = audit(source(), slate(lineups=profiles(), coaches=coach),
                    rosters(), {"teams": {"MTL": {"status": "official_verified"},
                                          "NYR": {"status": "official_verified"}}},
                    schedule_audit())
        self.assertFalse(out["ready_for_auto_publish"])
        self.assertTrue(any("expired individual review" in issue for issue in out["issues"]))

    def test_missing_unit_source_or_wrong_size_blocks_release(self):
        lineup=profiles()
        lineup["teams"]["MTL"]["special_teams"][0]=["A","B"]
        result=audit(source(),slate(lineups=lineup,coaches=coaches()),rosters())
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertTrue(any("PP1/PP2/PK1/PK2" in x for x in result["issues"]))
        lineup=profiles()
        lineup["teams"]["MTL"]["special_teams_evidence"]["source_url"]=""
        result=audit(source(),slate(lineups=lineup,coaches=coaches()),rosters())
        self.assertFalse(result["ready_for_auto_publish"])

    def test_stale_coaching_or_missing_source_blocks_release(self):
        coach_data=coaches()
        coach_data["as_of"]="2026-11-15"
        result=audit(source(),slate(lineups=profiles(),coaches=coach_data),rosters())
        self.assertFalse(result["ready_for_auto_publish"])
        coach_data=coaches()
        coach_data["teams"]["MTL"]["url"]=""
        result=audit(source(),slate(lineups=profiles(),coaches=coach_data),rosters())
        self.assertFalse(result["ready_for_auto_publish"])

    def test_no_roster_does_not_claim_verified(self):
        result = audit(source(), slate(lineups=profiles(),
                     coaches={"teams": {"MTL": {"name": "A"}, "NYR": {"name": "B"}}}))
        self.assertFalse(result["ready_for_auto_publish"])
        self.assertEqual(result["teams"]["MTL"]["player_coverage"], "unverified")


if __name__ == "__main__":
    unittest.main()
