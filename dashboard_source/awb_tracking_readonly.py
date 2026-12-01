"""Read-only Mark Express AWB tracking gateway.

Provider protocol: TrackingAPI_Guide.pdf (user-supplied).
Never embed API credentials or tokens in browser code, logs, URLs exposed to clients,
or GitHub. Do not mount into a live service before private QA approval.
"""
from __future__ import annotations

import base64
import binascii
from collections import deque
from pathlib import Path
import os
import re
import stat
import threading
import time

import requests
from defusedxml import ElementTree as SafeXML
from flask import Blueprint, Response, g, jsonify, request
from dashboard_sessions import csrf_valid

API_HOST = "https://crm.markerp.in"
AWB = re.compile(r"[A-Z0-9-]{6,24}\Z")
TOKEN = re.compile(r"[A-Fa-f0-9]{32}\Z")
IMAGE_ID = re.compile(r"[A-Za-z0-9_-]{1,128}\Z")
MAX_XML = 512 * 1024
MAX_IMAGE = 5 * 1024 * 1024
MAX_TRACK_EVENTS = 200
MAX_REQUESTS_PER_MIN = 12
CREDENTIAL_ROOT = Path("/run/secrets")
ENDPOINTS = {
    "drs": ("API_DRS.aspx", "DRSImgID"),
    "pod": ("API_POD.aspx", "PODImgID"),
    "signature": ("API_DigitalSignature.aspx", "DigitalSignImgID"),
}
_http = requests.Session()
_http.trust_env = False
_token_cache = {"value": None, "expires": 0.0}
_lock = threading.RLock()
_rate = {}


class ProviderError(Exception):
    """Opaque errors only: never include provider response or URL."""


def _error(name, code):
    reply = jsonify(ok=False, error=name)
    reply.status_code = code
    reply.headers["Cache-Control"] = "no-store"
    return reply


def _approved_path(value, fallback):
    # Accept only filenames in the approved read-only secret mount.
    name = value or fallback
    if not re.fullmatch(r"[a-zA-Z0-9_.-]{1,80}", name):
        raise ProviderError("CREDENTIALS_NOT_CONFIGURED")
    return CREDENTIAL_ROOT / name


def _read_secret(value, fallback):
    path = _approved_path(value, fallback)
    try:
        st = path.stat()
        if not stat.S_ISREG(st.st_mode) or stat.S_IMODE(st.st_mode) & 0o007:
            raise ProviderError("CREDENTIALS_NOT_CONFIGURED")
        secret = path.read_text(encoding="utf-8").strip()
    except (OSError, UnicodeError):
        raise ProviderError("CREDENTIALS_NOT_CONFIGURED") from None
    if not 4 <= len(secret) <= 256 or any(ord(c) < 33 for c in secret):
        raise ProviderError("CREDENTIALS_NOT_CONFIGURED")
    return secret


def _enabled():
    return os.getenv("SBI_AWB_TRACKING_ENABLED", "0") == "1"


def _credentials():
    if not _enabled():
        raise ProviderError("API_NOT_ENABLED")
    return (
        _read_secret(os.getenv("MARKER_AWB_UID_SECRET"), "marker_awb_uid"),
        _read_secret(os.getenv("MARKER_AWB_PASSWORD_SECRET"), "marker_awb_password"),
    )


def _get_xml(endpoint, params):
    # No arbitrary URLs or redirects, transport must be TLS verified.
    if endpoint not in {"API_Token.aspx", "API_Tracking.aspx",
                        "API_DRS.aspx", "API_POD.aspx", "API_DigitalSignature.aspx"}:
        raise ProviderError("INVALID_ENDPOINT")
    response = None
    try:
        response = _http.get(
            API_HOST + "/" + endpoint,
            params=params,
            timeout=(5, 15),
            allow_redirects=False,
            stream=True,
            headers={"Accept": "application/xml,text/xml,text/plain"},
        )
        if response.status_code != 200 or response.is_redirect:
            raise ProviderError("PROVIDER_UNAVAILABLE")
        data = bytearray()
        for part in response.iter_content(chunk_size=8192):
            data.extend(part)
            if len(data) > MAX_XML if endpoint not in
                    {"API_DRS.aspx","API_POD.aspx","API_DigitalSignature.aspx"} else len(data) > (MAX_IMAGE * 2):
                raise ProviderError("RESPONSE_TOO_LARGE")
        return bytes(data)
    except (requests.exceptions.RequestException, OSError):
        raise ProviderError("PROVIDER_UNAVAILABLE") from None
    finally:
        if response is not None:
            response.close()


