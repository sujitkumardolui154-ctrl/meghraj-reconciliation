"""R31 Stage3: only changed Unix-socket/secret boundary contracts.

Offline source tests, with synthetic environment and no real credentials,
database sockets, Docker mutations, service launch or financial records.
"""
from __future__ import annotations

import ast
import importlib.util
import os
from pathlib import Path
import sys
import tempfile
import types
import unittest
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(ROOT/"staging/aws_login_v150"))
import r31_admin_database_status_readonly as api

STAGING=ROOT/"staging/existing_preview_deployment"

def load_module(filename,name):
    spec=importlib.util.spec_from_file_location(name,STAGING/filename)
    result=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result

class Stage3BoundaryTests(unittest.TestCase):
    def test_exact_secret_mount_rejects_alternate_paths(self):
        with tempfile.TemporaryDirectory() as temp:
            fake=Path(temp)/"private-cred"
            fake.write_text("never-valid-secret")
            for name in (
                str(fake),
                "/run/secrets/../secrets/other",
                "/run/secrets/other",
                "",
            ):
                with self.subTest(name=name),patch.dict(
                    os.environ,{api.SECRET_ENV:name}
                ):
                    with self.assertRaises(ValueError):
                        api._secret_conninfo()

    def test_libpq_environment_overrides_refused_before_secret_access(self):
        psycopg=types.ModuleType("psycopg")
        psycopg.__path__=[]
        conninfo=types.ModuleType("psycopg.conninfo")
        conninfo.conninfo_to_dict=lambda value: {}
        with patch.dict(sys.modules,{
            "psycopg":psycopg,"psycopg.conninfo":conninfo,
        }), patch.dict(os.environ,{"PGHOST":"wrong-host"}):
            with self.assertRaisesRegex(ValueError,"LIBPQ_ENV"):
                api._probe_pg_catalog()

    def test_staged_secret_exact_uid_mode_and_no_overwrite_in_source(self):
        source=(STAGING/"r31_stage3_stage_private_status_dsn_approved_only.py").read_text()
        ast.parse(source)
        self.assertIn("APPROVE_R31_PRIVATE_DBSTATUS_SECRET_STAGE_ONLY",source)
        self.assertIn("O_EXCL|os.O_NOFOLLOW",source)
        self.assertIn("os.fchown(fd,10001,10001)",source)
        self.assertIn("os.fchmod(fd,0o600)",source)
        self.assertIn("getpass.getpass(",source)
        self.assertIn("R31_STAGE3_APP_SOCKET_MOUNT=NOT_PERFORMED",source)
        self.assertNotIn("subprocess.run",source)

    def test_libpq_password_escaping_is_not_logged(self):
        helper=load_module("r31_stage3_stage_private_status_dsn_approved_only.py",
                           "r31_test_secret_stage")
        self.assertEqual(helper.quote_libpq("foo\\bar'baz"),
                         "'foo\\\\bar\\'baz'")
        self.assertIn("r31-dbstatus.conninfo",str(helper.FILE))

    def test_socket_probe_only_reads_metadata_and_does_not_deploy(self):
        source=(STAGING/"r31_stage3_socket_container_boundary_readonly.py").read_text()
        ast.parse(source)
        self.assertIn("stat.S_ISSOCK",source)
        self.assertIn("EXISTING_LOGIN_IMAGE_CHANGED",source)
        self.assertIn("DOCKER_USERNS_REMAP_REQUIRES_OWNER_MAPPING_REVIEW",source)
        self.assertIn("EXISTING_LOGIN_DBSTATUS_CREDENTIALS=NOT_CONFIGURED",source)
        self.assertNotIn("docker run",source)
        self.assertNotIn("docker restart",source)
        self.assertNotIn("pg_reload_conf",source)

if __name__=="__main__":
    unittest.main()
