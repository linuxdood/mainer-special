"""Offline, deterministic NHL scoreboard reconciliation regressions."""
import unittest
from datetime import datetime, timezone

from src.official_slate_verify import reconcile


DAY = "2026-11-17"
CHECKED = datetime(2026, 11, 17, 12, tzinfo=timezone.utc)


def official(games=None):
    if games is None:
        games = [
            {"id": 2026020301, "gameType": 2, "gameState": "FUT",
             "startTimeUTC": "2026-11-17T23:00:00Z",
             "awayTeam": {"abbrev": "MTL"}, "homeTeam": {"abbrev": "NYR"}},
            {"id": 2026020302, "gameType": 2, "gameState": "FUT",
             "startTimeUTC": "2026-11-18T01:00:00Z",
             "awayTeam": {"abbrev": "VAN"}, "homeTeam": {"abbrev": "SEA"}},
        ]
    return {"games": games}


def slate():
    return {"slate_date_eastern": DAY, "games_upcoming": 2, "games": [
        {"game": {"id": "2026020301", "away": "MTL", "home": "NYR",
                  "game_state": "FUT", "start_utc": "2026-11-17T23:00:00+00:00"}},
        {"game": {"id": "2026020302", "away": "VAN", "home": "SEA",
                  "game_state": "FUT", "start_utc": "2026-11-18T01:00:00+00:00"}},
    ]}


class OfficialScheduleTests(unittest.TestCase):
    def test_complete_independent_scoreboard_passes(self):
        report = reconcile(slate(), official(), CHECKED)
        self.assertEqual(report["status"], "verified")
        self.assertEqual(report["official_game_count"], 2)
        self.assertTrue(all(x["verified"] for x in report["games"]))

    def test_missing_official_matchup_fails_closed(self):
        games = slate()
        games["games"].pop()
        games["games_upcoming"] = 1
        report = reconcile(games, official(), CHECKED)
        self.assertEqual(report["status"], "incomplete")
        self.assertTrue(any("missing from generated slate" in x for x in report["issues"]))

    def test_wrong_opponent_and_time_are_detected(self):
        games = slate()
        games["games"][0]["game"]["home"] = "BOS"
        games["games"][1]["game"]["start_utc"] = "2026-11-18T02:00:00Z"
        report = reconcile(games, official(), CHECKED)
        self.assertFalse(report["verified"])
        self.assertTrue(any("home team" in x for x in report["issues"]))
        self.assertTrue(any("scheduled UTC start" in x for x in report["issues"]))

    def test_started_game_cannot_be_passed_as_full_pregame_slate(self):
        games = official()
        games["games"][0]["gameState"] = "LIVE"
        report = reconcile(slate(), games, CHECKED)
        self.assertFalse(report["verified"])
        self.assertTrue(any("no longer safely pregame" in x for x in report["issues"]))

    def test_no_game_day_explicitly_recognized_but_not_publishable(self):
        games = {"slate_date_eastern": DAY, "games_upcoming": 0, "games": []}
        report = reconcile(games, official([]), CHECKED)
        self.assertEqual(report["status"], "verified_empty")
        self.assertFalse(report["verified"])
        self.assertFalse(report["issues"])

    def test_missing_official_games_array_is_source_error(self):
        with self.assertRaises(ValueError):
            reconcile(slate(), {}, CHECKED)

    def test_utc_to_eastern_midnight_boundary(self):
        games = official([{"id": 2026020303, "gameType": 2, "gameState": "FUT",
                           "startTimeUTC": "2026-11-18T04:30:00Z",
                           "awayTeam": {"abbrev": "EDM"}, "homeTeam": {"abbrev": "CGY"}}])
        same_day = {"slate_date_eastern": DAY, "games_upcoming": 1, "games": [
            {"game": {"id": "2026020303", "away": "EDM", "home": "CGY",
                      "start_utc": "2026-11-18T04:30:00Z", "game_state": "FUT"}}]}
        self.assertTrue(reconcile(same_day, games, CHECKED)["verified"])


if __name__ == "__main__":
    unittest.main()
