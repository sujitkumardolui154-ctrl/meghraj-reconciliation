# R31 Stage 4 — Status-Only Cutover Dry Run PASS; Protected Workspace SQLite Snapshot

**Date:** 30 November 2026 IST. Operator-supplied terminal evidence. This stage concerns only the existing **AWS SBI login personal workspace**, not financial PostgreSQL and not the U5J private invoice/credit/GST application.

## Verified dry-run result

```text
R31_CUTOVER_DRYRUN_ORIGINAL_SECURITY=PASS_NO_ROOT_NO_HOST_PORTS
R31_CUTOVER_DRYRUN_ORIGINAL_RESOURCES=PASS_RETAIN_READONLY_TMPFS_CAPS_LIMITS
R31_CUTOVER_DRYRUN_ORIGINAL_BINDS=PASS_TWO_EXISTING_UNMODIFIED
R31_CUTOVER_DRYRUN_ORIGINAL_RUNTIME_ENV=PASS_ELEVEN_VALUES_PRIVATE
R31_CUTOVER_DRYRUN_NEW_IMAGE=PASS_IMMUTABLE_PINNED_SOURCE
R31_CUTOVER_DRYRUN_ENV_OVERRIDES=PASS_PRESERVE_ORIGINAL_RUNTIME_ONLY
R31_CUTOVER_DRYRUN_EFFECTIVE_ENV_VALUES=NOT_DISCLOSED
R31_CUTOVER_DRYRUN_NEW_FLAGS=EXACT_TWO_STATUS_ONLY
R31_RETAINED_ROLLBACK_PROPOSED_DB_MOUNTS=PASS_HOST_METADATA_ONLY
R31_RETAINED_ROLLBACK_PROPOSED_SECRET_CONTENT=NOT_READ
R31_RETAINED_ROLLBACK_NEW_MOUNT_WRITES=NONE
R31_CUTOVER_DRYRUN_NEW_MOUNTS=EXACT_TWO_READONLY_SOURCE_VERIFIED
R31_CUTOVER_DRYRUN_NEW_MOUNT_SOURCE_PATHS=NOT_DISCLOSED
R31_CUTOVER_DRYRUN_CADDY_ALIAS_HANDOFF=UNTESTED_LIVE_CUTOVER_GATE
R31_CUTOVER_DRYRUN_WORKSPACE_DATA_SNAPSHOT=NOT_VERIFIED
R31_CUTOVER_DRYRUN_PRIVATE_RELEASE_LOCK=NOT_ACQUIRED
R31_CUTOVER_DRYRUN_EXACT_LAUNCH_SPEC=READONLY_MODEL_NO_COMMAND_ISSUED
R31_CUTOVER_DRYRUN_STATUS=PASS_SOURCE_AND_STATIC_RUNTIME_CONTRACT_ONLY
R31_CUTOVER_DRYRUN_DOCKER_CHANGES=NONE
R31_CUTOVER_DRYRUN_POSTGRES_QUERIES=NONE
R31_CUTOVER_DRYRUN_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Why the workspace snapshot is needed

The exact original AWS `staging/aws_login_v150/project_workspace.py` code stores personal notes and tasks in the `SBI_PRIVATE_WORKSPACE_DB` SQLite file. The live container's environment identifies `/data/workspace.sqlite3` on an original host bind mount. The app creates `personal_items`, includes `owner_uid`, and can add/modify/delete notes and tasks. Original and retained containers can share this host path, so retaining a stopped container **does not snapshot the mutable host-side data**. The SQLite file and its contents are sensitive employee personal workspace data.

## New protected on-host snapshot operator

The dedicated `r31_workspace_sqlite_snapshot_guarded.py` has two modes:

- `--mode preflight` (default) is **read-only**. It validates pinned clean Git source; currently running original immutable login and private inspect backup; the original writable `/data` mount; exactly configured private SQLite path; regular file, UID 10001 and mode 0600; approved `personal_items` schema using SQLite `mode=ro`; root-only backup directory existing. It prints only safe PASS/STOP labels and never personal items or sensitive filesystem paths.
- `--mode snapshot` first performs all preflight checks, then **requires a separate typed approval** `AUTHORIZE_R31_PROTECTED_WORKSPACE_SQLITE_SNAPSHOT_ONLY`. It checks root-only 0700 destination directory, host free-space headroom, and uses Python's native SQLite **online backup API** from a read-only source connection to a new root-owned 0600 file. It runs `PRAGMA quick_check` and verifies required schema columns on the **new backup**, then atomically publishes it. An SHA-256 checksum is computed but not printed. Personal notes, task bodies, owner IDs, secret mount paths and raw data never leave the AWS host.

The online backup captures a consistent committed snapshot, but application writes after that time are **not** included; before a later cutover, plan for a refresh or change freeze and a separately authorized restore verification. The backup is saved **on the same host**, not offsite disaster recovery. It is not a financial PostgreSQL database backup.

If the app's SQLite file does not yet exist, its ownership/mode differ, or it contains an unfamiliar schema, the script **fails closed** rather than creating or rewriting the live DB. An interrupted backup may leave a protected private `.partial` file; don't manually publish it as a valid backup.

## Next action and limits

Execute the new script through a clean commit-pinned worktree on the existing AWS Ubuntu host. First run `--mode preflight`. When that passes, authorized operator may separately run `--mode snapshot` and enter the exact approval phrase. No historical reconciliation QA rerun is needed.

No Docker container will be stopped, renamed or replaced by this snapshot; no PostgreSQL SQL, Firebase key rotation, external Caddy HTTPS switch or financial Apply will be performed. A protected snapshot is not a substitute for **live** Caddy alias handoff and rollback acceptance, future explicit cutover authorization, or Firebase admin/nonadmin/anonymous HTTPS E2E after deployment.

```text
R31_MINIMAL_STATUS_IMAGE=PASS_BUILT_OPERATOR_REPORTED
R31_STATUS_ONLY_STATIC_CUTOVER_CONTRACT=PASS_OPERATOR_REPORTED
R31_WORKSPACE_SNAPSHOT_OPERATOR=SOURCE_PREPARED_NOT_EXECUTED
R31_WORKSPACE_SNAPSHOT_RESTORE=NOT_TESTED
R31_CADDY_ALIAS_HANDOFF=NOT_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
