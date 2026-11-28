"""New Stage 2 preflight-only tests. Fake Docker metadata, no live resources."""
from __future__ import annotations

import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
spec=importlib.util.spec_from_file_location(
    "r31_stage2_metadata",HERE/"verify_r31_stage2_permanent_readonly_preflight.py"
)
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)

def mocks(*,image=None,env=None,mounts=None):
    image=image or m.ROLLBACK_IMAGE
    env=(["SBI_PAYMENT_EVIDENCE_DIR=/run/payment-data"]
         if env is None else env)
    mounts=([{"Destination":"/run/payment-data","Type":"bind"}]
            if mounts is None else mounts)
    login={"State":{"Running":True},
           "Image":image,
           "HostConfig":{"Privileged":False,"ReadonlyRootfs":True,"PortBindings":{}},
           "Config":{"Env":env},"Mounts":mounts}
    return login,{"Id":m.ROLLBACK_IMAGE}

class Stage2PreflightTests(unittest.TestCase):
    def run_check(self,login,image):
        def fake_inspect(kind,name):
            self.assertEqual(kind,"container" if name=="live-login" else "image")
            return login if kind=="container" else image
        with (patch.object(m,"docker_json",side_effect=fake_inspect),
              patch.object(m,"running_login_name",return_value="live-login")):
            return m.inspect_existing_runtime()

    def test_existing_login_and_persistent_private_store_pass_metadata(self):
        self.assertTrue(self.run_check(*mocks()))

    def test_unconfigured_store_is_explicitly_not_ready(self):
        self.assertFalse(self.run_check(*mocks(env=[])))

    def test_unmounted_store_cannot_count_as_ready(self):
        self.assertFalse(self.run_check(*mocks(mounts=[])))

    def test_changed_existing_login_image_stops(self):
        with self.assertRaises(m.Stop) as err:
            self.run_check(*mocks(image="sha256:"+"b"*64))
        self.assertIn("EXISTING_LOGIN_IMAGE_CHANGED",str(err.exception))

    def test_new_route_must_still_be_disabled(self):
        with self.assertRaises(m.Stop):
            self.run_check(*mocks(env=[
                "SBI_PAYMENT_EVIDENCE_DIR=/run/payment-data",
                "SBI_R31_PAYMENT_SOURCE_READONLY_ENABLED=owner-evidence-readonly-v1",
            ]))

    def test_nonprivileged_and_readonly_rootfs_required(self):
        for attr in ("Privileged","ReadonlyRootfs"):
            login,image=mocks()
            login["HostConfig"][attr]=not login["HostConfig"][attr]
            with self.subTest(attr=attr),self.assertRaises(m.Stop):
                self.run_check(login,image)

    def test_missing_local_rollback_image_stops(self):
        login,image=mocks()
        image["Id"]="sha256:"+"c"*64
        with self.assertRaises(m.Stop):
            self.run_check(login,image)

    def test_source_contract_and_lock_checks_without_git(self):
        with patch.object(m,"git_check",return_value=None):
            m.source_check("f"*40)

if __name__=="__main__":
    unittest.main()
