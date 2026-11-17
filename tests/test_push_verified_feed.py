"""Delivery remains explicitly opt-in, host-restricted, and receipt-verified."""
import io
import json
import unittest

from scripts.push_verified_feed import prepare, upload


def payload():
    return {"schema_version":"mainer-verified-briefing-v1",
            "slate_date_eastern":"2026-11-17",
            "readiness":{"ready_for_auto_publish":True,"issues":[]},
            "briefing":{"slate_date_eastern":"2026-11-17"}}


class UploadTests(unittest.TestCase):
    def test_good_receipt_matches_digest_and_date(self):
        data=payload()
        digest,_=prepare(data)
        calls=[]
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*_):self.close()
        def getter(request,timeout):
            calls.append(request)
            assert timeout==25
            return Response(json.dumps({"accepted":True,"digest_sha256":digest,
                                        "slate_date_eastern":"2026-11-17"}).encode())
        result=upload(data,"https://mainer-special.linuxdood.chatgpt.site/api/briefing/ingest",
                      "mainer-special.linuxdood.chatgpt.site","bypass-secret","app-secret",getter)
        self.assertTrue(result["accepted"])
        self.assertEqual(calls[0].get_method(),"POST")
        self.assertEqual(calls[0].get_header("Oai-sites-authorization"),"Bearer bypass-secret")
        self.assertEqual(calls[0].get_header("Authorization"),"Bearer app-secret")

    def test_wrong_host_cannot_exfiltrate(self):
        with self.assertRaises(ValueError):
            upload(payload(),"https://evil.example/api/briefing/ingest",
                   "mainer-special.linuxdood.chatgpt.site","b","w")

    def test_insecure_or_wrong_path_rejected(self):
        for url in ("http://mainer-special.linuxdood.chatgpt.site/api/briefing/ingest",
                    "https://mainer-special.linuxdood.chatgpt.site/other",
                    "https://x:mypass@mainer-special.linuxdood.chatgpt.site/api/briefing/ingest"):
            with self.subTest(url=url),self.assertRaises(ValueError):
                upload(payload(),url,"mainer-special.linuxdood.chatgpt.site","b","w")

    def test_missing_secret_blocks(self):
        with self.assertRaises(ValueError):
            upload(payload(),"https://mainer-special.linuxdood.chatgpt.site/api/briefing/ingest",
                   "mainer-special.linuxdood.chatgpt.site","","token")

    def test_incomplete_data_fails_even_in_dry_run(self):
        data=payload()
        data["readiness"]["ready_for_auto_publish"]=False
        with self.assertRaises(ValueError):
            prepare(data)

    def test_bad_receipt_refuses_success(self):
        data=payload()
        class Response(io.BytesIO):
            def __enter__(self):return self
            def __exit__(self,*_):self.close()
        def fake(_,timeout):
            return Response(json.dumps({"accepted":True,"digest_sha256":"wrong",
                                        "slate_date_eastern":"2026-11-17"}).encode())
        with self.assertRaises(ValueError):
            upload(data,"https://mainer-special.linuxdood.chatgpt.site/api/briefing/ingest",
                   "mainer-special.linuxdood.chatgpt.site","b","w",fake)


if __name__=="__main__":
    unittest.main()