def _access_token():
    with _lock:
        now = time.monotonic()
        if _token_cache["value"] and now < _token_cache["expires"]:
            return _token_cache["value"]
        uid, pwd = _credentials()
        raw = _get_xml("API_Token.aspx", {"UID": uid, "PWD": pwd})
        try:
            token = raw.decode("ascii").strip()
        except UnicodeError:
            raise ProviderError("INVALID_TOKEN_RESPONSE") from None
        if not TOKEN.fullmatch(token):
            raise ProviderError("INVALID_TOKEN_RESPONSE")
        _token_cache.update(value=token, expires=now + 165 * 60)
        return token


def _node_data(node, fields):
    return {name: (node.get(name) or "")[:250] for name in fields} if node is not None else {}


def _parse_tracking(xml, expected_awb):
    if not xml or b"<!DOCTYPE" in xml.upper() or b"<!ENTITY" in xml.upper():
        raise ProviderError("INVALID_TRACKING_RESPONSE")
    try:
        root = SafeXML.fromstring(xml)
    except Exception:
        raise ProviderError("INVALID_TRACKING_RESPONSE") from None
    if root.tag != "TrackResult":
        raise ProviderError("INVALID_TRACKING_RESPONSE")
    actual = (root.findtext("AWBNo") or "").strip().upper()
    booking = root.find("BookingData")
    declared = (booking.get("AWBNo") if booking is not None else "") or ""
    if not actual or actual != expected_awb or (declared and declared.upper() != expected_awb):
        raise ProviderError("AWB_RESPONSE_MISMATCH")
    events = [_node_data(node, ("OpType","OpDate","OpTime","EntryBy","Description"))
              for node in root.findall("TrackData")]
    if len(events) > MAX_TRACK_EVENTS:
        raise ProviderError("TRACKING_EVENTS_TOO_MANY")
    proof = root.find("DeliveryProof")
    ids = {key: (proof.get(attr) or "") if proof is not None else ""
           for key, (_, attr) in ENDPOINTS.items()}
    return {
        "awb_no": actual,
        "booking": _node_data(booking, (
            "RefNo","AWBFrom","AWBTo","AWBDate","AWBTime",
            "Product","GoodsType","SenderNM","ReceiverNM","Pcs")),
        "events": events,
        "delivery": _node_data(root.find("DeliveryData"), (
            "OpType","OpDate","OpTime","EntryBy","Receiver","Description")),
        "final": _node_data(root.find("FinalStatus"), ("Date","Description")),
        "location": _node_data(root.find("LastLocation"), ("Branch","Address","PH")),
        "proof": {kind: bool(IMAGE_ID.fullmatch(image_id))
                  for kind, image_id in ids.items()},
        "_proof_ids": ids,
    }


def _tracking(awb):
    raw = _get_xml("API_Tracking.aspx", {"Token": _access_token(), "AWBNo": awb})
    return _parse_tracking(raw, awb)


