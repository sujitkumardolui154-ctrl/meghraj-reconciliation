#!/usr/bin/env python3
"""R31 Phase B: ONE DBA-APPROVED HBA rule addition. THIS MODIFIES PostgreSQL.

No execution by GitHub/ChatGPT. Run as host root ONLY after independently
approved DBA change ticket, via source SHA pinned operator command.
The only permitted HBA change is one exact local SCRAM line placed ahead of
the previously observed generic peer rule (line 124). An unusable NOLOGIN
role must already exist. No passwords, data access, Docker or public ports.
"""
from __future__ import annotations

import hashlib
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import tempfile
from datetime import datetime, timezone

DB = "sbi_reconciliation_main"
ROLE = "sbi_r31_dbstatus_login"
SOCKET = "/var/run/postgresql"
EXACT_RULE = "local   sbi_reconciliation_main   sbi_r31_dbstatus_login   scram-sha-256"
PEER_ANCHOR = re.compile(r"^\s*local\s+all\s+all\s+peer(?:\s*#.*)?$")
BACKUP_DIR = Path("/var/backups/sbi-r31-dbstatus-hba")
APPROVAL = "AUTHORIZE_R31_EXACT_LOCAL_HBA_CHANGE"

class Refusal(Exception):
    pass

def require(value: bool, code: str) -> None:
    if not value:
        raise Refusal(code)

def psql(sql: str) -> str:
    args = [
        "/usr/bin/sudo", "-n", "-u", "postgres",
        "/usr/bin/psql", "-X", "-qAt", "-v", "ON_ERROR_STOP=1",
        "-h", SOCKET, "-p", "5432", "-U", "postgres",
        "-d", DB, "-c", sql,
    ]
    # No inherited PGPASSWORD, PGHOST or PGOPTIONS that could change target.
    env = {"PATH": "/usr/bin:/bin", "HOME": "/var/lib/postgresql", "LC_ALL": "C"}
    try:
        result = subprocess.run(args, env=env, capture_output=True, timeout=10)
    except (OSError, subprocess.TimeoutExpired):
        raise Refusal("LOCAL_POSTGRES_ADMIN_UNAVAILABLE") from None
    # Suppress raw database error; keep the terminal clear of private data.
    require(result.returncode == 0, "POSTGRESQL_METADATA_COMMAND_REFUSED")
    return result.stdout.decode("utf-8", "replace").strip()

def role_reserved_and_disabled() -> None:
    result = psql("""
    SELECT CASE WHEN
      current_database() = 'sbi_reconciliation_main'
      AND session_user = 'postgres'
      AND current_user = 'postgres'
      AND current_setting('server_version_num')::int BETWEEN 160000 AND 169999
      AND EXISTS (
        SELECT 1 FROM pg_catalog.pg_authid
        WHERE rolname='sbi_r31_dbstatus_login'
        AND NOT rolcanlogin AND rolpassword IS NULL
        AND NOT rolsuper AND NOT rolbypassrls AND NOT rolcreatedb
        AND NOT rolcreaterole AND NOT rolreplication
      )
      THEN 'PASS' ELSE 'STOP' END;
    """)
    require(result == "PASS", "DEDICATED_ROLE_NOT_DISABLED_OR_IDENTITY_CHANGED")

def hba_state() -> tuple[int, str]:
    result = psql("""
    WITH matching AS (
      SELECT auth_method FROM pg_catalog.pg_hba_file_rules
      WHERE type='local' AND error IS NULL
      AND database && ARRAY['sbi_reconciliation_main','all']
      AND user_name && ARRAY['sbi_r31_dbstatus_login','all']
      ORDER BY rule_number LIMIT 1
    )
    SELECT (SELECT count(*) FROM pg_catalog.pg_hba_file_rules
            WHERE error IS NOT NULL)::text
      || '|' ||
      COALESCE((SELECT auth_method FROM matching LIMIT 1),'NONE');
    """)
    values = result.split("|")
    require(len(values) == 2 and values[0].isdigit(), "HBA_METADATA_SHAPE_CHANGED")
    return int(values[0]), values[1]

def get_hba_path() -> Path:
    raw = psql("SHOW hba_file;")
    hba = Path(raw)
    require(hba.is_absolute() and hba.name == "pg_hba.conf"
            and "/postgresql/16/" in hba.as_posix()
            and not hba.is_symlink()
            and hba.is_file(), "UNEXPECTED_HBA_PATH_OR_SYMLINK")
    current = hba.stat()
    require(stat.S_ISREG(current.st_mode)
            and current.st_nlink == 1, "HBA_FILE_METADATA_UNSAFE")
    return hba

