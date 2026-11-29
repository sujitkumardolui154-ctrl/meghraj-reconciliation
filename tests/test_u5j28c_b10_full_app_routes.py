"""U5J.28C-B10: full private AWS app route composition, synthetic Firebase.

Uses actual staging/aws_login_v150/app.py, actual session guard and exact
SBI lookup blueprint, but mocks Firebase verification and source row values.
No external auth, DB, network, writes, or invoice finalize calls.
"""
import importlib.util
import os
from pathlib import Path
import sys
import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

ROOT = Path(__file__).resolve().parents[1]
APP_DIR = Path(os.environ.get("SBI_B10_APP_DIR", ROOT / "staging/aws_login_v150"))
MASTER_DIR = Path(os.environ.get("SBI_B10_MASTER_DIR", ROOT / "staging/invoice-gst"))
DASH_DIR = Path(os.environ.get("SBI_B10_DASH_DIR", ROOT / "dashboard_source"))
RAIL_DIR = Path(os.environ.get("SBI_B10_RAIL_DIR", ROOT / "staging/railway_public"))
for dir_ in (RAIL_DIR, DASH_DIR, MASTER_DIR, APP_DIR):
    sys.path.insert(0, str(dir_))

from dashboard_sessions import SESSION_COOKIE
import private_sbi_master_qa


def synthetic_source(sol):
    if sol == "00004":
        return {
            "status": "SOURCE_LOCATION_NOT_MAPPED_YET",
            "matched": True, "verified": False, "sol_id": sol,
            "official_name_candidate": "Synthetic unmapped branch",
            "billing_location_candidate": None,
        }
    if sol == "00022":
        return {
            "status": "SOURCE_LOCATION_CANDIDATE_UNVERIFIED",
            "matched": True, "verified": False, "sol_id": sol,
            "official_name_candidate": "Synthetic mapped branch",
            "billing_location_candidate": "Synthetic available billing location",
        }
    return {
        "status": "SOURCE_SOL_NOT_YET_IN_MASTER",
        "matched": False, "verified": False,
        "billing_location_candidate": None,
    }


# Force only read-only, opt-in module registration for the isolated test app.
# Never enable invoice_gst, credit_note, DB, financial apply or finalization.
for key in (
    "SBI_R31_PRIVATE_STAGING_ENABLED",
    "SBI_PRIVATE_REPORTS_QA_ENABLED",
    "SBI_INVOICE_GST_ENABLED",
    "SBI_CREDIT_NOTE_ENABLED",
    "SBI_INVOICE_GST_DATABASE_URL",
    "SBI_INVOICE_GST_FINALIZE_ENABLED",
    "SBI_CREDIT_NOTE_FINALIZE_ENABLED",
):
    os.environ.pop(key, None)
os.environ["SBI_PRIVATE_INVOICE_UI_ENABLED"] = "1"
os.environ["SBI_PRIVATE_SBI_MASTER_LOOKUP_ENABLED"] = "1"

LOOKUP_MOCK = Mock(side_effect=synthetic_source)
with patch.object(private_sbi_master_qa, "read_source_mapping", LOOKUP_MOCK):
    app_path = APP_DIR / "app.py"
    spec = importlib.util.spec_from_file_location("u5j28c_b10_private_app", app_path)
    app_module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(app_module)
app = app_module.app
app.config["TESTING"] = True


