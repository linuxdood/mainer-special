"""Offline tests for verified static briefing transport."""
import unittest
from datetime import datetime, timedelta, timezone
from src.briefing_feed import build_payload


def fixture():
    now=datetime.now(timezone.utc).replace(microsecond=0)
    start=now+timedelta(hours=6)
    day="2026-11-17"
    slate={
        "schema_version":"mainer-matchups-v1",
        "slate_date_eastern":day,
        "generated_at_utc":now.isoformat(),
        "data_snapshot_as_of":day,
        "games_upcoming":1,
        "games":[{"game":{"id":"2026020332","away":"MTL","home":"NYR",
                          "start_utc":start.isoformat(),"game_state":"FUT"},
                  "data_status":"ready",
                  "player_opportunities":{"MTL":[{"player":"A"}],"NYR":[{"player":"B"}]}}],
    }
    readiness={"ready_for_auto_publish":True,"issues":[],"slate_date_eastern":day,
               "snapshot_as_of":day,"teams":{"MTL":{},"NYR":{}}}
    return slate,readiness


class BriefingFeedTests(unittest.TestCase):
    def test_verified_payload_has_manifest_and_original_slate(self):
        slate,ready=fixture()
        result=build_payload(slate,ready)
        self.assertEqual(result["schema_version"],"mainer-verified-briefing-v1")
        self.assertTrue(result["readiness"]["ready_for_auto_publish"])
        self.assertEqual(result["briefing"]["games"][0]["game"]["away"],"MTL")

    def test_incomplete_readiness_does_not_publish(self):
        slate,ready=fixture()
        ready["issues"]=["Missing PP1"]
        with self.assertRaises(ValueError):
            build_payload(slate,ready)
        ready["issues"]=[]
        ready["ready_for_auto_publish"]=False
        with self.assertRaises(ValueError):
            build_payload(slate,ready)

    def test_wrong_day_or_stale_source_cannot_publish(self):
        slate,ready=fixture()
        slate["data_snapshot_as_of"]="2026-11-16"
        with self.assertRaises(ValueError):
            build_payload(slate,ready)
        slate,ready=fixture()
        ready["slate_date_eastern"]="2026-11-16"
        with self.assertRaises(ValueError):
            build_payload(slate,ready)

    def test_inconsistent_games_or_missing_team_block(self):
        slate,ready=fixture()
        slate["games_upcoming"]=2
        with self.assertRaises(ValueError):
            build_payload(slate,ready)
        slate,ready=fixture()
        del slate["games"][0]["player_opportunities"]["NYR"]
        with self.assertRaises(ValueError):
            build_payload(slate,ready)

    def test_historical_or_in_progress_games_do_not_publish(self):
        slate,ready=fixture()
        slate["games"][0]["game"]["game_state"]="LIVE"
        with self.assertRaises(ValueError):
            build_payload(slate,ready)
        slate,ready=fixture()
        slate["games"][0]["game"]["start_utc"]=slate["generated_at_utc"]
        with self.assertRaises(ValueError):
            build_payload(slate,ready)

    def test_duplicate_id_or_missing_audit_cannot_publish(self):
        slate,ready=fixture()
        slate["games"].append(slate["games"][0])
        slate["games_upcoming"]=2
        with self.assertRaises(ValueError):
            build_payload(slate,ready)
        slate,ready=fixture()
        del ready["teams"]["MTL"]
        with self.assertRaises(ValueError):
            build_payload(slate,ready)

    def test_history_schema_requires_prospective_backtest(self):
        slate,ready=fixture()
        with self.assertRaises(ValueError):
            build_payload(slate,ready,{"schema_version":"wrong"})
        self.assertIn("backtest_results",build_payload(slate,ready,{"schema_version":"mainer-backtest-v1"} )["briefing"])


if __name__=="__main__":
    unittest.main()