def plan_new_file(original: bytes) -> bytes:
    try:
        source = original.decode("utf-8")
    except UnicodeError:
        raise Refusal("HBA_FILE_NOT_UTF8") from None
    require("\r" not in source, "HBA_NEWLINE_FORMAT_UNEXPECTED")
    require(source.endswith("\n"), "HBA_NOT_NEWLINE_TERMINATED")
    matches = [
        i for i, line in enumerate(source.splitlines(), 1)
        if PEER_ANCHOR.fullmatch(line)
    ]
    # Protect the verified line 124 from unreviewed subsequent edits.
    require(matches == [124], "HBA_ANCHOR_NOT_EXACT_LINE_124")
    require(
        not any(re.match(
            r"^\s*local\s+sbi_reconciliation_main\s+sbi_r31_dbstatus_login\s+",
            line,
        ) for line in source.splitlines()),
        "EXACT_ROLE_HBA_RULE_ALREADY_PRESENT",
    )
    lines = source.splitlines(keepends=True)
    lines.insert(123, EXACT_RULE + "\n")
    modified = "".join(lines).encode("utf-8")
    require(modified.count(EXACT_RULE.encode("utf-8")) == 1,
            "EXACT_RULE_DUPLICATE_OR_MISSING")
    return modified

def persist_atomic(hba: Path, content: bytes, before: os.stat_result) -> None:
    fd, tmp_name = tempfile.mkstemp(prefix=".r31-hba-", dir=str(hba.parent))
    try:
        with os.fdopen(fd, "wb") as out:
            os.fchmod(out.fileno(), stat.S_IMODE(before.st_mode))
            os.fchown(out.fileno(), before.st_uid, before.st_gid)
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
        os.replace(tmp_name, hba)
        dfd = os.open(hba.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            os.fsync(dfd)
        finally:
            os.close(dfd)
    finally:
        if os.path.exists(tmp_name):
            os.unlink(tmp_name)

def create_backup(content: bytes) -> Path:
    BACKUP_DIR.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(not BACKUP_DIR.is_symlink(), "HBA_BACKUP_DIR_SYMLINK")
    os.chmod(BACKUP_DIR, 0o700)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    suffix = hashlib.sha256(content).hexdigest()[:12]
    backup = BACKUP_DIR / f"pg_hba.pre-r31.{stamp}.{suffix}.conf"
    fd = os.open(backup, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        with os.fdopen(fd, "wb") as out:
            out.write(content)
            out.flush()
            os.fsync(out.fileno())
    except BaseException:
        backup.unlink(missing_ok=True)
        raise
    return backup

def main() -> int:
    require(os.geteuid() == 0, "DBA_ROOT_REQUIRED")
    role_reserved_and_disabled()
    errors, method = hba_state()
    require(errors == 0 and method == "peer", "HBA_FIRST_MATCH_BASELINE_CHANGED")
    hba = get_hba_path()
    original = hba.read_bytes()
    proposed = plan_new_file(original)
    print("R31_HBA_TARGET=EXACT_DB_AND_ROLE_LOCAL_SCRAM_ONLY")
    print("R31_HBA_BASELINE=PEER_LINE_124")
    print("R31_HBA_ROLE=NOLOGIN_PASSWORD_NULL")
    print("R31_HBA_EFFECT=REQUIRES_DB_SUPERUSER_APPROVAL")
    print("No credential, login activation or application deployment is included.")
    try:
        entered = input("Type " + APPROVAL + " to approve HBA edit and reload: ")
    except EOFError:
        raise Refusal("DBA_APPROVAL_NOT_GIVEN") from None
    require(entered == APPROVAL, "DBA_APPROVAL_NOT_GIVEN")
    require(hba.read_bytes() == original, "HBA_CHANGED_DURING_APPROVAL")
    before = hba.stat()
    backup = create_backup(original)
    print("R31_HBA_ROOT_ONLY_BACKUP=CREATED")
    changed = False
    try:
        persist_atomic(hba, proposed, before)
        changed = True
        errors, method = hba_state()
        require(errors == 0 and method == "scram-sha-256",
                "HBA_PROPOSED_ORDER_OR_SYNTAX_INVALID")
        require(psql("SELECT pg_catalog.pg_reload_conf();") == "t",
                "POSTGRESQL_RELOAD_FAILED")
        # Confirm parsed configuration remains valid after reload request.
        errors, method = hba_state()
        require(errors == 0 and method == "scram-sha-256",
                "HBA_POSTRELOAD_RULE_INVALID")
    except BaseException:
        if changed and hba.read_bytes() == proposed:
            try:
                persist_atomic(hba, backup.read_bytes(), before)
                psql("SELECT pg_catalog.pg_reload_conf();")
                print("R31_HBA_AUTOMATIC_RESTORE=REQUESTED")
            except Exception:
                print("STOP_R31_HBA_RESTORE_REQUIRES_DBA_MANUAL_ACTION")
        raise
    print("R31_HBA_EXACT_LOCAL_SCRAM_RULE=INSTALLED_AND_RELOAD_REQUESTED")
    print("R31_HBA_ORIGINAL_BACKUP=RETAINED_ROOT_ONLY")
    print("R31_DBSTATUS_ROLE_LOGIN=STILL_DISABLED")
    print("R31_DBSTATUS_ROLE_PASSWORD=STILL_NULL")
    print("R31_DBSTATUS_SOCKET_SECRET=NOT_CONFIGURED")
    print("FINANCIAL_APPLY=LOCKED")
    print("PRODUCTION_RELEASE=BLOCKED")
    return 0

if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except Refusal as exc:
        print("STOP_R31_HBA=" + str(exc))
        raise SystemExit(2)
    except Exception:
        print("STOP_R31_HBA=UNEXPECTED_DBA_REVIEW_REQUIRED")
        raise SystemExit(2)
