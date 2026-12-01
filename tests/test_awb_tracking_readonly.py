"""Source-only, synthetic Mark Express AWB tracking security QA; no live API calls."""
import io
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "dashboard_source"))
from flask import Flask, g
import awb_tracking_readonly as awb

FAKE_XML = b"""<TrackResult>
<AWBNo>261103007</AWBNo>
<BookingData AWBNo="261103007" AWBFrom="SURAT" AWBTo="CHENNAI" AWBDate="18/01/22" ReceiverNM="QA RECEIVER" />
<TrackData OpType="IN-Scan" OpDate="18/01/22" OpTime="09:33 AM" EntryBy="SURAT-R.O" Description="Arrived" />
<DeliveryData OpType="DRS" OpDate="20/01/22" Description="OUT FOR DELIVERY" />
<DeliveryProof DRSImgID="A123" PODImgID="" DigitalSignImgID="" />
<FinalStatus Date="20/01/22" Description="OUT FOR DELIVERY" />
<LastLocation Branch="CHENNAI-R.O" Address="SAMPLE ADDRESS" />
</TrackResult>"""


class AwbTrackingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = Flask(__name__)
        cls.app.config["TESTING"] = True
        cls.app.before_request(lambda: setattr(g, "dil_user", SimpleNamespace(uid="synthetic-owner")))
        cls.permission = True
        cls.app.register_blueprint(awb.create_awb_tracking_blueprint(lambda: cls.permission))

    def setUp(self):
        self.client = self.app.test_client()
        self.env = patch.dict(os.environ, {"SBI_AWB_TRACKING_ENABLED": "0"})
        self.env.start()
        type(self).permission = True
        awb._rate.clear()
        awb._token_cache.update(value=None, expires=0)

    def tearDown(self):
        self.env.stop()

    def test_default_disabled_and_anonymous_denied(self):
        response = self.client.get("/api/awb/status")
        self.assertEqual(response.status_code, 200)
        self.assertIs(response.json["ready"], False)
        type(self).permission = False
        self.assertEqual(self.client.get("/api/awb/status").status_code, 403)

    def test_csrf_denied_before_api_access(self):
        with patch.object(awb, "_enabled", return_value=True), \
             patch.object(awb, "_credentials", return_value=("u", "p")):
            r = self.client.post("/api/awb/track", json={"awb_no": "261103007"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json["error"], "CSRF_REQUIRED")

    def test_authorized_tracking_response(self):
        with patch.object(awb, "_enabled", return_value=True), \
             patch.object(awb, "_credentials", return_value=("u", "p")), \
             patch.object(awb, "csrf_valid", return_value=True), \
             patch.object(awb, "_tracking", return_value=awb._parse_tracking(FAKE_XML, "261103007")):
            r = self.client.post("/api/awb/track", json={"awb_no": "261103007"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json["awb_no"], "261103007")
        self.assertEqual(len(r.json["events"]), 1)
        self.assertTrue(r.json["proof"]["drs"])
        self.assertFalse(r.json["proof"]["pod"])
        self.assertNotIn("_proof_ids", r.json)
        self.assertNotIn("A123", r.get_data(as_text=True))

    def test_invalid_awb_rejected(self):
        with patch.object(awb, "_enabled", return_value=True), \
             patch.object(awb, "_credentials", return_value=("u", "p")), \
             patch.object(awb, "csrf_valid", return_value=True):
            for bad in ("../etc/passwd", "", "?TOKEN", "a" * 500):
                r = self.client.post("/api/awb/track", json={"awb_no": bad})
                self.assertEqual(r.status_code, 400)

    def test_xml_dtd_rejected(self):
        xml = b'<!DOCTYPE TrackResult [<!ENTITY x SYSTEM "file:///etc/passwd">]><TrackResult><AWBNo>261103007</AWBNo></TrackResult>'
        with self.assertRaises(awb.ProviderError):
            awb._parse_tracking(xml, "261103007")

    def test_awb_mismatch_rejected(self):
        with self.assertRaises(awb.ProviderError):
            awb._parse_tracking(FAKE_XML, "261103008")

    def test_tracking_status_not_guessed_from_delivery(self):
        record = awb._parse_tracking(FAKE_XML, "261103007")
        self.assertEqual(record["final"]["Description"], "OUT FOR DELIVERY")

    def test_proof_denied_without_csrf(self):
        with patch.object(awb, "_enabled", return_value=True), \
             patch.object(awb, "_credentials", return_value=("u", "p")):
            r = self.client.post("/api/awb/proof", json={"awb_no": "261103007","kind": "pod"})
        self.assertEqual(r.status_code, 403)

    def test_proof_jpeg_only(self):
        with patch.object(awb, "_tracking", return_value=awb._parse_tracking(FAKE_XML,"261103007")), \
             patch.object(awb, "_access_token", return_value="a"*32), \
             patch.object(awb, "_get_xml", return_value=b'<DeliveryProof><Result Description="SUCCEED"/><ImgData Img="YWJj"/></DeliveryProof>'):
            with self.assertRaises(awb.ProviderError):
                awb._proof_bytes("261103007", "drs")

    def test_permission_gate_before_csrf(self):
        type(self).permission = False
        with patch.object(awb, "_enabled", return_value=True):
            r = self.client.post("/api/awb/track", json={"awb_no": "261103007"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json["error"], "ACCESS_DENIED")

    def test_credentials_from_private_mount(self):
        with tempfile.TemporaryDirectory() as directory:
            p = Path(directory)
            (p/"marker_awb_uid").write_text("synthetic_uid", encoding="utf-8")
            (p/"marker_awb_password").write_text("synthetic_pwd", encoding="utf-8")
            for f in p.iterdir(): f.chmod(0o600)
            with patch.object(awb, "CREDENTIAL_ROOT", p):
                with patch.dict(os.environ, {"SBI_AWB_TRACKING_ENABLED": "1"}):
                    res = self.client.get("/api/awb/status")
                    self.assertIs(res.json["ready"], True)
                    self.assertNotIn("synthetic", res.get_data(as_text=True))
            (p/"marker_awb_password").chmod(0o644)
            with patch.object(awb, "CREDENTIAL_ROOT", p):
                with patch.dict(os.environ, {"SBI_AWB_TRACKING_ENABLED": "1"}):
                    self.assertIs(self.client.get("/api/awb/status").json["ready"], False)

    def test_limit(self):
        for _ in range(awb.MAX_REQUESTS_PER_MIN):
            self.assertTrue(awb._limit("synthetic-uid"))
        self.assertFalse(awb._limit("synthetic-uid"))

    def test_https_fixed_provider(self):
        self.assertEqual(awb.API_HOST, "https://crm.markerp.in")
        self.assertTrue(all(v[0].startswith("API_") for v in awb.ENDPOINTS.values()))


if __name__ == "__main__":
    unittest.main()
