"""Manually gated, authenticated staging upload of a VERIFIED briefing.

No scheduled invocation. No credentials or URLs are printed. A live upload
requires --send, two environment secrets, and an exact allowlisted host.
Sites server must independently validate schema/dates/roles before saving.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from src.briefing_feed import SCHEMA


def _canonical(payload: dict) -> bytes:
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def prepare(payload: dict) -> tuple[str, bytes]:
    if (payload.get("schema_version") != SCHEMA
            or payload.get("readiness", {}).get("ready_for_auto_publish") is not True
            or payload.get("readiness", {}).get("issues")
            or payload.get("slate_date_eastern") != payload.get("briefing", {}).get("slate_date_eastern")):
        raise ValueError("Only matching, fully verified briefing packages are deliverable")
    return hashlib.sha256(_canonical(payload)).hexdigest(), _canonical(payload)


def upload(payload: dict, endpoint: str, site_host: str, bypass: str, app_token: str, getter=urlopen) -> dict:
    url = urlsplit(endpoint)
    if (url.scheme != "https" or url.hostname != site_host or url.username
            or url.password or url.fragment or not url.path.startswith("/api/briefing/")):
        raise ValueError("Endpoint must be the exact approved HTTPS Sites host and briefing API path")
    if not bypass or not app_token:
        raise ValueError("Both Sites bypass and separate API write tokens are required")
    digest, body = prepare(payload)
    headers={
        "Content-Type":"application/json",
        "OAI-Sites-Authorization":"Bearer "+bypass,
        "Authorization":"Bearer "+app_token,
        "X-Mainer-Payload-Sha256":digest,
    }
    request=Request(endpoint,data=body,headers=headers,method="POST")
    with getter(request,timeout=25) as response:
        receipt=json.load(response)
    if (receipt.get("accepted") is not True
            or receipt.get("digest_sha256") != digest
            or receipt.get("slate_date_eastern") != payload["slate_date_eastern"]):
        raise ValueError("Site did not confirm the expected verified briefing digest and slate day")
    return {"accepted":True, "slate_date_eastern":payload["slate_date_eastern"],
            "digest_sha256":digest}


def main():
    p=argparse.ArgumentParser(description="Disabled-by-default Sites delivery adapter")
    p.add_argument("--input",required=True)
    p.add_argument("--endpoint",required=True)
    p.add_argument("--send",action="store_true",help="Explicitly allow a real authenticated POST")
    args=p.parse_args()
    payload=json.loads(Path(args.input).read_text(encoding="utf-8"))
    digest,_=prepare(payload)
    if not args.send:
        print(json.dumps({"would_upload":True,"slate_date_eastern":payload["slate_date_eastern"],
                          "digest_sha256":digest,"delivery_performed":False}))
        return
    allowed_host=os.environ.get("MAINER_ALLOWED_SITE_HOST","")
    bypass=os.environ.get("MAINER_SITES_BYPASS_TOKEN","")
    write_token=os.environ.get("MAINER_SITES_WRITE_TOKEN","")
    result=upload(payload,args.endpoint,allowed_host,bypass,write_token)
    print(json.dumps(result))


if __name__=="__main__":
    main()
