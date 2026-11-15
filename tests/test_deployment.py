import json
import unittest
from src.deployment import abbreviated_key, toi_minutes, boxscore_team_rows, summarize_usage, gather

def box(gid):
    return {"id":int(gid),"gameState":"OFF",
            "awayTeam":{"abbrev":"EDM"},"homeTeam":{"abbrev":"PHI"},
            "playerByGameStats":{
                "awayTeam":{"forwards":[{"playerId":8478402,"name":{"default":"C. McDavid"},"toi":"22:30","shifts":25}],
                            "defense":[]},
                "homeTeam":{"forwards":[{"playerId":8479000,"name":{"default":"T. Konecny"},"toi":"20:15","shifts":22}],
                            "defense":[]}}}

class OfficialDeploymentTests(unittest.TestCase):
    def test_player_match_and_valid_toi(self):
        self.assertEqual(abbreviated_key("Connor McDavid"),"c:mcdavid")
        self.assertEqual(abbreviated_key("C. McDavid"),"c:mcdavid")
        self.assertEqual(toi_minutes("22:30"),22.5)
        self.assertIsNone(toi_minutes("30:70"))
        self.assertEqual(boxscore_team_rows(box("2026020300"),"EDM")["c:mcdavid"]["minutes"],22.5)

    def test_no_fake_complete_window_and_delta(self):
        ids=[str(i) for i in range(10)]
        rows=[{"game_id":x,"minutes":14+i,"shifts":20+i} for i,x in enumerate(ids) if i!=2]
        summary=summarize_usage(rows,ids)
        self.assertEqual(summary["games_available"],9)
        self.assertEqual(summary["recent_5_team_games_appearances"],5)
        self.assertEqual(summary["prior_5_team_games_appearances"],4)
        self.assertAlmostEqual(summary["toi_recent_change_min"],5.25,places=2)
        few=summarize_usage(rows[:2],ids)
        self.assertIsNone(few["toi_recent_change_min"])

    def test_gather_only_unambiguous_team_matches(self):
        ids=[str(2026020300+i) for i in range(10)]
        snapshot={"players":[{"player":"Connor McDavid","latest_team":"EDM","source_player_id":"4725"}],
                  "teams":{"EDM":{"l10":{"game_ids":ids}}}}
        def fetch_fixture(url):
            return json.dumps(box(url.split("/")[-2])).encode()
        result=gather(snapshot,[{"away":"EDM","home":"PHI"}],download=fetch_fixture,pause=0)
        self.assertEqual(result["audit"]["games_downloaded"],10)
        usage=result["players"]["EDM:4725"]
        self.assertEqual(usage["games_available"],10)
        self.assertEqual(usage["avg_toi_last5_team_games_min"],22.5)

    def test_duplicate_short_name_rejected(self):
        payload=box("2026020300")
        payload["playerByGameStats"]["awayTeam"]["defense"].append(
            {"playerId":999,"name":{"default":"C. McDavid"},"toi":"10:00","shifts":12})
        self.assertIsNone(boxscore_team_rows(payload,"EDM")["c:mcdavid"])
if __name__=="__main__":
    unittest.main()
