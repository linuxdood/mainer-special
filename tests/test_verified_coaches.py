"""Coach research reuse is explicitly bounded to its source review date."""
import json
import unittest
from pathlib import Path

from src.verified_coaches import coaching_for_slate

ROOT=Path(__file__).resolve().parents[1]


class CoachingLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library=json.loads((ROOT/"data/verified_coaching_library.json").read_text(encoding="utf-8"))

    def slate(self, day, away="MTL", home="NYR"):
        return {"slate_date_eastern":day,
                "games":[{"game":{"away":away,"home":home}}]}

    def test_four_clubs_source_reviewed(self):
        self.assertEqual(set(self.library["teams"]),{"MTL","NYR","VAN","UTA"})
        profiles=coaching_for_slate(
            {"slate_date_eastern":"2026-11-16","games":[
                {"game":{"away":"MTL","home":"NYR"}},
                {"game":{"away":"VAN","home":"UTA"}}
            ]},self.library)
        self.assertEqual(profiles["reviewed_on"],"2026-11-16")
        self.assertEqual(profiles["as_of"],"2026-11-16")
        self.assertEqual(len(profiles["teams"]),4)
        self.assertTrue(all(v["url"].startswith("https://") for v in profiles["teams"].values()))

    def test_source_review_expires_without_silent_reuse(self):
        self.assertIsNotNone(coaching_for_slate(self.slate("2026-11-23"),self.library))
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-24"),self.library))
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-15"),self.library))

    def test_missing_team_cannot_be_inferred(self):
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-16","TOR","NYR"),self.library))


if __name__=="__main__":
    unittest.main()
