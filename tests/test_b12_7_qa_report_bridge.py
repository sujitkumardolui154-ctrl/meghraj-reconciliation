"""B12.7 bridge offline tests: no AWS, credentials, network or financial data."""
import importlib.util
from pathlib import Path
import os
import subprocess
import tempfile
from unittest import TestCase, main, mock

BRIDGE = Path(__file__).resolve().parents[1] / "staging/aws_login_v150/b12_7_qa_report_bridge.py"
spec = importlib.util.spec_from_file_location("b12_7_bridge", BRIDGE)
bridge = importlib.util.module_from_spec(spec)
assert spec and spec.loader
spec.loader.exec_module(bridge)

class ReadOnlyBridgeTests(TestCase):
    def test_scrubs_raw_secrets_and_customer_values(self):
        output = "\n".join([
            "PGPASSWORD=example-private-value",
            "AWS_SECRET_ACCESS_KEY=example-private-value",
            "BANK_ACCOUNT_NUMBER=123456789012",
            "CUSTOMER_NAME=Sensitive Customer",
            "R31_STAGE1C_CATALOG_CHECK=COLLECTED",
            "OWNER_SCOPE_COLUMN=payments.tenant_id=NO",
            "SOURCE_SHA_INDEX_KEY=1:source_system",
        ])
        report = bridge.create_report("r31-stage1c", 0, output, "a"*64)
        body = bridge.json.dumps(report)
        for forbidden in ("PGPASSWORD", "AWS_SECRET", "BANK_ACCOUNT", "CUSTOMER_NAME", "Sensitive Customer", "123456789012"):
            self.assertNotIn(forbidden, body)
        self.assertEqual(report["safe_evidence"]["owner_columns"]["payments.tenant_id"], "NO")
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")

    def test_missing_expected_signal_cannot_pass(self):
        report = bridge.create_report("r31-stage1c", 0, "R31_STAGE1C_SCHEMA_CONTRACT=REVIEW_REQUIRED", "a"*64)
        self.assertEqual(report["execution_status"], "REVIEW")

    def test_failed_script_cannot_pass(self):
        report = bridge.create_report("r31-stage1c", 3, "R31_STAGE1C_CATALOG_CHECK=COLLECTED", "a"*64)
        self.assertEqual(report["execution_status"], "FAILED")

    def test_batch_a_safe_caddy_route_and_mount_inventory_mock(self):
        """The consolidated Batch A check never discloses raw Caddyfile or mount paths."""
        script = (Path(__file__).resolve().parents[1] /
                  "staging/aws_login_v150/b12_6_batch_a_route_rollback_readonly.sh")
        fake = '''#!/usr/bin/env python3
import json, os, sys
a=sys.argv[1:]
image="sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f"
if a[:1]==["info"]:
    print("test-docker")
elif a[:2]==["container","inspect"]:
    if a[2]=="sbi-reports-main-6d320a1d0368":
        obj={"State":{"Running":True},"Image":image,
             "Mounts":[{"RW":False,"Type":"bind","Destination":"/app/data","Source":"/private/do-not-print"}]}
    elif a[2]=="aws_lightsail-caddy-1":
        obj={"State":{"Running":True},
             "Mounts":[{"RW":False,"Type":"bind","Destination":"/etc/caddy/Caddyfile",
                        "Source":os.environ["SBI_TEST_CADDY_SOURCE"]},
                       {"RW":True,"Type":"volume","Destination":"/data","Source":"/private/token"},
                       {"RW":True,"Type":"volume","Destination":"/config","Source":"/private/secret"}]}
    else:
        sys.exit(1)
    print(json.dumps([obj]))
elif a[:2]==["image","inspect"]:
    print(json.dumps([{"Id":a[2]}]))
else:
    sys.exit(1)
'''
        with tempfile.TemporaryDirectory() as td:
            base = Path(td)
            cfg = base / "Caddyfile"
            cfg.write_text(
                "sbi-preview.13-232-241-221.sslip.io {\\n"
                "  reverse_proxy sbi-reports-main-6d320a1d0368:8080\\n"
                "  reverse_proxy /pipeline/* sbi-preview:8080\\n"
                "  header X-PRIVATE-SECRET never-print-me\\n"
                "}\\n"
            )
            binary = base / "docker"
            binary.write_text(fake)
            binary.chmod(0o700)
            env = dict(os.environ,
                       PATH=td+os.pathsep+os.environ.get("PATH",""),
                       SBI_TEST_CADDY_SOURCE=str(cfg))
            syntax = subprocess.run(["bash","-n",str(script)],
                                    capture_output=True,text=True)
            self.assertEqual(syntax.returncode,0,syntax.stderr)
            proc = subprocess.run(["bash",str(script)],env=env,
                                  capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertIn("B12_BATCH_A_CADDYFILE_READONLY_DISCOVERY=YES",proc.stdout)
            self.assertIn("B12_BATCH_A_REPORTS_UPSTREAM_TOKEN=YES",proc.stdout)
            self.assertIn("B12_BATCH_A_CADDY_MOUNT_COUNT=3",proc.stdout)
            self.assertIn("B12_BATCH_A_ROLLBACK_IMAGE_PRESENT=YES",proc.stdout)
            self.assertIn("B12_BATCH_A_EFFECTIVE_ROUTE_CERTIFICATION=NOT_GRANTED",proc.stdout)
            self.assertNotIn("never-print-me",proc.stdout+proc.stderr)
            self.assertNotIn("do-not-print",proc.stdout+proc.stderr)
            self.assertNotIn(str(cfg),proc.stdout+proc.stderr)

    def test_stage1j_sanitized_entrypoint_report(self):
        lines = [
            "R31_STAGE1J_ENTRYPOINT_METADATA=COLLECTED",
            "R31_STAGE1J_REPORTS_RUNNING=YES",
            "R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS=AWS_PHASE1_APP",
            "R31_STAGE1J_IMAGE_ENTRYPOINT_CLASS=AWS_PHASE1_APP",
            "R31_STAGE1J_ENTRYPOINT_CLASS_MATCH=YES",
            "R31_STAGE1J_ACTIVE_MODULE_BYTES=NOT_ATTESTED",
            "R31_STAGE1J_CADDY_UPSTREAM_ROUTE=NOT_TESTED",
            "R31_STAGE1J_EMPLOYEE_UID_SOL_SCOPE=NOT_TESTED",
            "R31_STAGE1J_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED",
            "SENSITIVE_DOCKER_CMD=DO_NOT_PUBLISH",
            "AUTH_COOKIE=DO_NOT_PUBLISH",
        ]
        report = bridge.create_report("r31-stage1j", 0, "\n".join(lines), "b"*64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")
        self.assertEqual(report["safe_evidence"]["signals"]["R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS"], "AWS_PHASE1_APP")
        self.assertNotIn("DO_NOT_PUBLISH", bridge.json.dumps(report))
        self.assertEqual(bridge.create_report("r31-stage1j", 0, "\n".join(lines[:-3]), "b"*64)["execution_status"], "REVIEW")
        self.assertEqual(bridge.create_report("r31-stage1j", 9, "\n".join(lines), "b"*64)["execution_status"], "FAILED")

    def test_stage1j_script_fake_docker_entrypoint_no_raw_arguments(self):
        script = Path(__file__).resolve().parents[1] / "staging/aws_login_v150/b12_7_r31_stage1j_entrypoint_readonly.sh"
        fake = '''#!/usr/bin/env python3
import json,sys
args=sys.argv[1:]
if args[:1]==["info"]:
    print("fake")
elif args[:2] == ["container","inspect"]:
    print(json.dumps([{
      "Image":"sha256:fake",
      "State":{"Running":True},
      "Config":{"Entrypoint":None,"Cmd":["gunicorn","--bind","0.0.0.0:8080","app:app","TOP_SECRET_ARG"]}
    }]))
elif args[:2] == ["image","inspect"]:
    print(json.dumps([{"Config":{
      "Entrypoint":None,"Cmd":["gunicorn","--bind","0.0.0.0:8080","app:app","TOP_SECRET_ARG"]
    }}]))
else:
    sys.exit(1)
'''
        with tempfile.TemporaryDirectory() as td:
            docker=Path(td)/"docker"
            docker.write_text(fake)
            docker.chmod(0o700)
            env=dict(os.environ, PATH=td+os.pathsep+os.environ.get("PATH",""))
            syntax=subprocess.run(["bash","-n",str(script)],capture_output=True,text=True)
            self.assertEqual(syntax.returncode,0,syntax.stderr)
            proc=subprocess.run(["bash",str(script)],env=env,capture_output=True,text=True,timeout=30)
            self.assertEqual(proc.returncode,0,proc.stderr)
            self.assertIn("R31_STAGE1J_RUNTIME_ENTRYPOINT_CLASS=AWS_PHASE1_APP",proc.stdout)
            self.assertIn("R31_STAGE1J_ENTRYPOINT_CLASS_MATCH=YES",proc.stdout)
            self.assertNotIn("TOP_SECRET_ARG",proc.stdout+proc.stderr)

    def test_stage1h_strict_safe_provenance_and_no_raw_secrets(self):
        sample = "\n".join([
            "R31_STAGE1H_METADATA=COLLECTED",
            "R31_STAGE1H_REPORTS_RUNNING=YES",
            "R31_STAGE1H_CADDY_RUNNING=YES",
            "R31_STAGE1H_IMAGE_ID_PROVENANCE=HISTORICAL_MATCH",
            "R31_STAGE1H_SOURCE_REVISION_PROVENANCE=MISSING",
            "R31_STAGE1H_QA_BASE_IMAGE=FOUND",
            "R31_STAGE1H_SHARED_DOCKER_NETWORK=YES",
            "R31_STAGE1H_REPORTS_PUBLIC_PORT=NO",
            "R31_STAGE1H_REPORTS_READONLY_FS=NO",
            "R31_STAGE1H_REPORTS_PRIVILEGED=NO",
            "R31_STAGE1H_RUNTIME_USER=HISTORICAL_NONROOT_MATCH",
            "R31_STAGE1H_DEPLOYED_SOURCE_PARITY=NOT_CERTIFIED",
            "R31_STAGE1H_BACKEND_IDENTITY_PROPAGATION=NOT_TESTED",
            "R31_STAGE1H_EFFECTIVE_TENANT_ISOLATION=NOT_TESTED",
            "R31_STAGE1H_SECURITY_CONTRACT=REVIEW_REQUIRED",
            "PGPASSWORD=never-echo",
            "DOCKER_LABELS=never-echo",
            "MOUNT_SOURCE=never-echo",
        ])
        report = bridge.create_report("r31-stage1h", 0, sample, "b" * 64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")
        self.assertEqual(report["safe_evidence"]["signals"]["R31_STAGE1H_SOURCE_REVISION_PROVENANCE"], "MISSING")
        self.assertNotIn("never-echo", bridge.json.dumps(report))
        self.assertEqual(report["production_release"], "BLOCKED")
        for incomplete in (
            "R31_STAGE1H_METADATA=COLLECTED",
            sample.replace("R31_STAGE1H_SECURITY_CONTRACT=REVIEW_REQUIRED", ""),
            sample.replace("R31_STAGE1H_REPORTS_RUNNING=YES", "R31_STAGE1H_REPORTS_RUNNING=NO"),
        ):
            self.assertEqual(bridge.create_report("r31-stage1h", 0, incomplete, "b"*64)["execution_status"], "REVIEW")
        self.assertEqual(bridge.create_report("r31-stage1h", 2, sample, "b"*64)["execution_status"], "FAILED")

    def test_stage1h_script_with_fake_local_docker_never_outputs_inspect_secrets(self):
        # No real Docker/AWS used: executable is a synthetic read-only mock.
        script = Path(__file__).resolve().parents[1] / "staging/aws_login_v150/b12_7_r31_stage1h_runtime_provenance_readonly.sh"
        fake = '''#!/usr/bin/env python3
import json, sys
args=sys.argv[1:]
if args[:1]==["info"]:
    print("synthetic-daemon")
elif args[:2]==["container","inspect"]:
    name=args[2]
    if name not in ("sbi-reports-main-6d320a1d0368","aws_lightsail-caddy-1"):
        sys.exit(1)
    is_app=name.startswith("sbi-reports")
    print(json.dumps([{
        "State":{"Running":True},
        "Image":"sha256:baec5c4ef73e3fa38b78e610e1c8dff0550483799f909f0da0ffb0245d0ef02f",
        "Config":{"Labels":{"org.opencontainers.image.revision":"1d3139b32949a9bb83ee2191858a12275220ca3b",
                             "SENSITIVE_LABEL":"never-echo"},
                  "Env":["PGPASSWORD=never-echo"],"User":"10001:10001"},
        "HostConfig":{"ReadonlyRootfs":False,"Privileged":False},
        "NetworkSettings":{"Networks":{"isolated_test":{"NetworkID":"never-echo"}},
                           "Ports":{"8080/tcp":None}},
    }]))
elif args[:2]==["image","inspect"]:
    print(json.dumps([{"Config":{"Labels":{}}}]))
else:
    sys.exit(1)
'''
        with tempfile.TemporaryDirectory() as td:
            docker = Path(td) / "docker"
            docker.write_text(fake)
            docker.chmod(0o700)
            environment = dict(os.environ, PATH=td + os.pathsep + os.environ.get("PATH", ""))
            result = subprocess.run(["bash", "-n", str(script)], capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            result = subprocess.run(["bash", str(script)], env=environment,
                                    capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("R31_STAGE1H_METADATA=COLLECTED", result.stdout)
            self.assertIn("R31_STAGE1H_IMAGE_ID_PROVENANCE=HISTORICAL_MATCH", result.stdout)
            self.assertIn("R31_STAGE1H_SOURCE_REVISION_PROVENANCE=HISTORICAL_MATCH", result.stdout)
            self.assertIn("R31_STAGE1H_DEPLOYED_SOURCE_PARITY=NOT_CERTIFIED", result.stdout)
            self.assertNotIn("never-echo", result.stdout + result.stderr)
            self.assertNotIn("PGPASSWORD", result.stdout + result.stderr)

    def test_stage1g_source_authorization_boundary_allowlist(self):
        raw = "\n".join([
            "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED",
            "R31_STAGE1G_EXPLICIT_VIEWER_CLAIMS=YES",
            "R31_STAGE1G_HELPER_SCOPE_ARG=NO",
            "R31_STAGE1G_GATEWAY_BACKEND_FORWARD=YES",
            "R31_STAGE1G_EXPLICIT_USER_UID_FORWARD=NO",
            "R31_STAGE1G_EFFECTIVE_TENANT_ISOLATION=UNVERIFIED",
            "R31_STAGE1G_DEPLOYED_SOURCE_PARITY=NOT_TESTED",
            "R31_STAGE1G_SECURITY_CONTRACT=REVIEW_REQUIRED",
            "PRODUCTION_VIEW_SQL=DO_NOT_LEAK",
            "REAL_CUSTOMER=DO_NOT_LEAK"
        ])
        report = bridge.create_report("r31-stage1g", 0, raw, "a" * 64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")
        self.assertEqual(report["safe_evidence"]["signals"]["R31_STAGE1G_HELPER_SCOPE_ARG"], "NO")
        self.assertNotIn("DO_NOT_LEAK", bridge.json.dumps(report))
        self.assertFalse(report["historical_qa_reuse_certified"])
        self.assertEqual(report["financial_apply"], "LOCKED")

    def test_stage1g_incomplete_source_audit_is_review(self):
        report = bridge.create_report("r31-stage1g", 0, "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED", "a" * 64)
        self.assertEqual(report["execution_status"], "REVIEW")
        failed = bridge.create_report("r31-stage1g", 3, "R31_STAGE1G_PINNED_SOURCE_REVIEW=COLLECTED", "a" * 64)
        self.assertEqual(failed["execution_status"], "FAILED")

    def test_stage1f_safe_lexical_view_hints(self):
        output = "\n".join([
            "CURRENT_DATABASE=sbi_reconciliation_main",
            "PG_MAJOR=16",
            "VIEW_SCOPE_HINTS=invoice_financial_summary:WHERE=false:OWNER=false:TENANT=false:SOL_BRANCH=true:FIREBASE=false:SESSION=false",
            "VIEW_SCOPE_HINTS=payment_financial_summary:WHERE=true:OWNER=true:TENANT=false:SOL_BRANCH=true:FIREBASE=false:SESSION=true",
            "R31_STAGE1F_LEXICAL_HINTS=COLLECTED",
            "R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED",
            "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=NO",
            "PRIVATE_VIEW_SQL=DO_NOT_LEAK",
            "AWS_SECRET_ACCESS_KEY=DO_NOT_LEAK",
        ])
        report=bridge.create_report("r31-stage1f",0,output,"a"*64)
        self.assertEqual(report["execution_status"],"DISCOVERY_PASS")
        self.assertEqual(len(report["safe_evidence"]["view_scope_hints"]),2)
        self.assertFalse(report["safe_evidence"]["view_scope_hints"]["invoice_financial_summary"]["owner_token"])
        self.assertTrue(report["safe_evidence"]["view_scope_hints"]["payment_financial_summary"]["session_token"])
        self.assertNotIn("DO_NOT_LEAK",bridge.json.dumps(report))
        self.assertNotIn("PRIVATE_VIEW_SQL",bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"],"NOT_GRANTED")

    def test_stage1f_incomplete_or_unapproved_safety_signal(self):
        output="R31_STAGE1F_LEXICAL_HINTS=COLLECTED"
        self.assertEqual(bridge.create_report("r31-stage1f",0,output,"a"*64)["execution_status"],"REVIEW")
        valid = "\n".join([
            "VIEW_SCOPE_HINTS=invoice_financial_summary:WHERE=true:OWNER=false:TENANT=false:SOL_BRANCH=false:FIREBASE=false:SESSION=false",
            "VIEW_SCOPE_HINTS=payment_financial_summary:WHERE=true:OWNER=false:TENANT=false:SOL_BRANCH=false:FIREBASE=false:SESSION=false",
            "R31_STAGE1F_LEXICAL_HINTS=COLLECTED",
            "R31_STAGE1F_SECURITY_CONTRACT=MANUAL_REVIEW_REQUIRED",
            "R31_STAGE1F_VIEW_DEFINITIONS_DISCLOSED=YES",
        ])
        self.assertEqual(bridge.create_report("r31-stage1f",0,valid,"a"*64)["execution_status"],"REVIEW")
        self.assertEqual(bridge.create_report("r31-stage1f",5,valid,"a"*64)["execution_status"],"FAILED")

    def test_stage1e_view_security_dependency_allowlist(self):
        rows = [
            "CURRENT_DATABASE=sbi_reconciliation_main",
            "PG_MAJOR=16",
            "VIEW_OWNER_FLAGS=invoice_financial_summary:SUPERUSER=false:BYPASSRLS=false:READER_IS_OWNER=false",
            "VIEW_OWNER_FLAGS=payment_financial_summary:SUPERUSER=false:BYPASSRLS=false:READER_IS_OWNER=false",
            "VIEW_RELATION_COUNTS=invoice_financial_summary:KNOWN=2:OTHER=4",
            "VIEW_RELATION_COUNTS=payment_financial_summary:KNOWN=1:OTHER=3",
            "VIEW_FUNCTION_DEP_COUNT=invoice_financial_summary:0",
            "VIEW_FUNCTION_DEP_COUNT=payment_financial_summary:1",
            "READER_SCHEMA_USAGE=true",
            "R31_STAGE1E_DEPENDENCY_METADATA=COLLECTED",
            "VIEW_SQL=DO_NOT_PUBLISH",
            "AWS_SECRET_ACCESS_KEY=DO_NOT_PUBLISH",
        ]
        report=bridge.create_report("r31-stage1e", 0, "\n".join(rows), "0"*64)
        self.assertEqual(report["execution_status"], "DISCOVERY_PASS")
        self.assertEqual(report["safe_evidence"]["view_relation_counts"]["payment_financial_summary"]["other"], 3)
        self.assertFalse(report["safe_evidence"]["view_owner_flags"]["invoice_financial_summary"]["reader_is_owner"])
        self.assertEqual(report["safe_evidence"]["signals"]["READER_SCHEMA_USAGE"], "true")
        self.assertNotIn("DO_NOT_PUBLISH", bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"], "NOT_GRANTED")

    def test_stage1e_missing_object_metadata_is_review(self):
        report=bridge.create_report("r31-stage1e", 0, "R31_STAGE1E_DEPENDENCY_METADATA=COLLECTED", "0"*64)
        self.assertEqual(report["execution_status"], "REVIEW")

    def test_stage1d_catalog_metadata_allowlist(self):
        rows = [
            "R31_STAGE1D_DEPENDENCY_METADATA=COLLECTED",
            "OWNER_PRIVATE_NAME=DO_NOT_LEAK",
            "PGPASSWORD=DO_NOT_LEAK",
            "RELATION_GRANTS=import_batches:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payment_source_rows:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payments:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=invoice_financial_summary:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "RELATION_GRANTS=payment_financial_summary:SELECT=true:INSERT=false:UPDATE=false:DELETE=false",
            "VIEW_OPTIONS=invoice_financial_summary:INVOKER=false:BARRIER=false",
            "VIEW_OPTIONS=payment_financial_summary:INVOKER=false:BARRIER=false",
            "POLICY_COUNT=import_batches:0",
            "POLICY_COUNT=payment_source_rows:0",
            "POLICY_COUNT=payments:0",
            "SOURCE_FK_COUNT=2",
            "TARGET_FK_COUNT=5",
            "OWNER_MAPPING_NAME_CANDIDATES_COUNT=0",
        ]
        report=bridge.create_report("r31-stage1d",0,"\n".join(rows),"f"*64)
        self.assertEqual(report["execution_status"],"DISCOVERY_PASS")
        self.assertEqual(report["safe_evidence"]["policy_counts"]["payments"],0)
        self.assertFalse(report["safe_evidence"]["access_grants"]["payments"]["insert"])
        self.assertNotIn("DO_NOT_LEAK",bridge.json.dumps(report))
        self.assertEqual(report["complete_stage_certification"],"NOT_GRANTED")

    def test_stage1d_missing_catalog_entries_is_review_not_pass(self):
        report=bridge.create_report("r31-stage1d",0,"R31_STAGE1D_DEPENDENCY_METADATA=COLLECTED","f"*64)
        self.assertEqual(report["execution_status"],"REVIEW")

    def test_index_unknown_expression_not_transmitted(self):
        safe = bridge.extract_safe("SOURCE_SHA_INDEX_KEY=1:lower(private_customer_name)")
        self.assertEqual(safe["source_sha_index_keys"], [])

    def test_public_github_destination_denied_without_put(self):
        report = bridge.create_report("r31-stage1c", 0, "R31_STAGE1C_CATALOG_CHECK=COLLECTED", "a"*64)
        with mock.patch.object(bridge, "token_from_file", return_value="test-only"), \
             mock.patch.object(bridge, "api_request", return_value={
                 "private": False, "visibility": "public",
                 "full_name": "owner/public-project", "archived": False
             }) as api:
            with self.assertRaisesRegex(RuntimeError, "REPORT_DESTINATION_NOT_PRIVATE"):
                bridge.publish_private("owner/public-project", "/not-used", report)
            self.assertEqual(api.call_count, 1)
            self.assertEqual(api.call_args.args[0], "GET")

    def test_private_github_destination_requires_explicit_token(self):
        with self.assertRaisesRegex(RuntimeError, "INVALID_PRIVATE_REPOSITORY"):
            bridge.publish_private("not_a_valid_repo", "/not-used", {})

if __name__ == "__main__":
    main()
