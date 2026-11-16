"""Offline invariants for immutable prospective research evidence."""
import json
import tempfile
import unittest
from pathlib import Path

from src.briefing_evidence import evidence, freeze, _digest


def sample():
    teams=("MTL","NYR")
    slate={
        "slate_date_eastern":"2026-11-16",
        "generated_at_utc":"2026-11-16T15:00:00+00:00",
        "data_snapshot_as_of":"2026-11-16",
        "games":[{
            "game":{"id":"123","away":"MTL","home":"NYR",
                    "start_utc":"2026-11-17T00:00:00+00:00","game_state":"FUT"},
            "data_status":"ready",
            "player_opportunities":{"MTL":[{"player":"Sample","l10_hits":7}],"NYR":[]},
            "away_team":{"l10":{"xgf60":2.2}},
            "home_team":{"l10":{"xgf60":3.1}},
        }],
        "coaching_profiles":{"as_of":"2026-11-16","teams":{x:{"name":x} for x in teams}},
        "lineup_profiles":{"as_of":"2026-11-16","status":"observed_previous_game",
                           "teams":{x:{"special_teams":[["one"],["two"],["three"],["four"]]} for x in teams}},
        "slate_shortlist":[{"game_id":"123","player":"Sample"}],
    }
    readiness={"ready_for_auto_publish":True,"issues":[],
               "slate_date_eastern":"2026-11-16","teams":{}}
    return slate,readiness


class EvidenceTests(unittest.TestCase):
    def test_freeze_includes_first_pregame_data_and_valid_digest(self):
        slate,ready=sample()
        with tempfile.TemporaryDirectory() as tmp:
            path,new=freeze(slate,ready,Path(tmp))
            self.assertTrue(new)
            doc=json.loads(path.read_text())
            sha=doc.pop("integrity_sha256")
            self.assertEqual(sha,_digest(doc))
            self.assertEqual(doc["games"][0]["player_opportunities"]["MTL"][0]["l10_hits"],7)
            self.assertEqual(doc["shortlist"][0]["player"],"Sample")

    def test_subsequent_better_looking_data_cannot_overwrite_first_snapshot(self):
        slate,ready=sample()
        with tempfile.TemporaryDirectory() as tmp:
            first,new=freeze(slate,ready,Path(tmp))
            original=first.read_bytes()
            slate["games"][0]["player_opportunities"]["MTL"][0]["l10_hits"]=10
            again,created=freeze(slate,ready,Path(tmp))
            self.assertFalse(created)
            self.assertEqual(again.read_bytes(),original)

    def test_changed_archive_is_rejected(self):
        slate,ready=sample()
        with tempfile.TemporaryDirectory() as tmp:
            path,_=freeze(slate,ready,Path(tmp))
            doc=json.loads(path.read_text())
            doc["games"][0]["player_opportunities"]["MTL"][0]["l10_hits"]=10
            path.write_text(json.dumps(doc))
            with self.assertRaises(ValueError):
                freeze(slate,ready,Path(tmp))

    def test_failed_completeness_does_not_write(self):
        slate,ready=sample()
        ready["issues"]=["Missing source"]
        ready["ready_for_auto_publish"]=False
        with tempfile.TemporaryDirectory() as tmp:
            with self.assertRaises(ValueError):
                freeze(slate,ready,Path(tmp))
            self.assertEqual(list(Path(tmp).glob("*.json")),[])

    def test_past_or_in_progress_game_cannot_be_frozen(self):
        slate,ready=sample()
        slate["games"][0]["game"]["start_utc"]="2026-11-16T14:00:00+00:00"
        with self.assertRaises(ValueError):
            evidence(slate,ready)
        slate["games"][0]["game"]["start_utc"]="2026-11-17T00:00:00+00:00"
        slate["games"][0]["game"]["game_state"]="LIVE"
        with self.assertRaises(ValueError):
            evidence(slate,ready)

    def test_mismatched_profile_or_readiness_date_is_rejected(self):
        slate,ready=sample()
        slate["lineup_profiles"]["as_of"]="2026-11-15"
        with self.assertRaises(ValueError):
            evidence(slate,ready)
        slate,ready=sample()
        ready["slate_date_eastern"]="2026-11-15"
        with self.assertRaises(ValueError):
            evidence(slate,ready)


if __name__=="__main__":
    unittest.main()
