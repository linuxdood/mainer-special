"""Coverage review is useful but is never a verified briefing or site publish."""
import unittest

from scripts.render_coverage_preview import clean_url, render


class CoveragePreviewTests(unittest.TestCase):
    def test_incomplete_and_sourced_matchups_visible_without_unit_inference(self):
        report = {"date_eastern": "2026-11-17", "games": 1,
                  "teams_expected": 2, "teams_with_source_evidence": 1,
                  "matchups": [{"id": "2026020300", "away": "ANA",
                                "home": "BOS", "start_utc": "2026-11-18T00:00:00Z"}],
                  "teams": {
                      "ANA": {"status": "source_complete_for_probe",
                              "observed_date": "2026-11-15",
                              "roster_last_game_date": "2026-11-15",
                              "coach_name": "Sample coach",
                              "coach_source_url": "https://www.nhl.com/example",
                              "coach_commentary": "Previous season tactic only",
                              "lineup_source_url": "https://daily.hockey/valid"},
                      "BOS": {"status": "incomplete",
                              "blockers": ["verified_observed_pp_pk_missing"],
                              "lineup_issue_type": "special_team_unit_not_observed"}},
                  "official_manpower_event_diagnostics": {
                      "BOS": {"exact_instantaneous_count_samples": 23}}}
        html = render(report)
        for snippet in ("ANA", "BOS", "Sample coach", "Previous season tactic only",
                        "https://www.nhl.com/example", "23 exact instantaneous counts",
                        "Not publication-ready", "2026-11-17", "7:00 PM ET",
                        'data-state="incomplete"'):
            self.assertIn(snippet, html)
        self.assertNotIn("ready_for_auto_publish", html)
        self.assertNotIn("confirmed PP1", html)

    def test_untrusted_source_data_is_escaped_and_unsafe_url_omitted(self):
        report = {"date_eastern": "2026-11-17", "matchups": [
            {"away": "ANA", "home": "BOS", "start_utc": "no"}],
            "teams": {"ANA": {"coach_name": "<script>alert('x')</script>",
                               "coach_source_url": "javascript:alert(1)"},
                      "BOS": {"blockers": ["<img src=x onerror=alert(1)>"]}}}
        html = render(report)
        self.assertNotIn("<img src=x", html)
        self.assertNotIn("<script>alert", html)
        self.assertNotIn('href="javascript:', html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("Time unverified", html)

    def test_missing_current_slate_has_no_fake_games(self):
        html = render({"date_eastern": "2026-11-17", "issues": ["NHL unavailable"]})
        self.assertIn("No validated matchup list", html)
        self.assertIn("Not publication-ready", html)

    def test_only_https_links_permitted(self):
        self.assertIsNone(clean_url("http://example.org"))
        self.assertIsNone(clean_url("javascript:alert(1)"))
        self.assertEqual(clean_url("https://www.nhl.com/teams"), "https://www.nhl.com/teams")


if __name__ == "__main__":
    unittest.main()
