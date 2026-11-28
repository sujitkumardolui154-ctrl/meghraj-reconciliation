"""R31 admin-only Database Status page: offline targeted security tests.

Fake administrator and mock pg-catalog result ONLY. No PostgreSQL, passwords,
Firebase network or AWS changes occur in these tests.
"""
from __future__ import annotations
import ast
import os
from pathlib import Path
import sys
import tempfile
import unittest
from types import SimpleNamespace
from unittest.mock import patch

from flask import Flask,g,request

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"staging/aws_login_v150"))
import r31_admin_database_status_readonly as feature

CATALOG={
    "database":"sbi_reconciliation_main",
    "source":"LIVE_POSTGRESQL_PG_CATALOG",
    "connected":True,
    "summary_objects_found":2,
    "business_data_read_grants":0,
    "business_data_write_grants":0,
    "metadata_only_role_verified":True,
    "financial_rows_accessed":False,
    "employee_record_isolation_verified":False,
    "employee_financial_reports_enabled":False,
    "central_financial_calculations_enabled":False,
    "financial_apply_locked":True,
    "production_release_blocked":True,
}
class R31DbStatusTests(unittest.TestCase):
    def setUp(self):
        self.app=Flask(__name__)
        self.app.register_blueprint(feature.db_status_readonly)
        @self.app.before_request
        def fake_auth():
            marker=request.headers.get("X-Offline-QA","admin")
            if marker=="anonymous":
                return
            g.dil_user=SimpleNamespace(
                uid="synthetic-owner",
                disabled=(marker=="disabled"),
                custom_claims={
                    "dil_dashboard":marker!="no-dashboard",
                    "dil_admin":marker=="admin",
                },
            )
        self.app.testing=True
        self.patch_env=patch.dict(os.environ,{feature.FLAG:feature.FLAG_VALUE})
        self.patch_env.start()
        self.addCleanup(self.patch_env.stop)

    def request(self,path=feature.STATUS_ROUTE,method="GET",headers=None):
        with self.app.test_client() as cl:
            return cl.open(path,method=method,headers=headers or {})

    def test_admin_only_real_connection_result_is_mocked_not_hardcoded(self):
        with patch.object(feature,"_probe_pg_catalog",return_value=CATALOG) as pg:
            data=self.request()
        self.assertEqual(data.status_code,200)
        self.assertEqual(data.json,CATALOG)
        pg.assert_called_once_with()

    def test_dedicated_status_role_has_no_business_or_inherited_privileges(self):
        # pg_catalog result is synthetic; actual DB auth remains NOT TESTED.
        valid=(True,1,2,0,0,0,False,0,0,0)
        self.assertEqual(feature._validate_catalog_row(valid),2)
        for index,changed in (
            (0,False),  # Wrong connection or not read-only
            (1,0),      # Superuser, BYPASSRLS, or unapproved role flags
            (2,1),      # Summary schema contract changed
            (3,1),      # Any business table read grant
            (4,1),      # Any business table write grant
            (5,1),      # Any business schema CREATE grant
            (6,True),   # Database CREATE privilege
            (7,1),      # Any role membership/inherited grants
            (8,1),      # Sequence USAGE or SELECT
            (9,1),      # Callable business SECURITY DEFINER function
        ):
            with self.subTest(index=index),self.assertRaises(ValueError):
                bad=list(valid)
                bad[index]=changed
                feature._validate_catalog_row(tuple(bad))

    def test_existing_broad_report_reader_is_not_used_as_admin_status_secret(self):
        self.assertEqual(feature.READER,"sbi_r31_dbstatus_login")
        self.assertNotEqual(feature.READER,"sbi_pr129_report_login")
        self.assertEqual(feature.SOCKET,"/var/run/postgresql")

    def test_missing_unprivileged_disabled_sessions_never_trigger_pg(self):
        with patch.object(feature,"_probe_pg_catalog") as pg:
            for marker in ("anonymous","no-dashboard","employee","disabled"):
                with self.subTest(marker=marker):
                    response=self.request(headers={"X-Offline-QA":marker})
                    self.assertEqual(response.status_code,403)
            pg.assert_not_called()

    def test_feature_disabled_blocks_all_probes(self):
        os.environ.pop(feature.FLAG,None)
        with patch.object(feature,"_probe_pg_catalog") as pg:
            self.assertEqual(self.request().status_code,503)
            self.assertEqual(self.request(feature.PAGE_ROUTE).status_code,503)
            pg.assert_not_called()

    def test_failure_is_observable_and_never_fake_online(self):
        with patch.object(feature,"_probe_pg_catalog",side_effect=ValueError(
            "secret=DO_NOT_LEAK pgconninfo=DO_NOT_LEAK"
        )) as pg:
            response=self.request()
        self.assertEqual(response.status_code,503)
        self.assertFalse(response.json["connected"])
        self.assertTrue(response.json["financial_apply_locked"])
        self.assertNotIn("DO_NOT_LEAK",str(response.json))
        pg.assert_called_once_with()

    def test_owner_forgery_or_any_query_param_rejected_before_pg(self):
        with patch.object(feature,"_probe_pg_catalog") as pg:
            for path,headers in (
                (feature.STATUS_ROUTE+"?owner_uid=arbitrary",{}),
                (feature.STATUS_ROUTE+"?pg_role=postgres",{}),
                (feature.STATUS_ROUTE,{"X-Pg-Role":"postgres"}),
                (feature.STATUS_ROUTE,{"X-Owner-Uid":"arbitrary"}),
            ):
                with self.subTest(path=path,headers=headers):
                    r=self.request(path,headers=headers)
                    self.assertEqual(r.status_code,400)
            pg.assert_not_called()

    def test_get_only_page_and_json(self):
        for path in (feature.STATUS_ROUTE,feature.PAGE_ROUTE):
            for method in ("HEAD","OPTIONS","POST","PUT","PATCH","DELETE"):
                with self.subTest(path=path,method=method):
                    self.assertEqual(self.request(path,method=method).status_code,405)

    def test_admin_page_renders_conservative_status_only(self):
        r=self.request(feature.PAGE_ROUTE)
        self.assertEqual(r.status_code,200)
        self.assertIn(b"Database Status",r.data)
        self.assertIn(b"NOT VERIFIED",r.data)
        self.assertIn(b"Financial Apply: LOCKED",r.data)
        self.assertIn("frame-ancestors 'none'",
                      r.headers["Content-Security-Policy"])
        self.assertNotIn("'unsafe-inline'",r.headers["Content-Security-Policy"])
        self.assertIn("'sha256-",r.headers["Content-Security-Policy"])

    def test_secret_path_and_file_permissions_fail_closed(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"fake"
            p.write_text("dbname=sbi_reconciliation_main")
            with patch.dict(os.environ,{feature.SECRET_ENV:str(p)}):
                with self.assertRaises(ValueError):
                    feature._secret_conninfo()
        with patch.dict(os.environ,{feature.SECRET_ENV:"/run/secrets/../unsafe"}):
            with self.assertRaises(ValueError):
                feature._secret_conninfo()

    def test_catalog_uses_no_financial_table_select(self):
        sql=feature.CATALOG_SQL
        self.assertIn("pg_catalog.pg_class",sql)
        self.assertIn("has_any_column_privilege(current_user,r.oid,'SELECT')",sql)
        self.assertNotIn("FROM sbi.invoice_financial_summary",sql)
        self.assertNotIn("FROM sbi.payment_financial_summary",sql)
        src=(ROOT/"staging/aws_login_v150/r31_admin_database_status_readonly.py").read_text()
        self.assertIn('cur.execute("BEGIN TRANSACTION READ ONLY")',src)
        self.assertIn('cur.execute("ROLLBACK")',src)
        imports=set()
        for node in ast.walk(ast.parse(src)):
            if isinstance(node,ast.Import):
                imports.update(a.name for a in node.names)
            if isinstance(node,ast.ImportFrom) and node.module:
                imports.add(node.module)
        self.assertNotIn("payment_received_ledger",imports)
        self.assertNotIn("payment_evidence_upload",imports)

    def test_page_uses_existing_caddy_routing_no_proxy_change(self):
        source=(ROOT/"staging/aws_login_v150/Caddyfile.workspace").read_text()
        self.assertIn("/control-tower/*",source)
        self.assertTrue(feature.PAGE_ROUTE.startswith("/control-tower/"))
        self.assertTrue(feature.STATUS_ROUTE.startswith("/control-tower/api/"))

    def test_metadata_only_probe_refuses_legacy_report_reader_grants(self):
        # This is a source-only assertion, not a real database test.
        self.assertIn("WHERE c.relkind IN ('r','p','v','m','f')",
                      feature.CATALOG_SQL)
        self.assertIn("pg_catalog.pg_auth_members",feature.CATALOG_SQL)
        self.assertIn("has_sequence_privilege(current_user,c.oid,'USAGE')",
                      feature.CATALOG_SQL)
        self.assertIn("has_function_privilege(current_user,p.oid,'EXECUTE')",
                      feature.CATALOG_SQL)
        self.assertIn("has_database_privilege(current_user,current_database(),'CREATE')",
                      feature.CATALOG_SQL)
        self.assertEqual(feature.READER,"sbi_r31_dbstatus_login")

    def test_permanent_image_omits_qa_pg_writers(self):
        image=(ROOT/"staging/aws_login_v150/Dockerfile.r31_permanent_admin_db_status_candidate").read_text()
        self.assertIn("COPY staging/aws_login_v150/r31_admin_database_status_readonly.py",image)
        for forbidden in (
            "COPY staging/aws_login_v150/r31_db_r31_owner_source_adapter.py",
            "COPY staging/aws_login_v150/r31_db_r31_owner_report_adapter.py",
            "COPY staging/aws_login_v150/r31_inplace_single_route_qa.py",
            "COPY staging/aws_login_v150/r31_stage_blueprint.py",
        ):
            self.assertNotIn(forbidden,image)

    def test_permanent_status_flag_disallows_broad_qa_runtime_flags(self):
        app=(ROOT/"staging/aws_login_v150/app.py").read_text()
        self.assertIn("R31_DB_STATUS_UNAPPROVED_MULTIFEATURE_FLAGS",app)
        self.assertIn('"SBI_R31_PRIVATE_STAGING_ENABLED"',app)
        self.assertIn('"SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED"',app)

    def test_default_off_app_registration(self):
        app=(ROOT/"staging/aws_login_v150/app.py").read_text()
        self.assertIn('os.environ.get("SBI_R31_DB_STATUS_ENABLED")',app)
        self.assertIn("app.register_blueprint(db_status_readonly)",app)
        self.assertIn("financial_data_connected=False",app)
        self.assertIn("financial_execution_enabled=False",app)

if __name__=="__main__":
    unittest.main()
