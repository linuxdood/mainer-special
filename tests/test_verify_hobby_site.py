"""POST and readback must use the same two protected authentication layers."""
import io
import json
import unittest
from scripts.build_hobby_briefing import build
from scripts.verify_hobby_site import verify

DAY = "2026-11-17"
SCORE = {"games": []}
ENDPOINT = "https://mainer-special.linuxdood.chatgpt.site/api/hobby/current"
HOST = "mainer-special.linuxdood.chatgpt.site"

class ReadbackAuthenticationTests(unittest.TestCase):
    def setUp(self):
        self.payload = build(DAY, SCORE, generated_at="2026-11-17T22:00:00+00:00")

    def test_readback_uses_both_protected_credentials_and_digest(self):
        seen = []
        def fetch(req, timeout):
            seen.append(req)
            return io.BytesIO(json.dumps(self.payload).encode("utf8"))
        receipt = verify(self.payload, ENDPOINT, HOST, "private-sites-bypass",
                         fetcher=fetch, write_token="private-app-write")
        self.assertEqual(receipt["slate_date_eastern"], DAY)
        self.assertTrue(receipt["visible"])
        self.assertEqual(seen[0].get_header("Oai-sites-authorization"), "Bearer private-sites-bypass")
        self.assertEqual(seen[0].get_header("Authorization"), "Bearer private-app-write")
        self.assertEqual(seen[0].get_header("Cache-control"), "no-store")

    def test_missing_readback_secret_fails_before_network(self):
        def unexpected(*args, **kwargs):
            self.fail("Never fetch without both credentials")
        with self.assertRaises(ValueError):
            verify(self.payload, ENDPOINT, HOST, "bypass", fetcher=unexpected)
        with self.assertRaises(ValueError):
            verify(self.payload, ENDPOINT, HOST, "", fetcher=unexpected,
                   write_token="write")

    def test_different_feed_cannot_pass_readback(self):
        other = build(DAY, SCORE, generated_at="2026-11-17T23:00:00+00:00")
        def fetch(req, timeout):
            return io.BytesIO(json.dumps(other).encode("utf8"))
        with self.assertRaises(ValueError):
            verify(self.payload, ENDPOINT, HOST, "bypass", fetcher=fetch,
                   write_token="write")

if __name__ == "__main__":
    unittest.main()