class B10ActualFlaskApp(unittest.TestCase):
    def setUp(self):
        LOOKUP_MOCK.reset_mock(side_effect=True)
        LOOKUP_MOCK.side_effect = synthetic_source
        self.client = app.test_client()

    def req(self, path, claims=None, *, uid="qa-owner-a",
            user_uid=None, disabled=False, invalid_cookie=False):
        self.client.set_cookie(
            SESSION_COOKIE, "synthetic-qa-session",
            domain="localhost", secure=True, httponly=True,
        )
        user = SimpleNamespace(
            uid=uid if user_uid is None else user_uid,
            disabled=disabled,
            custom_claims=claims if claims is not None else {"dil_dashboard": True},
        )
        if invalid_cookie:
            verify = patch(
                "dashboard_sessions.auth.verify_session_cookie",
                side_effect=ValueError("invalid synthetic cookie"),
            )
        else:
            verify = patch(
                "dashboard_sessions.auth.verify_session_cookie",
                return_value={"uid": uid},
            )
        with (
            patch("dashboard_sessions.firebase_app", return_value=None),
            verify,
            patch("dashboard_sessions.auth.get_user", return_value=user),
        ):
            return self.client.get(path, base_url="https://localhost")

    def test_flat_qa_app_layout_resolves_private_ui_mount(self):
        # Extract the pure asset resolver to test the exact flat layout
        # without changing the running Flask app, env or user data.
        import ast
        import tempfile
        tree = ast.parse((APP_DIR / "app.py").read_text())
        nodes = [
            node for node in tree.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "_resolve_ui_root"
        ]
        self.assertEqual(len(nodes), 1)
        resolver_ast = ast.Module(body=nodes, type_ignores=[])
        ast.fix_missing_locations(resolver_ast)
        scope = {"Path": Path}
        exec(compile(resolver_ast, "<qa-ui-root-resolver>", "exec"), scope)
        resolve = scope["_resolve_ui_root"]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            app_folder = root / "qa-app"
            mount = root / "qa-dash"
            app_folder.mkdir()
            mount.mkdir()
            (mount / "index.html").write_text("<p>synthetic qa</p>")
            self.assertEqual(
                resolve(app_folder / "app.py", qa_mount=mount),
                mount,
            )
            (app_folder / "index.html").write_text("<p>sealed app</p>")
            self.assertEqual(
                resolve(app_folder / "app.py", qa_mount=mount),
                app_folder,
            )

    def test_missing_all_ui_asset_roots_fails_closed(self):
        import ast
        import tempfile
        code = ast.parse((APP_DIR / "app.py").read_text())
        fn = next(
            node for node in code.body
            if isinstance(node, ast.FunctionDef)
            and node.name == "_resolve_ui_root"
        )
        isolated_ast = ast.Module(body=[fn], type_ignores=[])
        ast.fix_missing_locations(isolated_ast)
        scope = {"Path": Path}
        exec(compile(isolated_ast, "<qa-ui-root-resolver>", "exec"), scope)
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            with self.assertRaisesRegex(
                RuntimeError, "PRIVATE_DASHBOARD_ASSETS_NOT_FOUND"
            ):
                scope["_resolve_ui_root"](
                    root / "qa-app" / "app.py", qa_mount=root / "qa-dash"
                )

    def test_route_registered_on_actual_aws_app_not_legacy_fallback(self):
        matching = [
            str(rule) for rule in app.url_map.iter_rules()
            if rule.rule == "/api/invoice-gst/source-branch"
        ]
        self.assertEqual(matching, ["/api/invoice-gst/source-branch"])
        self.assertFalse(
            any("POST" in rule.methods for rule in app.url_map.iter_rules()
                if rule.rule == "/api/invoice-gst/source-branch")
        )

    def test_anonymous_denied_at_session_layer(self):
        response = self.client.get(
            "/api/invoice-gst/source-branch?sol=00022",
            base_url="https://localhost",
        )
        self.assertEqual(response.status_code, 401)
        LOOKUP_MOCK.assert_not_called()

    def test_invalid_session_denied(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=00022",
            {"dil_dashboard": True, "sbi_report_viewer": True},
            invalid_cookie=True,
        )
        self.assertEqual(response.status_code, 401)
        LOOKUP_MOCK.assert_not_called()

    def test_dashboard_only_denied_and_no_source_read(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=00022",
            {"dil_dashboard": True},
        )
        self.assertEqual(response.status_code, 403)
        LOOKUP_MOCK.assert_not_called()

    def test_disabled_or_uid_mismatch_denied(self):
        path = "/api/invoice-gst/source-branch?sol=00022"
        authorized = {"dil_dashboard": True, "sbi_report_viewer": True}
        for kwargs in ({"disabled": True}, {"user_uid": "qa-owner-b"}):
            self.client.delete_cookie(SESSION_COOKIE, domain="localhost")
            response = self.req(path, authorized, **kwargs)
            self.assertEqual(response.status_code, 403)
        LOOKUP_MOCK.assert_not_called()

    def test_report_viewer_gets_unverified_source_not_invoice_approval(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=00022",
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(
            response.json["billing_location_candidate"],
            "Synthetic available billing location",
        )
        self.assertFalse(response.json["verified"])
        self.assertFalse(response.json["selectable_for_invoice"])
        self.assertFalse(response.json["financial_execution_enabled"])
        LOOKUP_MOCK.assert_called_once_with("00022")

    def test_creator_gets_unmapped_future_eligible_source(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=00004",
            {"dil_dashboard": True, "sbi_invoice_creator": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json["matched"])
        self.assertIsNone(response.json["billing_location_candidate"])
        self.assertFalse(response.json["selectable_for_invoice"])

    def test_unknown_future_sol_not_marked_inactive(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=99999",
            {"dil_dashboard": True, "sbi_invoice_creator": True},
        )
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.json["matched"])
        self.assertEqual(response.json["status"], "SOURCE_SOL_NOT_YET_IN_MASTER")

    def test_invalid_sol_not_sent_to_source(self):
        response = self.req(
            "/api/invoice-gst/source-branch?sol=22",
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 400)
        LOOKUP_MOCK.assert_not_called()

    def test_financial_routes_stay_disabled_without_db_connection(self):
        response = self.req(
            "/api/invoice-gst/branches?search=00022",
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["error"], "INVOICE_GST_FEATURE_NOT_ENABLED")
        LOOKUP_MOCK.assert_not_called()

    def test_missing_private_mount_is_503(self):
        LOOKUP_MOCK.side_effect = private_sbi_master_qa.SourceMasterUnavailable(
            "PRIVATE_SBI_MASTER_NOT_CONNECTED"
        )
        response = self.req(
            "/api/invoice-gst/source-branch?sol=00022",
            {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["error"], "PRIVATE_SBI_MASTER_NOT_CONNECTED")

    def test_financial_lock_environment_unset(self):
        for key in (
            "SBI_INVOICE_GST_ENABLED",
            "SBI_INVOICE_GST_FINALIZE_ENABLED",
            "SBI_CREDIT_NOTE_FINALIZE_ENABLED",
            "SBI_INVOICE_GST_DATABASE_URL",
        ):
            self.assertNotEqual(os.environ.get(key), "1", key)
        health = self.req(
            "/healthz", {"dil_dashboard": True, "sbi_report_viewer": True},
        )
        self.assertEqual(health.status_code, 200)
        self.assertIs(health.json["financial_execution_enabled"], False)

    @unittest.skipUnless(
        os.environ.get("SBI_PRIVATE_SBI_MASTER_XLSX"),
        "Only on AWS: pinned real master not mounted in CI",
    )
    def test_actual_pinned_master_via_same_authenticated_route(self):
        # This calls the private readonly source reader, *not* Firebase/DB.
        LOOKUP_MOCK.side_effect = private_sbi_master_qa.read_source_mapping
        for sol, expected in (
            ("00004", "SOURCE_LOCATION_NOT_MAPPED_YET"),
            ("00022", "SOURCE_LOCATION_CANDIDATE_UNVERIFIED"),
        ):
            response = self.req(
                "/api/invoice-gst/source-branch?sol=" + sol,
                {"dil_dashboard": True, "sbi_report_viewer": True},
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json["status"], expected)
            self.assertFalse(response.json["verified"])
            self.assertFalse(response.json["selectable_for_invoice"])


if __name__ == "__main__":
    unittest.main()
