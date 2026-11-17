"""Official event-state samples must never be mistaken for full PP units."""
import json
import unittest

from src.official_manpower_events import (
    clock_seconds, event_manpower, intersection, investigate_game, add_event_diagnostics,
    official_game_skaters, assign_sample_teams,
)

GAME = 2026020291


def play(second="02:05", code="1541", period=1):
    return {"timeInPeriod": second, "situationCode": code,
            "periodDescriptor": {"number": period}}


def boxscore(game=GAME):
    def skaters(offset):
        return [{"playerId": offset + i, "name": {"default": f"Player {i}"}} for i in range(18)]
    return {"id": game, "awayTeam": {"abbrev": "ANA"},
            "homeTeam": {"abbrev": "BOS"},
            "playerByGameStats": {
                "awayTeam": {"forwards": skaters(8470000)[:12],
                             "defense": skaters(8470000)[12:],
                             "goalies": [{"playerId": 8490001}]},
                "homeTeam": {"forwards": skaters(8480000)[:12],
                             "defense": skaters(8480000)[12:],
                             "goalies": [{"playerId": 8490002}]}}}


class EventManpowerTests(unittest.TestCase):
    def test_only_valid_regulation_manpower_snapshots_accepted(self):
        result = event_manpower({"id": GAME, "plays": [
            play(), play("03:00", "1551"), play("04:00", "1451"),
            play("02:05", "1541")]}, GAME)
        self.assertEqual(len(result["manpower_events"]), 2)
        self.assertEqual([e["situation"] for e in result["manpower_events"]],
                         ["1541", "1451"])
        self.assertFalse(result["full_manpower_intervals_verified"])

    def test_mismatched_game_and_bad_clocks_fail(self):
        with self.assertRaisesRegex(ValueError, "game ID"):
            event_manpower({"id": 1, "plays": [play()]}, GAME)
        with self.assertRaises(ValueError):
            clock_seconds("20:10")
        report = event_manpower({"id": GAME, "plays": [play("99:00")]}, GAME)
        self.assertEqual(report["invalid_events"], 1)
        self.assertEqual(report["event_state_status"], "unavailable")

    def test_sampled_shifts_remain_unverified_as_units(self):
        events = event_manpower({"id": GAME, "plays": [play()]}, GAME)
        shifts = {"status": "available", "rows": [
            {"period": 1, "startTime": "01:55", "endTime": "02:20", "playerId": 8470001},
            {"period": 1, "startTime": "02:06", "endTime": "02:20", "playerId": 8470002},
        ]}
        result = intersection(events, shifts)
        self.assertEqual(result["status"], "sampled")
        self.assertEqual(result["samples"][0]["active_player_ids"], [8470001])
        self.assertFalse(result["units_verified"])
        shifts["rows"][0]["endTime"] = "01:00"
        partial = intersection(events, shifts)
        self.assertEqual(partial["status"], "sampled_partial")
        self.assertEqual(partial["invalid_shift_rows"], 1)
        self.assertEqual(partial["samples"][0]["active_player_ids"], [])
        self.assertFalse(partial["units_verified"])

    def test_fetch_and_cache_do_not_change_readiness(self):
        shift_url = "https://api.nhle.com/stats/rest/en/shiftcharts"
        def fetch(url):
            if url.startswith(shift_url):
                return json.dumps({"data": [{"id": 1, "gameId": GAME,
                    "playerId": 8470001, "period": 1,
                    "startTime": "01:00", "endTime": "03:00"}]}).encode()
            if url.endswith("/boxscore"):
                return json.dumps(boxscore()).encode()
            return json.dumps({"id": GAME, "plays": [play()]}).encode()
        result = investigate_game(GAME, fetch)
        self.assertEqual(result["overlap_status"], "sampled")
        self.assertEqual(result["sampled_events"], 1)
        self.assertFalse(result["units_verified"])
        report = {"teams": {"ANA": {"blockers": ["verified_observed_pp_pk_missing"]},
                            "BOS": {"blockers": ["verified_observed_pp_pk_missing"]}},
                  "teams_with_source_evidence": 0, "publication_ready": False}
        updated = add_event_diagnostics(report, {
            "ANA": {"last_game_id": GAME}, "BOS": {"last_game_id": GAME}}, fetch)
        self.assertEqual(updated["official_manpower_games_checked"], 1)
        self.assertEqual(updated["teams_with_source_evidence"], 0)
        self.assertFalse(updated["publication_ready"])

    def test_real_previous_game_ids_map_away_and_home_without_guessing(self):
        official = official_game_skaters(boxscore(), GAME)
        sample = {"status": "sampled",
                  "samples": [{"period": 1, "second": 125,
                               "situation": "1541",
                               "active_player_ids": [8470001, 8480001, 8480002]}]}
        out = assign_sample_teams(sample, official)
        self.assertEqual(out["status"], "incomplete_samples")
        self.assertEqual(out["samples"][0]["away_team"], "ANA")
        self.assertEqual(out["samples"][0]["away_player_ids"], [8470001])
        self.assertEqual(out["samples"][0]["home_player_ids"], [8480001, 8480002])
        self.assertEqual(out["exact_count_samples"], 0)
        self.assertEqual(out["count_patterns"], {"1-2-goalies0+0-unknown0": 1})
        self.assertFalse(out["units_verified"])

    def test_sample_count_exact_is_not_a_unit_confirmation(self):
        official = official_game_skaters(boxscore(), GAME)
        sample = {"status": "sampled", "samples": [{
            "period": 1, "second": 100, "situation": "1541",
            "active_player_ids": list(range(8470000, 8470005)) +
                                 list(range(8480000, 8480004)) +
                                 [8490001, 8490002]}]}
        out = assign_sample_teams(sample, official)
        self.assertEqual(out["exact_count_samples"], 1)
        self.assertEqual(out["samples"][0]["away_goalie_ids"], [8490001])
        self.assertEqual(out["samples"][0]["home_goalie_ids"], [8490002])
        self.assertEqual(out["status"], "team_mapped_sampled")
        self.assertFalse(out["units_verified"])

    def test_bad_game_id_and_duplicate_player_identity_fail_closed(self):
        with self.assertRaisesRegex(ValueError, "game ID"):
            official_game_skaters(boxscore(GAME + 1), GAME)
        duplicate = boxscore()
        duplicate["playerByGameStats"]["homeTeam"]["forwards"][0]["playerId"] = 8470000
        with self.assertRaisesRegex(ValueError, "duplicate"):
            official_game_skaters(duplicate, GAME)

    def test_unknown_shift_player_is_not_assigned_by_surname(self):
        official = official_game_skaters(boxscore(), GAME)
        out = assign_sample_teams({"status": "sampled", "samples": [{
            "period": 1, "second": 10, "situation": "1451",
            "active_player_ids": [9999999]}]}, official)
        self.assertEqual(out["samples"][0]["unresolved_player_ids"], [9999999])
        self.assertEqual(out["exact_count_samples"], 0)

    def test_missing_data_fail_closed(self):
        result = investigate_game(GAME, lambda url: b"{}")
        self.assertEqual(result["status"], "source_error")
        self.assertFalse(result["units_verified"])


if __name__ == "__main__":
    unittest.main()
