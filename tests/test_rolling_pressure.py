"""Strict-source tests for rolling official NHL all-situations pressure."""
import unittest
from src.rolling_pressure import schedule_last10, verified_game_boxscore, strict_window, build

def box(game_id, day, shots_away=2, shots_home=1):
    def roster(n, shots):
        return [{"sog": shots if i == 0 else 0, "blockedShots": 1, "goals": 0}
                for i in range(n)]
    return {"id": game_id, "gameType": 2, "gameState": "OFF", "gameDate": day,
            "awayTeam": {"abbrev": "EDM", "sog": shots_away},
            "homeTeam": {"abbrev": "PHI", "sog": shots_home},
            "playerByGameStats": {
                "awayTeam": {"forwards": roster(12, shots_away), "defense": roster(6, 0)},
                "homeTeam": {"forwards": roster(12, shots_home), "defense": roster(6, 0)}}}

def fixture():
    games = [{"id": 2026020000 + i, "gameType": 2, "gameState": "OFF",
              "gameDate": f"2026-11-{i:02d}",
              "awayTeam": {"abbrev": "EDM"}, "homeTeam": {"abbrev": "PHI"}}
             for i in range(1, 11)]
    boxes = {g["id"]: verified_game_boxscore(box(g["id"], g["gameDate"]), g["id"]) for g in games}
    return {"games": games}, boxes

class RollingPressureTests(unittest.TestCase):
    def test_exact_strict_windows(self):
        schedule, boxes = fixture()
        rows = schedule_last10(schedule, "EDM", "2026-11-15")
        self.assertEqual(len(rows), 10)
        values = strict_window(rows, boxes, "EDM", 10)
        self.assertTrue(values["complete"])
        self.assertEqual(values["metrics"]["shots_for"], 2)
        self.assertEqual(values["metrics"]["shots_against"], 1)
        self.assertEqual(values["metrics"]["blocks_for"], 18)
        self.assertEqual(values["metrics"]["blocks_against"], 18)
        self.assertEqual(strict_window(rows, boxes, "EDM", 5)["metrics"]["shots_for"], 2)

    def test_no_replacement_or_fabricated_zero(self):
        schedule, boxes = fixture()
        rows = schedule_last10(schedule, "EDM", "2026-11-15")
        del boxes[rows[-1]["id"]]
        self.assertIsNone(strict_window(rows, boxes, "EDM", 5)["metrics"])
        self.assertIsNone(strict_window(rows, boxes, "EDM", 10)["metrics"])
        self.assertEqual(strict_window(rows, boxes, "EDM", 5)["covered"], 4)

    def test_fail_closed_for_boxscore_disagreement(self):
        r = box(2026020001, "2026-11-01")
        r["awayTeam"]["sog"] += 1
        self.assertIsNone(verified_game_boxscore(r, 2026020001))
        r = box(2026020001, "2026-11-01")
        del r["playerByGameStats"]["awayTeam"]["forwards"][0]["blockedShots"]
        self.assertIsNone(verified_game_boxscore(r, 2026020001))

    def test_schedule_dates_and_game_state(self):
        schedule, _ = fixture()
        schedule["games"] += [{"id": 2026020121,"gameType": 2, "gameState": "FUT",
                               "gameDate": "2026-11-14", "awayTeam": {"abbrev": "EDM"},
                               "homeTeam": {"abbrev": "PHI"}}]
        self.assertEqual(len(schedule_last10(schedule, "EDM", "2026-11-15")), 10)
        self.assertEqual(len(schedule_last10(schedule, "EDM", "2026-11-05")), 4)

    def test_official_sources_and_season_id(self):
        schedule, boxes = fixture()
        called = []
        def get(url):
            called.append(url)
            if "/club-schedule-season/" in url:
                return schedule
            game_id = int(url.split("/")[-2])
            return box(game_id, f"2026-11-{game_id-2026020000:02d}")
        out = build(["EDM"], "2026", "2026-11-15", get)
        self.assertTrue(any("/EDM/20262027" in url for url in called))
        self.assertEqual(out["teams"]["EDM"]["l10"]["metrics"]["shots_for"], 2)
        self.assertEqual(out["audit"]["boxscores_verified"], 10)

if __name__ == "__main__":
    unittest.main()
