"""B9 integrated private Flask/Firebase-session lookup acceptance (synthetic).

Real Firebase passwords, tokens and credentials are never used. Exercise the
ACTUAL install_sessions before_request hook with locally mocked Firebase
identity. The optional AWS test uses the pinned actual SBI master read-only.
"""
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask, g

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = Path(os.environ.get("SBI_B9_APP_DIR", ROOT / "staging/aws_login_v150"))
MASTER_DIR = Path(os.environ.get("SBI_B9_MASTER_DIR", ROOT / "staging/invoice-gst"))
DASH_DIR = Path(os.environ.get("SBI_B9_DASH_DIR", ROOT / "dashboard_source"))
for d in (APP_DIR, MASTER_DIR, DASH_DIR):
    sys.path.insert(0, str(d))

from dashboard_sessions import SESSION_COOKIE, install_sessions
from sbi_report_access import can_view_report
from private_sbi_master_qa import (
    SourceMasterUnavailable,
    create_private_sbi_master_lookup_blueprint,
    read_source_mapping,
)


def synthetic_source(sol):
    if sol == "00004":
        return {
            "status": "SOURCE_LOCATION_NOT_MAPPED_YET",
            "matched": True, "verified": False,
            "sol_id": sol,
            "official_name_candidate": "SYNTHETIC A",
            "billing_location_candidate": None,
        }
    if sol == "00022":
        return {
            "status": "SOURCE_LOCATION_CANDIDATE_UNVERIFIED",
            "matched": True, "verified": False,
            "sol_id": sol,
            "official_name_candidate": "SYNTHETIC B",
            "billing_location_candidate": "Synthetic reference office",
        }
    return {
        "status": "SOURCE_SOL_NOT_YET_IN_MASTER",
        "matched": False, "verified": False,
        "billing_location_candidate": None,
    }


def make_test_app(provider):
    app = Flask("u5j28c_b9_private_qa")
    install_sessions(app)

    def read_allowed():
        return can_view_report(
            getattr(g, "dil_user", None),
            getattr(g, "dil_identity", None),
        )

    def create_allowed():
        user = getattr(g, "dil_user", None)
        identity = getattr(g, "dil_identity", None)
        if user is None or not isinstance(identity, dict):
            return False
        claims = getattr(user, "custom_claims", None)
        return (
            getattr(user, "disabled", True) is False
            and getattr(user, "uid", None) == identity.get("uid")
            and isinstance(claims, dict)
            and claims.get("dil_dashboard") is True
            and claims.get("sbi_invoice_creator") is True
        )

    app.register_blueprint(
        create_private_sbi_master_lookup_blueprint(
            can_read=read_allowed,
            can_create=create_allowed,
            source_lookup=provider,
        )
    )
    return app


