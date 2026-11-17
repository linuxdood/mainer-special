"""Live-feed HTML opt-in must preserve offline behavior and hide fallback until verified."""
import unittest
from src.render_matchups import render


class LiveFeedShellTests(unittest.TestCase):
    @staticmethod
    def slate():
        return {"schema_version":"mainer-matchups-v1",
                "slate_date_eastern":"2026-11-17",
                "generated_at_utc":"2026-11-17T13:00:00+00:00",
                "data_snapshot_as_of":"2026-11-17",
                "games":[],"games_upcoming":0}

    def test_original_offline_page_unchanged_by_default(self):
        html=render(self.slate())
        self.assertIn("const LIVE_FEED_URL=null;",html)
        self.assertIn('<script type="application/json" id="snapshot">',html)
        self.assertIn('class=""',html)
        self.assertNotIn("__BODY_CLASS__",html)

    def test_live_mode_remains_hidden_until_verified(self):
        html=render(self.slate(),live_feed_url="https://example.org/nhl/verified_briefing.json")
        self.assertIn('class="feed-unverified"',html)
        self.assertIn('const LIVE_FEED_URL="https://example.org/nhl/verified_briefing.json";',html)
        self.assertIn("document.body.classList.remove('feed-unverified')",html)
        self.assertIn('Missing, stale or incomplete verification',html)
        self.assertIn("cache:'no-store'",html)
        self.assertNotIn("__LIVE_FEED_URL__",html)

    def test_url_string_is_escaped_for_inline_js(self):
        html=render(self.slate(),live_feed_url="https://example.org/nhl?a=\u003cscript\u003e")
        self.assertNotIn('https://example.org/nhl?a=<script>',html)
        self.assertIn("LIVE_FEED_URL=",html)


if __name__ == "__main__":
    unittest.main()