def _proof_bytes(awb, kind):
    record = _tracking(awb)
    if kind not in ENDPOINTS:
        raise ProviderError("UNKNOWN_PROOF_TYPE")
    endpoint, _ = ENDPOINTS[kind]
    image_id = record["_proof_ids"][kind]
    if not IMAGE_ID.fullmatch(image_id):
        raise ProviderError("PROOF_UNAVAILABLE")
    raw = _get_xml(endpoint, {"Token": _access_token(), "AWBNo": awb, "ID": image_id})
    if not raw or b"<!DOCTYPE" in raw.upper() or b"<!ENTITY" in raw.upper():
        raise ProviderError("INVALID_PROOF_RESPONSE")
    try:
        xml = SafeXML.fromstring(raw)
        result = xml.find("Result")
        node = xml.find("ImgData")
        if xml.tag != "DeliveryProof" or result is None or node is None:
            raise ValueError()
        if result.get("Description") != "SUCCEED":
            raise ValueError()
        encoded = node.get("Img") or ""
        if len(encoded) > (MAX_IMAGE * 4 // 3 + 128):
            raise ValueError()
        data = base64.b64decode(encoded, validate=True)
    except (ValueError, binascii.Error, Exception):
        raise ProviderError("INVALID_PROOF_RESPONSE") from None
    if not data.startswith(b"\xff\xd8\xff") or len(data) > MAX_IMAGE:
        raise ProviderError("INVALID_PROOF_RESPONSE")
    return data


def _limit(uid):
    with _lock:
        now = time.monotonic()
        if len(_rate) > 1024:
            _rate.clear()
        queue = _rate.setdefault(uid, deque())
        while queue and now - queue[0] > 60:
            queue.popleft()
        if len(queue) >= MAX_REQUESTS_PER_MIN:
            return False
        queue.append(now)
        return True


def create_awb_tracking_blueprint(authorize):
    """Install only into a reviewed authenticated Flask app.

    authorize() must return literal True and independently require a current
    session plus the specific awb_tracking_viewer permission.
    """
    bp = Blueprint("sbi_awb_tracking", __name__)

    def guard(write=False):
        if authorize() is not True:
            return _error("ACCESS_DENIED", 403)
        if write and not csrf_valid():
            return _error("CSRF_REQUIRED", 403)
        if not _enabled():
            return _error("API_NOT_ENABLED", 503)
        try:
            _credentials()
        except ProviderError:
            return _error("API_NOT_CONFIGURED", 503)
        return None

    @bp.get("/api/awb/status")
    def status():
        if authorize() is not True:
            return _error("ACCESS_DENIED", 403)
        ready = False
        try:
            _credentials()
            ready = True
        except ProviderError:
            pass
        reply = jsonify(ok=True, ready=ready, mode="READ_ONLY",
                        proof_available=ready, financial_apply="LOCKED")
        reply.headers["Cache-Control"] = "no-store"
        return reply

    @bp.post("/api/awb/track")
    def track():
        blocked = guard(write=True)
        if blocked is not None:
            return blocked
        if request.content_length is None or request.content_length > 2048 or not request.is_json:
            return _error("INVALID_REQUEST", 400)
        body = request.get_json(silent=True)
        awb = (body.get("awb_no") if isinstance(body, dict) else None)
        awb = awb.strip().upper() if isinstance(awb, str) else ""
        if not AWB.fullmatch(awb):
            return _error("INVALID_AWB", 400)
        user = getattr(g, "dil_user", None)
        if not _limit(getattr(user, "uid", "unknown")):
            return _error("RATE_LIMITED", 429)
        try:
            record = _tracking(awb)
        except ProviderError as exc:
            return _error(str(exc), 502)
        record.pop("_proof_ids", None)
        reply = jsonify(ok=True, **record)
        reply.headers["Cache-Control"] = "no-store"
        return reply

    @bp.post("/api/awb/proof")
    def proof():
        blocked = guard(write=True)
        if blocked is not None:
            return blocked
        if request.content_length is None or request.content_length > 2048 or not request.is_json:
            return _error("INVALID_REQUEST", 400)
        body = request.get_json(silent=True)
        awb = (body.get("awb_no") if isinstance(body, dict) else None)
        awb = awb.strip().upper() if isinstance(awb, str) else ""
        kind = body.get("kind") if isinstance(body, dict) else ""
        if not AWB.fullmatch(awb) or kind not in ENDPOINTS:
            return _error("INVALID_REQUEST", 400)
        user = getattr(g, "dil_user", None)
        if not _limit(getattr(user, "uid", "unknown")):
            return _error("RATE_LIMITED", 429)
        try:
            image = _proof_bytes(awb, kind)
        except ProviderError as exc:
            return _error(str(exc), 502)
        reply = Response(image, mimetype="image/jpeg")
        reply.headers["Cache-Control"] = "private, no-store"
        reply.headers["X-Content-Type-Options"] = "nosniff"
        reply.headers["Content-Disposition"] = "inline"
        return reply

    return bp