class B9AuthenticatedSourceAcceptance(unittest.TestCase):
    def setUp(self):
        self.lookups = []
        def source(sol):
            self.lookups.append(sol)
            return synthetic_source(sol)
        self.app = make_test_app(source)
        self.client = self.app.test_client()

    def call(self, path, claims, *, session_uid="qa-owner-a",
             user_uid=None, disabled=False, invalid_cookie=False):
        self.client.set_cookie(
            SESSION_COOKIE, "synthetic-qa-cookie",
            domain="localhost", secure=True, httponly=True,
        )
        user = SimpleNamespace(
            uid=session_uid if user_uid is None else user_uid,
            disabled=disabled, custom_claims=claims,
        )
        if invalid_cookie:
            verify = patch(
                "dashboard_sessions.auth.verify_session_cookie",
                side_effect=ValueError("invalid synthetic session"),
            )
        else:
            verify = patch(
                "dashboard_sessions.auth.verify_session_cookie",
                return_value={"uid": session_uid},
            )
        with (
            patch("dashboard_sessions.firebase_app", return_value=None),
            verify,
            patch("dashboard_sessions.auth.get_user", return_value=user),
        ):
            return self.client.get(path, base_url="https://localhost")

    @staticmethod
    def path(sol="00022"):
        return "/api/invoice-gst/source-branch?sol=" + sol

    def test_anonymous_get_401_before_source_access(self):
        response = self.client.get(self.path(), base_url="https://localhost")
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.lookups, [])

    def test_invalid_or_expired_session_401_before_source_access(self):
        response = self.call(
            self.path(),
            {"dil_dashboard": True, "sbi_report_viewer": True},
            invalid_cookie=True,
        )
        self.assertEqual(response.status_code, 401)
        self.assertEqual(self.lookups, [])

    def test_signed_in_dashboard_only_403(self):
        response = self.call(self.path(), {"dil_dashboard": True})
        self.assertEqual(response.status_code, 403)
        self.assertEqual(
            response.json["error"], "INVOICE_BRANCH_LOOKUP_PERMISSION_REQUIRED"
        )
        self.assertEqual(self.lookups, [])

    def test_disabled_dashboard_identity_403(self):
        response = self.call(
            self.path(),
            {"dil_dashboard": True, "sbi_report_viewer": True},
            disabled=True,
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.lookups, [])

    def test_forged_uid_mismatch_403(self):
        response = self.call(
            self.path(),
            {"dil_dashboard": True, "sbi_report_viewer": True},
            session_uid="qa-owner-a", user_uid="qa-owner-b",
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(self.lookups, [])

    def test_signed_in_report_viewer_can_read_unverified_candidate(self):
        response = self.call(
            self.path(),
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.lookups, ["00022"])
        self.assertEqual(
            response.json["billing_location_candidate"],
            "Synthetic reference office",
        )
        self.assertFalse(response.json["verified"])
        self.assertFalse(response.json["selectable_for_invoice"])
        self.assertFalse(response.json["financial_execution_enabled"])
        self.assertIn("no-store", response.headers["Cache-Control"])

    def test_signed_in_invoice_creator_can_read_but_not_finalize(self):
        response = self.call(
            self.path("00004"),
            {"dil_dashboard": True, "sbi_invoice_creator": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["matched"])
        self.assertIsNone(response.json["billing_location_candidate"])
        self.assertFalse(response.json["selectable_for_invoice"])

    def test_invalid_sol_no_source_lookup_even_when_authorized(self):
        response = self.call(
            self.path("004"),
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.lookups, [])

    def test_unavailable_master_503_no_fallback_verification(self):
        app = make_test_app(
            lambda _: (_ for _ in ()).throw(
                SourceMasterUnavailable("PRIVATE_SBI_MASTER_NOT_CONNECTED")
            )
        )
        client = app.test_client()
        client.set_cookie(
            SESSION_COOKIE, "synthetic-qa-cookie",
            domain="localhost", secure=True,
        )
        user = SimpleNamespace(
            uid="qa-owner-a", disabled=False,
            custom_claims={"dil_dashboard": True, "sbi_invoice_creator": True},
        )
        with (
            patch("dashboard_sessions.firebase_app", return_value=None),
            patch(
                "dashboard_sessions.auth.verify_session_cookie",
                return_value={"uid": "qa-owner-a"},
            ),
            patch("dashboard_sessions.auth.get_user", return_value=user),
        ):
            response = client.get(self.path(), base_url="https://localhost")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(
            response.json["error"], "PRIVATE_SBI_MASTER_NOT_CONNECTED"
        )

    def test_no_write_or_unverified_branch_select_in_code(self):
        src = (APP_DIR / "private_sbi_master_qa.py").read_text()
        for forbidden in (
            "INSERT INTO", "UPDATE sbi_", "DELETE FROM", "psycopg",
            "firestore", "create_session_cookie",
        ):
            self.assertNotIn(forbidden, src)
        ui = (DASH_DIR / "invoice_gst_ui.js").read_text()
        self.assertIn("Not invoice-verified", ui)
        self.assertIn("selectable_for_invoice!==false", ui)
        self.assertNotIn("new Option(candidate", ui)
        app = (APP_DIR / "app.py").read_text()
        self.assertIn('SBI_PRIVATE_SBI_MASTER_LOOKUP_ENABLED', app)
        self.assertIn('SBI_PRIVATE_INVOICE_UI_ENABLED', app)

    @unittest.skipUnless(
        os.environ.get("SBI_PRIVATE_SBI_MASTER_XLSX"),
        "Real private source master is not mounted; synthetic CI only",
    )
    def test_authorized_real_pinned_master_no_writes(self):
        app = make_test_app(read_source_mapping)
        client = app.test_client()
        client.set_cookie(
            SESSION_COOKIE, "synthetic-qa-cookie",
            domain="localhost", secure=True,
        )
        user = SimpleNamespace(
            uid="qa-owner-a", disabled=False,
            custom_claims={"dil_dashboard": True, "sbi_report_viewer": True},
        )
        with (
            patch("dashboard_sessions.firebase_app", return_value=None),
            patch(
                "dashboard_sessions.auth.verify_session_cookie",
                return_value={"uid": "qa-owner-a"},
            ),
            patch("dashboard_sessions.auth.get_user", return_value=user),
        ):
            unmapped = client.get(self.path("00004"), base_url="https://localhost")
            mapped = client.get(self.path("00022"), base_url="https://localhost")
        self.assertEqual(unmapped.status_code, 200)
        self.assertEqual(mapped.status_code, 200)
        self.assertTrue(unmapped.json["matched"])
        self.assertIsNone(unmapped.json["billing_location_candidate"])
        self.assertTrue(mapped.json["matched"])
        self.assertTrue(mapped.json["billing_location_candidate"])
        for response in (unmapped, mapped):
            self.assertFalse(response.json["verified"])
            self.assertFalse(response.json["selectable_for_invoice"])


if __name__ == "__main__":
    unittest.main()
