"""Read-only evidence check for an accepted Sites hobby ingest receipt.

No new collection or writes. Both authentication layers are supplied only to
the exact configured Sites host; never print credentials or full private feed.
"""
from __future__ import annotations

import argparse
import json
import os
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from scripts.push_hobby_feed import prepare


def verify_receipt(host, bypass, write_token, day, expected_digest, getter=urlopen):
    if not host or not bypass or not write_token:
        raise ValueError("Protected Sites readback credentials are required")
    if len(expected_digest) != 64 or any(x not in "0123456789abcdef" for x in expected_digest):
        raise ValueError("Expected SHA-256 digest must be 64 lowercase hexadecimal characters")
    if len(day) != 10 or day[4] != "-" or day[7] != "-":
        raise ValueError("Expected slate day must be YYYY-MM-DD")
    endpoint = f"https://{host}/api/hobby/current"
    url = urlsplit(endpoint)
    if url.scheme != "https" or url.hostname != host or url.path != "/api/hobby/current":
        raise ValueError("Sites host mismatch")
    request = Request(endpoint, headers={
        "OAI-Sites-Authorization": "Bearer " + bypass,
        "Authorization": "Bearer " + write_token,
        "Cache-Control": "no-store",
    })
    with getter(request, timeout=30) as response:
        payload = json.load(response)
    digest, _ = prepare(payload)
    if digest != expected_digest or payload.get("slate_date_eastern") != day:
        raise ValueError("Stored live briefing does not match accepted digest and Eastern slate date")
    briefing = payload["briefing"]
    return {
        "receipt_readback_verified": True,
        "slate_date_eastern": day,
        "digest_sha256": digest,
        "games": len(briefing["games"]),
        "research_matchups_used": payload["quality"].get("research_matchups_used", 0),
        "sourced_lineup_teams": len(briefing.get("lineup_profiles", {}).get("teams", {})),
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-digest", required=True)
    parser.add_argument("--day", required=True)
    args = parser.parse_args()
    result = verify_receipt(os.environ.get("MAINER_ALLOWED_SITE_HOST", ""),
                            os.environ.get("MAINER_SITES_BYPASS_TOKEN", ""),
                            os.environ.get("MAINER_SITES_WRITE_TOKEN", ""),
                            args.day, args.expected_digest)
    print(json.dumps(result))


if __name__ == "__main__":
    main()
