"""Coach research reuse is explicitly bounded to its source review date."""
import copy
import json
import unittest
from pathlib import Path

from src.verified_coaches import coaching_for_slate, coach_for_team

ROOT=Path(__file__).resolve().parents[1]


class CoachingLibraryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.library=json.loads((ROOT/"data/verified_coaching_library.json").read_text(encoding="utf-8"))

    def slate(self, day, away="MTL", home="NYR"):
        return {"slate_date_eastern":day,
                "games":[{"game":{"away":away,"home":home}}]}

    def test_four_clubs_source_reviewed(self):
        self.assertEqual(set(self.library["teams"]),{"MTL","NYR","VAN","UTA",
                                                     "LAK","BOS","EDM","FLA",
                                                     "NYI","BUF","PHI","OTT","WPG","WSH","TBL",
                                                     "TOR","CHI","NSH","MIN",
                                                     "ANA","STL","DAL","VGK","CGY","SJS","CBJ"})
        profiles=coaching_for_slate(
            {"slate_date_eastern":"2026-11-16","games":[
                {"game":{"away":"MTL","home":"NYR"}},
                {"game":{"away":"VAN","home":"UTA"}}
            ]},self.library)
        self.assertEqual(profiles["reviewed_on"],"2026-11-16")
        self.assertEqual(profiles["as_of"],"2026-11-16")
        self.assertEqual(len(profiles["teams"]),4)
        self.assertTrue(all(v["url"].startswith("https://") for v in profiles["teams"].values()))

    def test_new_club_coaching_sources_have_separate_publication_and_review_dates(self):
        for code in ("LAK", "BOS", "EDM", "FLA", "NYI", "BUF", "PHI",
                     "OTT", "WPG", "WSH", "TBL", "TOR", "CHI", "NSH", "MIN",
                     "ANA", "STL", "DAL", "VGK", "CGY", "SJS", "CBJ"):
            record = self.library["teams"][code]
            self.assertEqual(record["reviewed_on"], "2026-11-17")
            self.assertLessEqual(record["source_published_on"], record["reviewed_on"])
            self.assertTrue(record["url"].startswith("https://www.nhl.com/"))
            self.assertIsNotNone(coach_for_team(code, "2026-11-17", self.library))
        today = {"slate_date_eastern": "2026-11-17", "games": [
            {"game": {"away": "LAK", "home": "BOS"}},
            {"game": {"away": "EDM", "home": "FLA"}}]}
        data = coaching_for_slate(today, self.library)
        self.assertEqual(set(data["teams"]), {"LAK", "BOS", "EDM", "FLA"})
        self.assertEqual(data["reviewed_on"], "2026-11-17")

    def test_recent_coach_review_for_additional_today_clubs(self):
        slate = {"slate_date_eastern": "2026-11-17", "games": [
            {"game": {"away": "BUF", "home": "PHI"}},
            {"game": {"away": "CBJ", "home": "NYI"}}]}
        self.assertIsNotNone(coach_for_team("NYI", "2026-11-17", self.library))
        self.assertIsNotNone(coach_for_team("BUF", "2026-11-17", self.library))
        self.assertIsNotNone(coach_for_team("PHI", "2026-11-17", self.library))
        cbj = coach_for_team("CBJ", "2026-11-17", self.library)
        self.assertEqual(cbj["role_status"], "acting_reported")
        self.assertEqual(cbj["game_day_bench_status"], "unconfirmed")
        profile = coaching_for_slate(slate, self.library)
        self.assertIsNotNone(profile)
        self.assertEqual(profile["teams"]["CBJ"]["role_status"], "acting_reported")
        self.assertEqual(profile["teams"]["CBJ"]["game_day_bench_status"], "unconfirmed")

    def test_source_review_expires_without_silent_reuse(self):
        self.assertIsNotNone(coaching_for_slate(self.slate("2026-11-23"),self.library))
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-24"),self.library))
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-15"),self.library))

    def test_individual_review_dates_support_incremental_club_updates(self):
        library = copy.deepcopy(self.library)
        library["teams"]["MTL"]["reviewed_on"] = "2026-11-20"
        library["teams"]["NYR"]["reviewed_on"] = "2026-11-18"
        profiles = coaching_for_slate(self.slate("2026-11-23"), library)
        self.assertIsNotNone(profiles)
        self.assertEqual(profiles["reviewed_on_by_team"],
                         {"MTL": "2026-11-20", "NYR": "2026-11-18"})
        self.assertNotIn("reviewed_on", profiles)
        self.assertEqual(profiles["teams"]["MTL"]["review_age_days"], 3)
        self.assertEqual(profiles["teams"]["NYR"]["review_age_days"], 5)

    def test_expired_one_team_never_renews_others(self):
        library = copy.deepcopy(self.library)
        library["teams"]["MTL"]["reviewed_on"] = "2026-11-23"
        self.assertIsNotNone(coach_for_team("MTL", "2026-11-24", library))
        self.assertIsNone(coach_for_team("NYR", "2026-11-24", library))
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-24"), library))

    def test_source_cannot_be_published_after_research_review(self):
        library = copy.deepcopy(self.library)
        library["teams"]["LAK"]["source_published_on"] = "2026-11-18"
        self.assertIsNone(coach_for_team("LAK", "2026-11-17", library))
        library["teams"]["LAK"]["source_published_on"] = "not-a-date"
        self.assertIsNone(coach_for_team("LAK", "2026-11-17", library))

    def test_future_dated_or_broken_profile_fails_closed(self):
        library = copy.deepcopy(self.library)
        library["teams"]["MTL"]["reviewed_on"] = "2026-11-25"
        self.assertIsNone(coach_for_team("MTL", "2026-11-24", library))
        library["teams"]["MTL"]["reviewed_on"] = "2026-11-23"
        library["teams"]["MTL"]["url"] = "http://example.com"
        self.assertIsNone(coach_for_team("MTL", "2026-11-24", library))

    def test_missing_team_cannot_be_inferred(self):
        self.assertIsNone(coaching_for_slate(self.slate("2026-11-16","TOR","NYR"),self.library))


if __name__=="__main__":
    unittest.main()
