"""Stage 16.45 restricted disposable database connector.

Archived from conversation for review. Does not contain credentials.
"""
import json
import os
import re
import stat
from pathlib import Path

import psycopg

from sbi_stage16_32_owner_binding import OwnerBindingError

DB = "sbi_stage16_disposable_qa"
MAP = Path("/run/secrets/stage16-owner-bindings.json")
ROLE_PATTERN = re.compile(r"stage16_login_[a-z0-9_]{1,32}\Z")

def secure_read(path):
    path = Path(path)
    if (
        not path.is_file()
        or path.is_symlink()
        or path.stat().st_uid != os.geteuid()
        or stat.S_IMODE(path.stat().st_mode) != 0o600
        or path.stat().st_size > 8192
    ):
        raise OwnerBindingError("PROTECTED_SECRET_REQUIRED")
    return path.read_text(encoding="utf-8")

def restricted_connection(uid):
    if not isinstance(uid, str) or not 1 <= len(uid) <= 200:
        raise OwnerBindingError("VERIFIED_UID_REQUIRED")
    try:
        config = json.loads(secure_read(MAP))
        if (
            type(config) is not dict
            or set(config) != {"database", "bindings"}
            or config["database"] != DB
            or type(config["bindings"]) is not list
        ):
            raise ValueError("INVALID_BINDING_CONFIG")
        bindings = config["bindings"]
        if not 1 <= len(bindings) <= 8:
            raise ValueError("INVALID_BINDING_COUNT")
        seen_uids = set()
        seen_roles = set()
        selected = None
        for item in bindings:
            if type(item) is not dict or set(item) != {
                "firebase_uid", "pg_role", "secret_path"
            }:
                raise ValueError("INVALID_BINDING")
            owner = item["firebase_uid"]
            role = item["pg_role"]
            secret = item["secret_path"]
            if (
                type(owner) is not str
                or not 1 <= len(owner) <= 200
                or type(role) is not str
                or ROLE_PATTERN.fullmatch(role) is None
                or type(secret) is not str
                or not re.fullmatch(
                    r"/run/secrets/stage16-[a-z0-9_-]+\.password",
                    secret
                )
                or owner in seen_uids
                or role in seen_roles
            ):
                raise ValueError("INVALID_OWNER_MAPPING")
            seen_uids.add(owner)
            seen_roles.add(role)
            if owner == uid:
                selected = (role, secret)
        if selected is None:
            raise OwnerBindingError("OWNER_NOT_PROVISIONED")
        role, secret = selected
        password = secure_read(secret).strip()
        if not 24 <= len(password) <= 256:
            raise ValueError("INVALID_DATABASE_CREDENTIAL")
        return psycopg.connect(
            host="127.0.0.1",
            port=5432,
            dbname=DB,
            user=role,
            password=password,
            connect_timeout=5,
            autocommit=True,
            options="-c default_transaction_read_only=on",
        )
    except OwnerBindingError:
        raise
    except Exception:
        raise OwnerBindingError("RESTRICTED_CONNECTION_DENIED") from None
