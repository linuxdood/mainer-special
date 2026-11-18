"""Verify that the SAME Sites URL serves the newly accepted Eastern hobby briefing.

Use a private site bypass token, never log it. Endpoint is read-only.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request,urlopen

from scripts.push_hobby_feed import prepare


def read_current(endpoint, host, bypass, write_token, fetcher=urlopen):
    url=urlsplit(endpoint)
    if (url.scheme!="https" or url.hostname!=host or url.path!="/api/hobby/current"
            or url.fragment or url.query or url.username or url.password):
        raise ValueError("Unapproved Sites read endpoint")
    if not bypass or not write_token:
        raise ValueError("Site readback authentication not configured")
    request=Request(endpoint,headers={"OAI-Sites-Authorization":"Bearer "+bypass,
                                      "Authorization":"Bearer "+write_token,
                                      "Cache-Control":"no-store"})
    with fetcher(request,timeout=30) as response:
        return json.load(response)


def verify(payload,endpoint,host,bypass,fetcher=urlopen,write_token=None):
    current = read_current(endpoint, host, bypass, write_token, fetcher)
    wanted,_=prepare(payload)
    observed,_=prepare(current)
    if wanted!=observed or current["slate_date_eastern"]!=payload["slate_date_eastern"]:
        raise ValueError("Published Sites content does not match the latest collected briefing")
    return {"visible":True,"slate_date_eastern":payload["slate_date_eastern"],
            "digest_sha256":wanted}


def main():
    p=argparse.ArgumentParser()
    p.add_argument("--input",required=True)
    p.add_argument("--endpoint",required=True)
    args=p.parse_args()
    payload=json.loads(Path(args.input).read_text(encoding="utf8"))
    result=verify(payload,args.endpoint,os.environ.get("MAINER_ALLOWED_SITE_HOST",""),
                  os.environ.get("MAINER_SITES_BYPASS_TOKEN",""),
                  write_token=os.environ.get("MAINER_SITES_WRITE_TOKEN",""))
    print(json.dumps(result))


if __name__=="__main__":
    main()
