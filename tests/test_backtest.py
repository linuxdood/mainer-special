import json
import tempfile
import unittest
from pathlib import Path
from src.backtest import freeze, report, resolve_candidate, skater_index

def feed():
    return {
      "schema_version":"mainer-matchups-v1",
      "slate_date_eastern":"2026-11-15",
      "generated_at_utc":"2026-11-15T17:00:00+00:00",
      "data_snapshot_as_of":"2026-11-15",
      "slate_shortlist_method":"Observed historical evidence",
      "games":[{"game":{"id":"2026020311","away":"EDM","home":"PHI",
                        "start_utc":"2026-11-16T00:00:00+00:00","game_state":"FUT"},
                "data_status":"ready"}],
      "slate_shortlist":[{"game_id":"2026020311","away":"EDM","home":"PHI",
                            "team":"EDM","player":"Example Skater","source_player_id":"100",
                            "market":"sog2","l10_hits":8,"l10_games":10,"l5_hits":4,
                            "l5_games":5,"evidence_tier":"aligned","momentum":"rising",
                            "opponent_percentile":66.7}]}

def result_row(shots=3):
    return {"Season":"2026-27","Date":"2026-11-15","Player":"Example Skater",
            "ID":"100","Team":"EDM","Opp":"PHI","Shots":str(shots),
            "Blocked Shots":"1","Goals":"0","Assists":"0"}

class ProspectiveBacktestTests(unittest.TestCase):
    def test_freeze_immutable_first_observation(self):
        with tempfile.TemporaryDirectory() as root:
            first=feed()
            path,created=freeze(first,Path(root))
            self.assertTrue(created)
            frozen=json.loads(path.read_text())
            first["slate_shortlist"][0]["l10_hits"]=10
            _,created_again=freeze(first,Path(root))
            self.assertFalse(created_again)
            self.assertEqual(json.loads(path.read_text()),frozen)
            self.assertEqual(frozen["candidates"][0]["l10_hits"],8)

    def test_reject_post_start_capture(self):
        with tempfile.TemporaryDirectory() as root:
            updated=feed()
            updated["generated_at_utc"]="2026-11-16T01:00:00+00:00"
            self.assertEqual(freeze(updated,Path(root)),(None,False))

    def test_verified_hit_and_miss_and_unknown_player(self):
        cand=feed()["slate_shortlist"][0]
        cand["game_id"]="2026020311"
        cand["player"]="Example Skater"
        indexed=skater_index([result_row(shots=3)],"2026-27")
        hit=resolve_candidate(cand,"2026-11-15",indexed,{"2026020311"},"2026-11-16")
        self.assertEqual(hit["status"],"hit")
        self.assertEqual(hit["actual"],3)
        miss=resolve_candidate(cand,"2026-11-15",skater_index([result_row(shots=1)],"2026-27"),
                               {"2026020311"},"2026-11-16")
        self.assertEqual(miss["status"],"miss")
        unknown=resolve_candidate(cand,"2026-11-15",{} ,{"2026020311"},"2026-11-16")
        self.assertEqual(unknown["status"],"unverified")
        self.assertIsNone(unknown["hit"])

    def test_no_outcome_without_confirmed_final_and_no_same_day_lookahead(self):
        cand=feed()["slate_shortlist"][0]
        rows=skater_index([result_row()],"2026-27")
        self.assertEqual(resolve_candidate(cand,"2026-11-15",rows,set(),"2026-11-16")["status"],"pending")
        self.assertEqual(resolve_candidate(cand,"2026-11-15",rows,{"2026020311"},"2026-11-15")["status"],"pending")

    def test_denominator_excludes_unverified(self):
        cand=feed()["slate_shortlist"][0]
        archive={"schema_version":"mainer-pregame-v1",
                 "slate_date_eastern":"2026-11-15",
                 "candidates":[cand,{**cand,"source_player_id":"404","market":"blocks2"}]}
        r=report([archive],[result_row()],{"2026020311"},"2026-11-16")
        self.assertEqual(r["summary"]["screened"],2)
        self.assertEqual(r["summary"]["resolved"],1)
        self.assertEqual(r["summary"]["hits"],1)
        self.assertEqual(r["summary"]["unverified"],1)
        self.assertEqual(r["summary"]["observed_hit_rate"],1)

if __name__=="__main__":
    unittest.main()
