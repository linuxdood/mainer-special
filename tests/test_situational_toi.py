import unittest
from src.situational_toi import parse_team_skater_toi, attach_split, gather_situational

def records(gid="2026020100",pp=120,es=900):
    return [
      {"playerId":"8478402","gameId":gid,"playerTeam":"EDM","situation":"5on5","icetime":str(es)},
      {"playerId":"8478402","gameId":gid,"playerTeam":"EDM","situation":"5on4","icetime":str(pp)},
      {"playerId":"8478402","gameId":gid,"playerTeam":"EDM","situation":"all","icetime":"1400"},
    ]

class SituationTests(unittest.TestCase):
    def test_parse_both_strengths_by_exact_id(self):
        x=parse_team_skater_toi(records(),"EDM",{"2026020100"})
        self.assertEqual(x[("2026020100","8478402")]["even_strength_5v5"],900)
        self.assertEqual(x[("2026020100","8478402")]["power_play_5v4"],120)

    def test_duplicate_rejected(self):
        with self.assertRaisesRegex(ValueError,"Duplicate"):
            parse_team_skater_toi(records()+records()[:1],"EDM",{"2026020100"})

    def test_partial_coverage_is_unavailable_not_zero(self):
        usage={"_appearances":[{"game_id":"2026020100","nhl_player_id":8478402}]}
        x=attach_split(usage,"EDM",parse_team_skater_toi(records(),"EDM",{"2026020100"}),
                       [str(2026020095+i) for i in range(10)])
        self.assertIsNone(x["avg_pp_5v4_toi_last5_min"])

    def test_full_three_game_coverage(self):
        ids=[str(2026020100+i) for i in range(10)]
        rows=sum((records(g) for g in ids),[])
        usage={"_appearances":[{"game_id":g,"nhl_player_id":8478402} for g in ids]}
        split=attach_split(usage,"EDM",parse_team_skater_toi(rows,"EDM",set(ids)),ids)
        self.assertEqual(split["situational_recent_appearances"],5)
        self.assertEqual(split["avg_5v5_toi_last5_min"],15.0)
        self.assertEqual(split["avg_pp_5v4_toi_last5_min"],2.0)

if __name__=="__main__":
    unittest.main()
