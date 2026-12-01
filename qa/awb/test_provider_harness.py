"""Offline-only tests. No AWS, provider requests, customer AWBs or secrets."""
import contextlib
import io
import json
import os
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "scripts"))
import awb_provider_readonly_qa as h

AWB = "QA12345"
TOKEN = "A" * 32
JPEG = b"\xff\xd8\xff" + b"syntheticjpegdata" + b"\xff\xd9"

def tracking_xml(pod="p1", drs="d1"):
    return (f'<TrackResult><AWBNo>{AWB}</AWBNo>'
            f'<BookingData AWBNo="{AWB}"/>'
            f'<DeliveryProof PODImgID="{pod}" DRSImgID="{drs}"/>'
            f'</TrackResult>').encode()

def proof_xml():
    import base64
    b64 = base64.b64encode(JPEG).decode()
    return f'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="{b64}"/></DeliveryProof>'.encode()

def fake_fetch(path, params):
    if path == "API_Token.aspx": return TOKEN.encode()
    if path == "API_Tracking.aspx": return tracking_xml()
    if path in ("API_POD.aspx", "API_DRS.aspx"): return proof_xml()
    raise AssertionError("Unexpected endpoint")

class AWBProviderOfflineTests(unittest.TestCase):
    def call_main(self, env, fetch=None, argv=None):
        stdout = io.StringIO()
        with patch.dict(os.environ, env, clear=True), patch.object(sys, "argv", argv or ["awb_provider_readonly_qa.py"]), contextlib.redirect_stdout(stdout), patch.object(h, "fetch", side_effect=fetch or AssertionError("No network allowed")):
            if env.get("AWB_QA_ENABLE") == "approved" and env.get("AWB_CREDENTIAL_ROTATION_VERIFIED") == "yes" and env.get("AWB_QA_TEST_AWB"):
                fake_boto3 = types.SimpleNamespace(client=lambda *a, **kw: types.SimpleNamespace(get_secret_value=lambda **kw: {"SecretString": json.dumps({"UID": "synthetic-user", "PWD": "synthetic-password"})}))
                with patch.dict(sys.modules, {"boto3": fake_boto3}):
                    code = h.main()
            else:
                code = h.main()
        return code, stdout.getvalue()

    def test_default_fails_closed_no_network(self):
        code, text = self.call_main({})
        self.assertEqual(code, 2)
        self.assertIn("BLOCKED_APPROVAL_OR_ROTATION_REQUIRED", text)

    def test_dry_run_no_network(self):
        code, text = self.call_main({}, argv=["awb_provider_readonly_qa.py", "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("PROVIDER_AUTH=NOT_TESTED", text)

    def test_rotation_approval_without_awb_is_blocked(self):
        code, text = self.call_main({"AWB_QA_ENABLE":"approved","AWB_CREDENTIAL_ROTATION_VERIFIED":"yes"})
        self.assertEqual(code, 2)
        self.assertIn("BLOCKED_NO_APPROVED_TEST_AWB", text)

    def test_tracking_and_both_documents_offline_pass(self):
        code, text = self.call_main({"AWB_QA_ENABLE":"approved","AWB_CREDENTIAL_ROTATION_VERIFIED":"yes","AWB_QA_TEST_AWB":AWB}, fetch=fake_fetch)
        self.assertEqual(code, 0)
        self.assertIn("AWB_DOCUMENT_ACCEPTANCE=PASS", text)
        self.assertIn("LIVE_AWB=BLOCKED", text)
        self.assertNotIn("synthetic-password", text)

    def test_missing_pod_is_incomplete_not_pass(self):
        def fetch(path, params):
            if path=="API_Tracking.aspx":return tracking_xml(pod="")
            return fake_fetch(path, params)
        code,text=self.call_main({"AWB_QA_ENABLE":"approved","AWB_CREDENTIAL_ROTATION_VERIFIED":"yes","AWB_QA_TEST_AWB":AWB},fetch=fetch)
        self.assertEqual(code,3)
        self.assertIn("POD=NOT_AVAILABLE_FOR_TEST_AWB",text)
        self.assertIn("AWB_DOCUMENT_ACCEPTANCE=INCOMPLETE",text)

    def test_missing_drs_is_incomplete_not_pass(self):
        def fetch(path, params):
            if path=="API_Tracking.aspx":return tracking_xml(drs="")
            return fake_fetch(path, params)
        code,text=self.call_main({"AWB_QA_ENABLE":"approved","AWB_CREDENTIAL_ROTATION_VERIFIED":"yes","AWB_QA_TEST_AWB":AWB},fetch=fetch)
        self.assertEqual(code,3)
        self.assertIn("DRS=NOT_AVAILABLE_FOR_TEST_AWB",text)

    def test_malformed_proof_does_not_pass(self):
        def fetch(path, params):
            if path=="API_POD.aspx":return b'<DeliveryProof><Result Description="FAILED"/></DeliveryProof>'
            return fake_fetch(path, params)
        code,text=self.call_main({"AWB_QA_ENABLE":"approved","AWB_CREDENTIAL_ROTATION_VERIFIED":"yes","AWB_QA_TEST_AWB":AWB},fetch=fetch)
        self.assertEqual(code,1)
        self.assertIn("LIVE_QA=FAIL",text)

    def test_xml_external_entity_rejected(self):
        with self.assertRaises(ValueError):
            h.xml(b'<!DOCTYPE doc [<!ENTITY x SYSTEM "file:///etc/passwd">]><TrackResult/>', "TrackResult")

    def test_oversized_xml_rejected(self):
        with self.assertRaises(ValueError):
            h.xml(b'x' * (h.MAX_RESPONSE + 1), "TrackResult")

    def test_bad_jpeg_rejected(self):
        import base64
        b64=base64.b64encode(b'notajpeg').decode()
        with self.assertRaises(ValueError):
            h.valid_proof(f'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="{b64}"/></DeliveryProof>'.encode())

    def test_large_proof_over_tracking_xml_limit_is_accepted(self):
        import base64
        jpeg = b"\\xff\\xd8\\xff" + (b"x" * 2200000) + b"\\xff\\xd9"
        jpeg = bytes([255, 216, 255]) + (b"x" * 2200000) + bytes([255, 217])
        payload = f'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="{base64.b64encode(jpeg).decode()}"/></DeliveryProof>'.encode()
        self.assertGreater(len(payload), h.MAX_RESPONSE)
        self.assertEqual(h.valid_proof(payload), len(jpeg))

    def test_oversize_proof_xml_rejected(self):
        with self.assertRaises(ValueError):
            h.xml(b"x" * (h.MAX_PROOF_RESPONSE + 1), "DeliveryProof")

if __name__ == "__main__":
    unittest.main()
