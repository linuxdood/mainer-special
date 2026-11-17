"""Offline official NHL skater history enrichment regressions."""
import unittest

from src.official_player_history import completed_games, enrich


def fixture_payloads(bad_game=None):
    feeds = {}
    games = []
    for i in range(1, 11):
        gid = 2026990000 + i
        day = f"2026-11-{i:02d}"
        games.append({
            "id": gid, "gameType": 2, "gameState": "OFF", "gameDate": day,
            "awayTeam": {"abbrev": "MTL"}, "homeTeam": {"abbrev": "NYR"},
        })
        mtl = [
            {"playerId": 9000 + n, "name": {"default": f"Sample Montreal {n}"},
             "sog": 2 if n == 0 else 0, "blockedShots": 1,
             "goals": 1 if n == 0 else 0, "assists": 0}
            for n in range(18)
        ]
        nyr = [
            {"playerId": 8000 + n, "name": {"default": f"Sample Ranger {n}"},
             "sog": 0, "blockedShots": 1, "goals": 0, "assists": 0}
            for n in range(18)
        ]
        if bad_game == gid:
            mtl[0]["sog"] = 3
        feeds[f"https://api-web.nhle.com/v1/gamecenter/{gid}/boxscore"] = {
            "id": gid, "gameType": 2, "gameState": "OFF", "gameDate": day,
            "awayTeam": {"abbrev": "MTL", "sog": 2},
            "homeTeam": {"abbrev": "NYR", "sog": 0},
            "playerByGameStats": {
                "awayTeam": {"forwards": mtl[:12], "defense": mtl[12:]},
                "homeTeam": {"forwards": nyr[:12], "defense": nyr[12:]},
            }
        }
    for code in ("MTL", "NYR"):
        feeds[f"https://api-web.nhle.com/v1/club-schedule-season/{code}/20262027"] = {"games": games}
    return feeds


class OfficialHistoryTests(unittest.TestCase):
    def test_only_completed_pregame_dates_selected(self):
        feed = {"games": fixture_payloads()[
            "https://api-web.nhle.com/v1/club-schedule-season/MTL/20262027"
        ]["games"] + [{"id": 123456, "gameType": 2, "gameState": "FUT",
                       "gameDate": "2026-11-16",
                       "awayTeam": {"abbrev": "MTL"}}]}
        games = completed_games(feed, "MTL", "2026-11-16")
        self.assertEqual(len(games), 10)
        self.assertNotIn(123456, [x["id"] for x in games])

    def test_verified_official_records_fill_empty_montreal_provider(self):
        feeds = fixture_payloads()
        snapshot = {"season": "2026-27", "as_of": "2026-11-16", "players": []}
        slate = {"slate_date_eastern": "2026-11-16",
                 "games": [{"game": {"away": "MTL", "home": "NYR"}}]}
        result, audit = enrich(snapshot, slate, getter=feeds.__getitem__)
        self.assertEqual(audit["teams"]["MTL"]["status"], "official_verified")
        self.assertEqual(audit["teams"]["NYR"]["status"], "official_verified")
        montreal = [p for p in result["players"] if p["latest_team"] == "MTL"]
        self.assertEqual(len(montreal), 18)
        best = next(p for p in montreal if p["player"] == "Sample Montreal 0")
        self.assertEqual(best["l10"]["sog2"]["hits"], 10)
        self.assertEqual(best["l5"]["sog2"]["hits"], 5)
        self.assertTrue(best["source_player_id"].startswith("nhl:"))

    def test_old_unverified_boxscore_is_excluded_if_latest_ten_complete(self):
        feeds = fixture_payloads(bad_game=2026990001)
        result, audit = enrich(
            {"season": "2026-27", "players": []},
            {"slate_date_eastern": "2026-11-16",
             "games": [{"game": {"away": "MTL", "home": "NYR"}}]},
            getter=feeds.__getitem__,
        )
        # In this ten-game fixture the bad game IS in the mandatory latest 10,
        # so it must still block, even though the other nine reconcile.
        self.assertEqual(audit["teams"]["MTL"]["status"], "incomplete")

    def test_official_roster_id_resolves_abbreviated_name_and_excludes_inactive(self):
        feeds=fixture_payloads()
        first=feeds["https://api-web.nhle.com/v1/gamecenter/2026990001/boxscore"]
        # NHL gamecenter name can abbreviate while roster has verified full name.
        for i in range(1,11):
            for p in feeds[f"https://api-web.nhle.com/v1/gamecenter/{2026990000+i}/boxscore"]["playerByGameStats"]["awayTeam"]["forwards"]:
                if p["playerId"]==9000:
                    p["name"]["default"]="S. Montreal0"
        roster={"MTL":{"forwards":[
            {"id":9000,"firstName":{"default":"Sample"},"lastName":{"default":"Montreal 0"}},
            *[{"id":9000+j,"firstName":{"default":"Sample"},"lastName":{"default":f"Montreal {j}"}} for j in range(1,18)]
        ]},"NYR":{"forwards":[
            {"id":8000+j,"firstName":{"default":"Sample"},"lastName":{"default":f"Ranger {j}"}} for j in range(18)
        ]}}
        result,audit=enrich({"season":"2026-27","players":[]},
            {"slate_date_eastern":"2026-11-16","games":[{"game":{"away":"MTL","home":"NYR"}}]},
            getter=feeds.__getitem__,rosters=roster)
        mtl=[p for p in result["players"] if p["latest_team"]=="MTL" and p["l10"]]
        self.assertEqual(next(p for p in mtl if p["source_player_id"]=="nhl:9000")["player"],"Sample Montreal 0")
        self.assertEqual(audit["teams"]["MTL"]["status"],"official_verified")

    def test_mismatched_boxscore_does_not_overwrite_provider(self):
        feeds = fixture_payloads(bad_game=2026990005)
        old = {"latest_team": "MTL", "player": "Trusted historical sample",
               "source_player_id": "abc", "l10": {"sog2": {"hits": 9}}}
        result, audit = enrich({"season": "2026-27", "players": [old]},
                               {"slate_date_eastern": "2026-11-16",
                                "games": [{"game": {"away": "MTL", "home": "NYR"}}]},
                               getter=feeds.__getitem__)
        self.assertEqual(audit["teams"]["MTL"]["status"], "incomplete")
        self.assertIn(old, result["players"])


if __name__ == "__main__":
    unittest.main()
