"""Optional source coverage indicators never mix slate dates or alter protected UI."""
import unittest
from src.render_matchups import eligible_coverage, render


def slate():
    return {"schema_version": "mainer-matchups-v1", "slate_date_eastern": "2026-11-17",
            "data_snapshot_as_of": "2026-11-17", "generated_at_utc": "2026-11-17T12:00:00Z",
            "games_upcoming": 1,
            "games": [{"game": {"id": "2026020301", "away": "ANA", "home": "BOS",
                                 "start_utc": "2026-11-17T23:00:00Z"},
                       "player_opportunities": {"ANA": [], "BOS": []}}]}


def coverage():
    return {"date_eastern": "2026-11-17", "matchups": [
        {"id": "2026020301", "away": "ANA", "home": "BOS"}],
            "teams": {"ANA": {"status": "incomplete", "blockers": [
                "verified_observed_pp_pk_missing"]},
                      "BOS": {"status": "source_complete_for_probe", "blockers": []}},
            "publication_ready": False}


class EmbeddedCoverageTests(unittest.TestCase):
    def test_exact_slate_match_required(self):
        self.assertIsNotNone(eligible_coverage(slate(), coverage()))
        other = coverage()
        other["date_eastern"] = "2026-11-16"
        self.assertIsNone(eligible_coverage(slate(), other))
        other = coverage()
        other["matchups"][0]["home"] = "NYR"
        self.assertIsNone(eligible_coverage(slate(), other))
        other = coverage()
        other["matchups"][0]["id"] = "2026020302"
        self.assertIsNone(eligible_coverage(slate(), other))

    def test_coverage_is_read_only_and_not_delivery_approval(self):
        item = slate()
        raw = render(item, coverage_review=coverage())
        self.assertIn("Research source coverage", raw)
        self.assertIn("verified_observed_pp_pk_missing", raw)
        self.assertIn("Not a full briefing readiness certificate", raw)
        self.assertIn('id="section-slate"', raw)
        self.assertIn('id="section-shortlist"', raw)
        self.assertIn('id="lineups"', raw)
        self.assertIn('id="contextual-matchup-lens"', raw)
        self.assertEqual(len(item["games"]), 1)
        self.assertIn('"publication_ready":false', raw)

    def test_mismatched_date_drops_overlay_instead_of_reusing_stale_source(self):
        item = slate()
        stale = coverage()
        stale["date_eastern"] = "2026-11-16"
        self.assertIn("const COVERAGE_REVIEW=null;", render(item, coverage_review=stale))
        self.assertIn("const COVERAGE_REVIEW=null;", render(item))

    def test_unverified_live_feed_never_embeds_snapshot_coverage(self):
        raw = render(slate(), live_feed_url="/api/briefing/current",
                     coverage_review=coverage())
        self.assertIn("const COVERAGE_REVIEW=null;", raw)
        self.assertIn("feed-unverified", raw)


if __name__ == "__main__":
    unittest.main()
