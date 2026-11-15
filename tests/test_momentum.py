import unittest
from src.momentum import shots_change, classify_momentum

def player(recent=3,earlier=2):
    return {"recent_games":[{"shots":earlier} for _ in range(5)]+
                           [{"shots":recent} for _ in range(5)]}

class MomentumTests(unittest.TestCase):
    def test_shot_volume_recent_vs_previous_five(self):
        self.assertEqual(shots_change(player(4,2)),2.0)
        self.assertIsNone(shots_change({"recent_games":[{"shots":2}]}))

    def test_rising_requires_two_signals_without_opposition(self):
        info=classify_momentum(player(4,2),{"toi_recent_change_min":2.0,
                                            "pp_5v4_recent_change_min":0.6})
        self.assertEqual(info["level"],"rising")
        self.assertEqual(info["observed_metrics"],3)
        self.assertEqual(info["changes"]["shots"],2.0)

    def test_declining_and_stable(self):
        falling=classify_momentum(player(1,3),{"toi_recent_change_min":-2.0,
                                               "pp_5v4_recent_change_min":-0.6})
        self.assertEqual(falling["level"],"declining")
        steady=classify_momentum(player(3,3),{"toi_recent_change_min":0.2,
                                              "pp_5v4_recent_change_min":0.1})
        self.assertEqual(steady["level"],"stable")

    def test_conflicting_and_incomplete_not_false_rising(self):
        mixed=classify_momentum(player(5,2),{"toi_recent_change_min":-2.0,
                                             "pp_5v4_recent_change_min":None})
        self.assertEqual(mixed["level"],"mixed")
        missing=classify_momentum({"recent_games":[]},{"toi_recent_change_min":2.0})
        self.assertEqual(missing["level"],"unavailable")
        self.assertEqual(missing["observed_metrics"],1)

    def test_missing_player_records_not_assumed_zero(self):
        x=classify_momentum({"recent_games":[]},None)
        self.assertEqual(x["level"],"unavailable")
        self.assertEqual(x["changes"]["pp_toi"],None)

if __name__=="__main__":
    unittest.main()
