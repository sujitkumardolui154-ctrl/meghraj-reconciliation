# R31 Stage 4 — Workspace SQLite In-Memory Restore PASS; Caddy Alias Handoff Review

**Date:** 30 November 2026 IST. Source: exact terminal output reported by AWS operator. This branch prepares the **next read-only pre-cutover acceptance**, not a live cutover.

## Verified isolated backup recovery

```text
R31_SQLITE_RESTORE_SCRIPT_SYNTAX=PASS
R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT
R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL
R31_ROLLBACK_READINESS_ORIGINAL_MOUNT_SOURCES=PASS_PRESENT_NOT_READ
R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT
R31_SQLITE_RESTORE_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_SQLITE_RESTORE_ORIGINAL_PROFILE=PASS_PRIVATE_BACKUP_MATCH
R31_SQLITE_RESTORE_PROTECTED_BACKUP=PASS_ROOT_0600
R31_SQLITE_RESTORE_SNAPSHOT_SELECTION=LATEST_COMPLETED_FILENAME
R31_SQLITE_RESTORE_HOST_RAM_LIMIT=PASS_BOUNDED
R31_SQLITE_RESTORE_SNAPSHOT_INTEGRITY=PASS_FULL_INTEGRITY_CHECK
R31_SQLITE_RESTORE_ISOLATED_MEMORY_DATABASE=PASS_RESTORED
R31_SQLITE_RESTORE_SCHEMA_AND_ROW_COUNT=PASS_MATCH_PRIVATE
R31_SQLITE_RESTORE_PERSONAL_DATA=NOT_PRINTED
R31_SQLITE_RESTORE_SOURCE_FILE=UNCHANGED
R31_SQLITE_RESTORE_HOST_OUTPUT_FILES=NONE
R31_SQLITE_RESTORE_READINESS=PASS_ISOLATED_MEMORY_ONLY
R31_SQLITE_RESTORE_OFFSITE_RECOVERY=NOT_TESTED
R31_SQLITE_RESTORE_FRESHNESS_AT_CUTOVER=NOT_VERIFIED
R31_SQLITE_RESTORE_LIVE_DB_MODIFICATIONS=NONE
R31_SQLITE_RESTORE_DOCKER_CHANGES=NONE
R31_SQLITE_RESTORE_POSTGRES_QUERIES=NONE
R31_SQLITE_RESTORE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

The protected employee task/note SQLite snapshot **can be opened, integrity-checked and restored into a separate in-memory database**, with schema and private row-count parity. The live original database, backup file and AWS login were not modified. This is **not** offsite recovery, a backup of financial PostgreSQL, a full on-host restore rehearsal, or proof the snapshot captures edits after the backup time. No need to rerun this already-passed evidence.

## Next gate: read-only Caddy/Docker DNS-alias handoff preflight

Current source `staging/aws_login_v150/Caddyfile.workspace` routes `/login`, `/control-tower/*`, `/api/*`, `/dashboard` and related UI assets to `sbi-login-workspace:8080` and retains the original `sbi-preview:8080` legacy routes. The future **in-place** status-only candidate must keep the existing Caddy upstream and site certificate, reuse the same **private network and alias** after stopping the original, and never expose a new public app or PostgreSQL port.

`r31_caddy_handoff_original_route_readonly.py` is the next *read-only* operator check. It:
- Reuses pinned clean Git checkout, original running login, exact original/private runtime backup and candidate immutable image checks;
- Inspects the **actual running Caddy container** and reads only the currently mounted Caddyfile *privately* (bounded read, symlink refusal) without printing site/domain, config content, mount source paths, token or certificate values;
- Verifies exactly one `reverse_proxy sbi-login-workspace:8080` line, expected login/Control Tower/API path match and separate legacy preview proxy;
- Confirms Caddy and original AWS login are on the same Docker bridge network; the original service DNS alias belongs to exactly **one running container**; the original image is still running; and reserved stopped-original and failed-candidate retention names are unused;
- Does not restart Caddy, run `docker exec`, open sockets, issue HTTP requests or SQL, change DNS, stop/rename/create/remove Docker containers, or modify filesystem state.

**A static PASS cannot prove a Docker name/alias transfer**, Caddy DNS re-resolution/cache refresh, HTTPS success under live handoff or a successful retained-original rollback. Those remain hard blocks. In particular, Docker rename and stop/reattach can modify the service discovery behavior; do **not** treat an alias that is unique *now* as proof it will transfer correctly to the new container.

If the active Caddyfile differs from the expected service route or Caddy and login are not on the expected private bridge network, the script fails closed with `STOP_R31_CADDY_HANDOFF=` followed by a finite reason. Review the difference privately; do not force live deployment or display entire Docker inspect/config/secret contents.

## Remaining cutover gates

1. Source-safe Caddy route and DNS uniqueness preflight (this branch; AWS run pending);
2. Owner-approved maintenance/recovery sequence for **actual** alias handoff, any Caddy DNS cache issue, HTTPS/Firebase login, and an executable retained-original rollback with a known operator; source-only rollback is not enough;
3. Fresh point-in-time workspace backup/change-freeze at future cutover if employee notes/tasks changed;
4. Separate explicit status-only in-place production change authorization, then administrator vs nonadministrator/anonymous HTTPS acceptance. Financial apply stays locked and financial production release remains separately blocked.

```text
R31_SQLITE_SNAPSHOT_MEMORY_RESTORE=PASS_OPERATOR_REPORTED
R31_CADDY_ROUTE_HANDOFF_READONLY_SOURCE=PREPARED_NOT_EXECUTED
R31_CADDY_DNS_LIVE_TRANSFER=NOT_TESTED
R31_RETAINED_ORIGINAL_LIVE_ROLLBACK=NOT_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_ADMIN_ONLY_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
