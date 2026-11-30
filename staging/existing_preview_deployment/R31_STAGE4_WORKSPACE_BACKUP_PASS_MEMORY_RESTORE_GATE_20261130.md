# R31 Stage 4 — Protected Workspace SQLite Snapshot PASS; Isolated Recovery Check Next

**Date:** 30 November 2026 IST. Evidence supplied by the AWS Lightsail operator as a terminal screenshot. This source branch is for a read-only recovery rehearsal only; it does **not** deploy the application.

## Confirmed snapshot creation

```text
R31_WORKSPACE_SNAPSHOT_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_WORKSPACE_SNAPSHOT_ORIGINAL_APP=PASS_UNCHANGED_RUNNING
R31_WORKSPACE_SNAPSHOT_DATA_SOURCE=PASS_ORIGINAL_HOST_MOUNT
R31_WORKSPACE_SNAPSHOT_DB_FILE=PASS_NON_SYMLINK_OWNER10001_MODE0600
R31_WORKSPACE_SNAPSHOT_SCHEMA=PASS_PERSONAL_ITEMS
R31_WORKSPACE_SNAPSHOT_SQLITE_SOURCE=READONLY_OPEN_NO_ROW_MUTATION
R31_WORKSPACE_SNAPSHOT_ACTION=HOST_ONLY_PROTECTED_COPY_REQUIRES_APPROVAL
R31_WORKSPACE_SNAPSHOT_APP_WRITES=NOT_PAUSED
R31_WORKSPACE_SNAPSHOT_HOST_SPACE=PASS_CAPACITY_HEADROOM
R31_WORKSPACE_SNAPSHOT_STAGE=SOURCE_RECHECKED
R31_WORKSPACE_SNAPSHOT_STAGE=SQLITE_BACKUP_COMPLETED
R31_WORKSPACE_SNAPSHOT=PASS_CREATED_ROOT_ONLY
R31_WORKSPACE_SNAPSHOT_INTEGRITY=PASS_SQLITE_QUICK_CHECK
R31_WORKSPACE_SNAPSHOT_SCHEMA=PASS_REQUIRED_COLUMNS
R31_WORKSPACE_SNAPSHOT_OWNER_MODE=ROOT_0600_PARENT_0700
R31_WORKSPACE_SNAPSHOT_CHECKSUM=CALCULATED_NOT_DISCLOSED
R31_WORKSPACE_SNAPSHOT_DATA_CONTENTS=NOT_DISCLOSED
R31_WORKSPACE_SNAPSHOT_LOCATION=PRIVATE_AWS_HOST_ONLY
R31_WORKSPACE_SNAPSHOT_POST_SNAPSHOT_WRITES=NOT_INCLUDED
R31_WORKSPACE_SNAPSHOT_REFRESH_BEFORE_CUTOVER=REQUIRED
R31_WORKSPACE_SNAPSHOT_OFFSITE_RECOVERY=NOT_PROVIDED
R31_WORKSPACE_SNAPSHOT_RESTORE=NOT_TESTED
R31_WORKSPACE_SNAPSHOT_DOCKER_CHANGES=NONE
R31_WORKSPACE_SNAPSHOT_POSTGRES_QUERIES=NONE
R31_WORKSPACE_SNAPSHOT_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## What the milestone proves and does not prove

The original AWS login remains on its unchanged immutable image, and the owner-scoped personal notes/tasks SQLite database `personal_items` was backed up through SQLite's online backup API into a new **root-only 0600** file inside a **0700** private directory. The backup's `PRAGMA quick_check` and schema check passed. No personal contents, SQLite filename or sensitive host source paths were printed or uploaded. The screenshot does **not yet** prove that the backup can be restored and read in a fresh SQLite connection.

This is **not** the financial SBI PostgreSQL database, and does not include later task/note writes. It remains on the same AWS host without offsite disaster recovery.

## Next single safe acceptance: restore to memory, not to live storage

`r31_workspace_snapshot_memory_restore_readonly.py`:

- Rechecks pinned clean Git source, unchanged original running login, immutable old/new Docker image IDs and protected original runtime backup;
- Privately selects the latest **completed** `workspace-YYYYMMDDTHHMMSSZ-<12hex>.sqlite3` snapshot from the root-only directory and requires owner root:root, mode 0600, one hard link, sane size and **128 MiB maximum** for in-memory restoration;
- Opens the snapshot **read-only and immutable**, runs a **full SQLite integrity check**, and verifies the approved personal-items schema;
- Calls SQLite's online backup interface to restore **into a separate `:memory:` connection**, then reruns full integrity/schema/row-count checks and compares the resulting row count with the snapshot **without printing any personal counts or data**;
- Checks snapshot identity/size/mtime did not change during the read;
- Never writes to live SQLite, PostgreSQL, Docker, Caddy, root-host snapshot files or GitHub. Does not require operator secrets or interactive approval for the read-only check.

A PASS is evidence of a **bounded in-memory logical restoration**, not a test of replacing the on-host live file, future cutover freshness, offsite disaster recovery or employee login acceptance. If the backup exceeds the memory bound, stop with `WORKSPACE_BACKUP_TOO_LARGE_FOR_SAFE_MEMORY_RESTORE` and prepare a separately approved isolated disk restoration test. Do not delete the backup or bypass its root-only protections.

## Remaining release gates

1. A fresh snapshot / agreed employee task write-freeze near cutover, if new task data changed after this backup;
2. Live Caddy DNS alias handoff and reversibility under a separately approved maintenance/recovery procedure;
3. Real retained-original Docker rollback acceptance, not merely source/offline checks;
4. Separate owner authorization for permanent **in-place** status-only cutover and Firebase administrator, nonadmin and anonymous HTTPS verification.

```text
R31_WORKSPACE_BACKUP=PASS_CREATED_OPERATOR_REPORTED
R31_WORKSPACE_BACKUP_FULL_INTEGRITY_AND_MEMORY_RESTORE=PREPARED_NOT_AWS_TESTED
R31_WORKSPACE_BACKUP_OFFSITE=NOT_PROVIDED
R31_MINIMAL_STATUS_IMAGE=PASS_BUILT_OPERATOR_REPORTED
R31_CADDY_HANDOFF=NOT_TESTED
R31_RETAINED_ORIGINAL_RESTORE=SOURCE_ONLY_NOT_LIVE_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
