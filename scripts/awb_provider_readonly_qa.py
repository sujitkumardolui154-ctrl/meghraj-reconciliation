#!/usr/bin/env python3
"""Read-only provider acceptance check. Run ONLY on an approved private AWS host.

Disabled by default. No credentials or tokens are sent to GitHub Actions, printed,
or stored outside AWS Secrets Manager. URL-based credentials can be logged by
upstream proxies/provider: approve a safe network path before enabling.
"""
import base64
import json
import os
import re
import ssl
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET

HOST = "crm.markerp.in"
SECRET_ID = os.environ.get("AWB_QA_SECRET_ID", "sbi/awb/markerp-api.")
MAX_RESPONSE = 2_000_000
MAX_IMAGE = 10_000_000
MAX_PROOF_RESPONSE = 14_000_000

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, request, fp, code, msg, headers, newurl):
        raise ValueError("Unexpected redirect")

def fetch(path, params):
    if path not in {"API_Token.aspx", "API_Tracking.aspx", "API_POD.aspx", "API_DRS.aspx"}:
        raise ValueError("Endpoint not permitted")
    url = "https://" + HOST + "/" + path + "?" + urllib.parse.urlencode(params)
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({}),
        urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        NoRedirect())
    limit = MAX_PROOF_RESPONSE if path in {"API_POD.aspx", "API_DRS.aspx"} else MAX_RESPONSE
    with opener.open(urllib.request.Request(url, headers={"User-Agent": "SBI-AWB-Private-QA"}), timeout=12) as response:
        if response.status != 200 or urllib.parse.urlsplit(response.geturl()).hostname != HOST:
            raise ValueError("Unexpected HTTP response")
        data = response.read(limit + 1)
        if not data or len(data) > limit:
            raise ValueError("Response size exceeded")
        return data

def xml(data, expected):
    limit = MAX_PROOF_RESPONSE if expected == "DeliveryProof" else MAX_RESPONSE
    if not isinstance(data, (bytes, bytearray)) or not data or len(data) > limit:
        raise ValueError("Invalid XML payload size")
    upper = data.upper()
    if b"<!DOCTYPE" in upper or b"<!ENTITY" in upper:
        raise ValueError("DTD/entity forbidden")
    root = ET.fromstring(data)
    if root.tag != expected:
        raise ValueError("Unexpected XML")
    return root

def valid_proof(data):
    root = xml(data, "DeliveryProof")
    result = root.find("Result")
    image = root.find("ImgData")
    if result is None or result.get("Description") != "SUCCEED" or image is None:
        raise ValueError("Proof unavailable")
    encoded = image.get("Img")
    if not encoded or len(encoded) > (MAX_IMAGE * 4 // 3) + 16:
        raise ValueError("Invalid image size")
    raw = base64.b64decode(encoded, validate=True)
    if len(raw) > MAX_IMAGE or not raw.startswith(b"\xff\xd8\xff") or not raw.endswith(b"\xff\xd9"):
        raise ValueError("Invalid JPEG")
    return len(raw)

def main():
    print("AWB_QA=READ_ONLY")
    if "--dry-run" in sys.argv:
        print("HARNESS=READY_NOT_EXECUTED")
        print("PROVIDER_AUTH=NOT_TESTED")
        return 0
    if os.environ.get("AWB_QA_ENABLE") != "approved" or os.environ.get("AWB_CREDENTIAL_ROTATION_VERIFIED") != "yes":
        print("LIVE_QA=BLOCKED_APPROVAL_OR_ROTATION_REQUIRED")
        return 2
    awb = os.environ.get("AWB_QA_TEST_AWB", "")
    if not re.fullmatch(r"[A-Za-z0-9-]{5,40}", awb):
        print("LIVE_QA=BLOCKED_NO_APPROVED_TEST_AWB")
        return 2
    try:
        import boto3
        secret = json.loads(boto3.client("secretsmanager", region_name="ap-south-1").get_secret_value(SecretId=SECRET_ID)["SecretString"])
        if set(secret) != {"UID", "PWD"} or not all(isinstance(secret[k], str) and secret[k] for k in ("UID", "PWD")):
            raise ValueError("Secret schema invalid")
        token = fetch("API_Token.aspx", {"UID": secret["UID"], "PWD": secret["PWD"]}).decode("utf-8").strip().strip('"')
        if not re.fullmatch(r"[0-9A-Fa-f]{32}", token):
            raise ValueError("Invalid token response")
        print("PROVIDER_AUTH=PASS")
        root = xml(fetch("API_Tracking.aspx", {"Token": token, "AWBNo": awb}), "TrackResult")
        booking = root.find("BookingData")
        if root.findtext("AWBNo") != awb or booking is None or booking.get("AWBNo") != awb:
            raise ValueError("AWB mismatch")
        print("AWB_TRACKING=PASS")
        print("TRACKING_SCAN_COUNT=" + str(len(root.findall("TrackData"))))
        proof = root.find("DeliveryProof")
        document_pass = True
        for kind, field in (("POD", "PODImgID"), ("DRS", "DRSImgID")):
            image_id = proof.get(field) if proof is not None else None
            if not image_id:
                print(kind + "=NOT_AVAILABLE_FOR_TEST_AWB")
                document_pass = False
                continue
            endpoint = "API_POD.aspx" if kind == "POD" else "API_DRS.aspx"
            image_len = valid_proof(fetch(endpoint, {"Token": token, "AWBNo": awb, "ID": image_id}))
            print(kind + "=PASS")
            print(kind + "_JPEG_BYTES=" + str(image_len))
        print("EMPLOYEE_AUTH=NOT_TESTED")
        print("LIVE_AWB=BLOCKED")
        if not document_pass:
            print("AWB_DOCUMENT_ACCEPTANCE=INCOMPLETE")
            return 3
        print("AWB_DOCUMENT_ACCEPTANCE=PASS")
        return 0
    except Exception as exc:
        # DO NOT print URLs, exception text, response bodies, or stack traces.
        print("LIVE_QA=FAIL")
        print("ERROR_CLASS=" + type(exc).__name__)
        return 1

if __name__ == "__main__":
    sys.exit(main())
