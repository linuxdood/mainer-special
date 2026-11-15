import unittest
from src.collect import discover, parse_skaters, player_windows, parse_team_games, team_window

class CollectorTests(unittest.TestCase):
    def test_discovery_selects_newest_actual_release(self):
        entries=[{"name":"NHL_skaters_game_log_2026-27_as_of_2026-11-14.csv","sha":"a","download_url":"https://example.com/old"},
                 {"name":"NHL_skaters_game_log_2026-27_as_of_2026-11-15.csv","sha":"b","download_url":"https://example.com/new"}]
        self.assertEqual(discover(entries,"NHL_skaters","2026-27")["url"],"https://example.com/new")

    def test_points_and_l10(self):
        rows=[{"Date":f"2026-11-{i:02d}","Player":"Demo Player","ID":"1","Team":"TB","Opp":"DET","Season":"2026-27",
               "Assists":"1" if i%2 else "0", "Blocked Shots":"2","Goals":"0","Shots":"3","Pos":"D"} for i in range(1,11)]
        parsed=parse_skaters(rows,"2026-27","2026-11-15")
        self.assertEqual(parsed[0]["team"],"TBL")
        player=player_windows(parsed)[0]
        self.assertEqual(player["l10"]["sog2"]["hits"],10)
        self.assertEqual(player["l10"]["points1"]["hits"],5)
        self.assertEqual(player["l10"]["assists1"]["hits"],5)

    def test_duplicate_rejected(self):
        r={"Date":"2026-11-14","Player":"Demo Player","ID":"1","Team":"TB","Opp":"DET","Season":"2026-27",
           "Assists":"1","Blocked Shots":"1","Goals":"0","Shots":"3"}
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            parse_skaters([r,r],"2026-27","2026-11-15")

    def test_incomplete_l10_is_null(self):
        r={"Date":"2026-11-14","Player":"Demo Player","ID":"1","Team":"TB","Opp":"DET","Season":"2026-27",
           "Assists":"1","Blocked Shots":"1","Goals":"0","Shots":"3"}
        self.assertIsNone(player_windows(parse_skaters([r],"2026-27","2026-11-15"))[0]["l10"])

    def test_5v5_rate_is_time_weighted_and_rejects_missing(self):
        rows=[]
        for i in range(1,11):
            rows.append({"gameId":str(i),"gameDate":f"202611{i:02d}","season":"2026",
                         "situation":"5on5","position":"Team Level","iceTime":"3000",
                         "xGoalsFor":"2","xGoalsAgainst":"1",
                         "shotAttemptsFor":"40","shotAttemptsAgainst":"30",
                         "unblockedShotAttemptsFor":"30","unblockedShotAttemptsAgainst":"20",
                         "highDangerShotsFor":"5","highDangerShotsAgainst":"3",
                         "xGoalsPercentage":"0.667","corsiPercentage":"0.571","fenwickPercentage":"0.6"})
        games=parse_team_games(rows,"ANA","2026","2026-11-15")
        l10=team_window(games,10)
        self.assertEqual(l10["xgf60"],2.4)
        self.assertEqual(l10["xg_share"],round(2/3,4))
        self.assertEqual(l10["games"],10)
        self.assertIsNone(team_window(games[:4],5))

    def test_player_style_icetime_alias(self):
        row={"gameId":"2026020010","gameDate":"20261014","season":"2026",
             "situation":"5on5","position":"Team Level","icetime":"3000",
             "xGoalsFor":"2","xGoalsAgainst":"1",
             "shotAttemptsFor":"40","shotAttemptsAgainst":"30",
             "unblockedShotAttemptsFor":"30","unblockedShotAttemptsAgainst":"20",
             "highDangerShotsFor":"5","highDangerShotsAgainst":"3"}
        games=parse_team_games([row],"ANA","2026","2026-11-15")
        self.assertEqual(games[0]["seconds"],3000.0)

if __name__ == "__main__":
    unittest.main()
