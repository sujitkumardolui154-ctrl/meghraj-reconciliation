# R31 Stage 4 — Retained Original Container: Readiness PASS and Guarded Restore Source

Date: 2026-11-30 IST. AWS operator supplied the results below; they reflect a successful **read-only feasibility preflight** and **not** any deployment or restore.

## Operator result: exact scope accepted

```text
R31_RETAINED_ROLLBACK_SYNTAX=PASS
R31_ROLLBACK_READINESS_SOURCE=PASS_PINNED_CLEAN
R31_ROLLBACK_READINESS_ORIGINAL_LOGIN=PASS_RUNNING_UNCHANGED
R31_ROLLBACK_READINESS_ORIGINAL_NETWORKS=ONE_ALIAS_PRESENT
R31_ROLLBACK_READINESS_ORIGINAL_BINDS=TWO_ONE_READONLY
R31_ROLLBACK_READINESS_ORIGINAL_ENV_COUNT=11
R31_ROLLBACK_READINESS_ORIGINAL_TMPFS_COUNT=1
R31_ROLLBACK_READINESS_NEW_IMAGE=PASS_IMMUTABLE_PINNED_NONROOT
R31_ROLLBACK_READINESS_NEW_IMAGE_DIGEST=sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930
R31_ROLLBACK_READINESS_PRIVATE_BACKUP=PASS_STATIC_ORIGINAL_PROFILE_IDENTICAL
R31_ROLLBACK_READINESS_BACKUP_CONTENT=NOT_DISCLOSED
R31_ROLLBACK_READINESS_PRIOR_IMAGE=PASS_AVAILABLE_IMMUTABLE
R31_ROLLBACK_READINESS_ORIGINAL_MOUNT_SOURCES=PASS_PRESENT_NOT_READ
R31_ROLLBACK_READINESS_CURRENT_VS_BACKUP=PASS_NO_STATIC_DRIFT
R31_RETAINED_ROLLBACK_ORIGINAL_LAUNCH_CONTRACT=PASS_NONROOT_READONLY_RESOURCE_RESTRICTED
R31_RETAINED_ROLLBACK_ORIGINAL_TWO_BINDS=PASS_PERSISTENT_DATA_AND_FIREBASE
R31_RETAINED_ROLLBACK_ORIGINAL_ENV_VALUES=NOT_DISCLOSED
R31_RETAINED_ROLLBACK_OWNER_WORKSPACE=KEEP_EXISTING_HOST_BIND
R31_RETAINED_ROLLBACK_CADDY_NETWORK=PASS_SAME_PRIVATE_NETWORK
R31_RETAINED_ROLLBACK_SERVICE_DNS=PASS_UNIQUE_ORIGINAL_ALIAS
R31_RETAINED_ROLLBACK_RESERVED_NAME=PASS_UNUSED
R31_RETAINED_ROLLBACK_STRATEGY=KEEP_STOPPED_ORIGINAL_CONTAINER
R31_RETAINED_ROLLBACK_ORIGINAL_CONTAINER_DELETE=FORBIDDEN
R31_RETAINED_ROLLBACK_PROPOSED_DB_MOUNTS=PASS_HOST_METADATA_ONLY
R31_RETAINED_ROLLBACK_PROPOSED_SECRET_CONTENT=NOT_READ
R31_RETAINED_ROLLBACK_NEW_MOUNT_WRITES=NONE
R31_RETAINED_ROLLBACK_PRECONDITIONS=PASS_STATIC_FEASIBILITY_ONLY
R31_RETAINED_ROLLBACK_LIVE_STOP_RENAME_CREATE=NOT_PERFORMED
R31_RETAINED_ROLLBACK_EXECUTABLE_RESTORE=NOT_WRITTEN_OR_TESTED
R31_RETAINED_ROLLBACK_OLD_CONTAINER=RUNNING_UNCHANGED
R31_RETAINED_ROLLBACK_DEPLOYMENT_APPROVAL=NOT_GRANTED
R31_RETAINED_ROLLBACK_DATABASE_QUERIES=NONE
R31_RETAINED_ROLLBACK_SENSITIVE_VALUES=NOT_PRINTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## New source-only restoration operator

This branch introduces `staging/existing_preview_deployment/r31_original_container_restore_operator.py`, a future, separately approved **emergency-only** original-image restoration operator. The default `--mode preflight` is read-only while the original container remains running; it reuses the accepted immutable original-runtime/backup check. The offline `--mode self-test` checks a *pure* Docker command plan without executing Docker commands.

The `--mode restore` branch is **not yet authorized to run or tested on the live AWS host**. It can operate only **after a future, explicitly approved cutover** left the original stopped under the exact reserved retained-original name and a live new candidate with the exact pinned minimal image digest under the original service name. The implementation verifies the held original's unchanged container ID, original image, entire original Config/HostConfig and two original binds against its private 0700/0600 saved inspect file. It verifies the new candidate's exact pinned image, feature flags, private PG socket and DSN read-only mounts, Caddy network alias exclusivity, and the original image/network still exist.

The **planned guarded restore sequence** is: (1) stop only the verified new candidate, (2) rename and retain it **stopped for investigation**, (3) rename the stopped original back to its original service name, (4) start the exact same old container ID and verify it is running with the original Caddy alias. This deliberately does **not delete either container**, and it does not issue any PostgreSQL financial query. It uses an exclusive operator lock and requires a separate exact interactive approval phrase. The app's external HTTPS/Firebase/login usability still needs a real acceptance check afterward; the script never claims success solely from a container process starting.

**Do not provide or run the live `--mode restore` command now.** The running original is healthy, no cutover occurred, and all normal deployment approvals remain blocked. Preserve an external AWS access path and a separate operator-approved change/recovery ticket before any future live modifications. A Docker container rename may affect network/alias behavior; the script's static checks and offline pure-command test cannot prove live rollback correctness. A later isolated acceptance plan or explicitly authorized maintenance-window rehearsal is required.

## Immediate safe next operation

Run only the new source's offline `--mode self-test` and root-only, read-only `--mode preflight` from a clean SHA-pinned detached worktree on the existing AWS host. The self-test is not historical financial QA and does not perform a Docker action. Its preflight does not stop/rename/recreate/start anything. Keep all `docker inspect`, backup JSON, passwords and Firebase env values off GitHub/ChatGPT.

## Retained locks

```text
R31_ORIGINAL_APP_RUNNING=UNCHANGED_OPERATOR_REPORTED
R31_MINIMAL_IMAGE_BUILT=PASS_OPERATOR_REPORTED
R31_PRIVATE_BACKUP_STATIC_PARITY=PASS_OPERATOR_REPORTED
R31_RETAINED_CONTAINER_FEASIBILITY=PASS_OPERATOR_REPORTED
R31_RESTORE_OPERATOR_SOURCE=PREPARED_NOT_AWS_TESTED
R31_RESTORE_LIVE_EXECUTION=NOT_AUTHORIZED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_REAL_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
