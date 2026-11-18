"""One-way authenticated hobby feed delivery to already-provisioned Sites routes.

Run only after the Sites routes/storage exist and secrets are installed. No
published request is attempted when required secrets are absent.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from scripts.push_verified_feed import _canonical
from scripts.hobby_coverage import require_nondegrading
from scripts.build_hobby_briefing import SCHEMA


def prepare(payload: dict):
    if (payload.get("schema_version") != SCHEMA
            or payload.get("briefing", {}).get("hobby_release") is not True
            or payload.get("briefing", {}).get("slate_date_eastern") != payload.get("slate_date_eastern")
            or payload.get("quality", {}).get("schedule") != "official_nhl"):
        raise ValueError("Not a dated hobby research package")
    import hashlib
    raw = _canonical(payload)
    return hashlib.sha256(raw).hexdigest(), raw


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input", default="dist/hobby_briefing.json")
    p.add_argument("--endpoint", required=True)
    p.add_argument("--send", action="store_true")
    args=p.parse_args()
    payload=json.loads(Path(args.input).read_text(encoding="utf8"))
    digest,raw=prepare(payload)
    if not args.send:
        print(json.dumps({"would_upload":True,"day":payload["slate_date_eastern"],
                          "digest_sha256":digest,"sent":False}))
        return
    from urllib.parse import urlsplit
    from urllib.request import Request,urlopen
    url=urlsplit(args.endpoint)
    allowed=os.environ.get("MAINER_ALLOWED_SITE_HOST", "")
    if (url.scheme!="https" or url.hostname != allowed or
        url.path != "/api/hobby/ingest" or url.query or url.fragment or url.username or url.password):
        raise ValueError("Hobby endpoint does not match approved HTTPS Sites host")
    bypass=os.environ.get("MAINER_SITES_BYPASS_TOKEN")
    token=os.environ.get("MAINER_SITES_WRITE_TOKEN")
    if not bypass or not token:
        raise ValueError("Hobby delivery is not configured: Sites authentication missing")
    from scripts.verify_hobby_site import read_current
    from urllib.error import HTTPError

    current_url = url._replace(path="/api/hobby/current").geturl()
    try:
        current = read_current(current_url, allowed, bypass, token)
    except HTTPError as error:
        # Only the application's explicit empty-store response permits a first upload.
        if error.code != 404:
            raise
        try:
            empty_store = json.load(error).get("error") == "Hobby briefing not yet collected"
        except (ValueError, AttributeError):
            empty_store = False
        if not empty_store:
            raise
    else:
        prepare(current)
        require_nondegrading(current, payload)

    request=Request(args.endpoint,raw,{
        "Content-Type":"application/json",
        "OAI-Sites-Authorization":"Bearer "+bypass,
        "Authorization":"Bearer "+token,
        "X-Mainer-Payload-Sha256":digest,
    },method="POST")
    with urlopen(request,timeout=30) as response:
        receipt=json.load(response)
    if (receipt.get("accepted") is not True or
        receipt.get("digest_sha256") != digest or
        receipt.get("slate_date_eastern") != payload["slate_date_eastern"]):
        raise ValueError("Sites upload lacked an exact-matching receipt")
    print(json.dumps({"accepted":True,"slate_date_eastern":payload["slate_date_eastern"],
                      "digest_sha256":digest}))


if __name__=="__main__":
    main()
