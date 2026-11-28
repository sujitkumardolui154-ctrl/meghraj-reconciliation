"""Offline-only R31 runtime security baseline tests; no real Docker/AWS."""
import importlib.util
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch
import hashlib

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location(
    "r31_runtime_security",
    HERE/"verify_r31_runtime_security_baseline_readonly.py",
)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def good():
    login={
        "State":{"Running":True},
        "HostConfig":{"Privileged":False,"PortBindings":{},
                      "ReadonlyRootfs":True},
        "NetworkSettings":{"Networks":{"aws_lightsail_private_web":{}}},
        "Mounts":[],
        "Image":"sha256:"+"a"*64,
    }
    pg={
        "State":{"Running":True},
        "HostConfig":{"Privileged":False,"PortBindings":{}},
        "NetworkSettings":{"Networks":{m.QA_NET:{}}},
    }
    net={"Internal":True,"Attachable":False}
    return login,pg,net

class RuntimeBaselineTests(unittest.TestCase):
    def test_exact_existing_host_and_private_db_names(self):
        self.assertEqual(m.URL,
            "https://sbi-preview.13-232-241-221.sslip.io/login")
        self.assertEqual(m.PG,"sbi-r3114-private-postgres")
        self.assertEqual(m.QA_NET,"sbi-r3114-private-isolated")

    def test_expected_isolation_passes_without_deployment(self):
        statuses=m.baseline(*good())
        self.assertEqual(statuses["pg_isolation"],
                         "PASS_PRIVATE_NO_PUBLIC_PORTS")
        self.assertEqual(statuses["login_pg_network"],
                         "SEPARATE_NO_UNAPPROVED_ATTACHMENT")
        self.assertEqual(statuses["qa_role_secrets"],
                         "NOT_MOUNTED_IN_CURRENT_LOGIN")

    def test_login_network_attach_is_refused(self):
        login,pg,net=good()
        login["NetworkSettings"]["Networks"][m.QA_NET]={}
        with self.assertRaises(m.Blocked) as e:
            m.baseline(login,pg,net)
        self.assertEqual(str(e.exception),
                         "LOGIN_ALREADY_ATTACHED_TO_QA_POSTGRES_NETWORK")

    def test_private_pg_port_published_is_refused(self):
        login,pg,net=good()
        pg["HostConfig"]["PortBindings"]={"5432/tcp":[{"HostPort":"5432"}]}
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)

    def test_secret_mount_to_login_is_refused(self):
        login,pg,net=good()
        login["Mounts"]=[{"Destination":"/run/secrets/r3114-owner-a.env"}]
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)

    def test_private_pg_network_must_remain_internal(self):
        login,pg,net=good()
        net["Internal"]=False
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)
        net["Internal"]=True
        net["Attachable"]=True
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)

    def test_unapproved_pg_external_network_is_refused(self):
        login,pg,net=good()
        pg["NetworkSettings"]["Networks"]["public"]={}
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)

    def test_privileged_login_is_refused(self):
        login,pg,net=good()
        login["HostConfig"]["Privileged"]=True
        with self.assertRaises(m.Blocked):
            m.baseline(login,pg,net)

    def test_login_public_ports_only_need_review(self):
        login,pg,net=good()
        login["HostConfig"]["PortBindings"]={"8080/tcp":[{"HostPort":"8080"}]}
        result=m.baseline(login,pg,net)
        self.assertEqual(result["login_host_ports"],"PRESENT_REVIEW_REQUIRED")

    def test_caddy_fingerprint_only_reports_drift(self):
        with patch.object(m,"cmd",return_value=b"not the original caddy"):
            self.assertEqual(m.caddy_fingerprint(),
                "DRIFT_REQUIRES_INDEPENDENT_REVIEW")

if __name__=="__main__":
    unittest.main()
