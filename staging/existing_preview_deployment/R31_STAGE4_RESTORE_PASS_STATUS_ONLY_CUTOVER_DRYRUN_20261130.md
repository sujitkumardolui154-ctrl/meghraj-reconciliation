# R31 Stage 4 — Restore Operator Preflight PASS; Status-Only Cutover Configuration Dry Run

Date: 30 November 2026 IST. This note records operator-supplied AWS Ubuntu terminal results and scopes one new READ-ONLY configuration model. It **does not** authorize a live Docker container stop/rename/create, database writes or public release.

## Operator evidence

```text
R31_RESTORE_OPERATOR_SYNTAX=PASS
R31_RESTORE_SOURCE_SELF_TEST=PASS_OFFLINE_GUARDED_COMMAND_SEQUENCE
R31_RESTORE_RETENTION=KEEP_BOTH_CONTAINERS
R31_RESTORE_LIVE_EXECUTION=NOT_TESTED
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
R31_RESTORE_SOURCE_PREPARATION=PASS_STATIC_PREFLIGHT
R31_RESTORE_CURRENT_STATE=PRE_CUTOVER
R31_RESTORE_POSTCUTOVER_CONDITIONS=NOT_APPLICABLE
R31_RESTORE_EXECUTABLE_ROLLBACK=SOURCE_ONLY_NOT_EXECUTED
R31_RESTORE_DOCKER_MODIFICATIONS=NONE
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Interpretation and completed facts

The *pure* offline restoration command plan and original running AWS Docker runtime read-only preflight passed. It has **not** demonstrated a live restore: the original login is still running, and no candidate container exists. Protected original container/image/network inspect evidence matches the current immutable original runtime with one network/alias, two original binds (one read-only), eleven current environment entries, one tmpfs, and the original security restrictions. Corrected minimal status-only Docker image `sha256:a493c8f4372b75b234d19e29c55d4b007d0a601801e9f8396d0e56400b941930` exists and remains unlaunched.

The emergency recovery operator from the preceding branch has an explicit future `--mode restore` action requiring separate user authorization **after a sanctioned cutover**. DO NOT RUN THAT MODE NOW. It is source-tested only, not production-accepted. Its planned stop/quarantine/rename/start sequence will be separately validated for Docker DNS alias preservation. Neither the retained original container nor the new failed candidate should be deleted.

## Exactly one next activity — read-only launch-spec contract

Run the new `staging/existing_preview_deployment/r31_status_only_cutover_contract_dryrun_readonly.py` from an exact SHA-pinned source worktree. This script intentionally performs **no Docker mutations, network requests, PostgreSQL SQL, filesystem writes or source/secret exposure**.

It reuses the accepted original/private backup/immutable image checks and:
- Verifies the prior login's entrypoint, command, UID, read-only rootfs, capabilities, no-new-privileges, memory/PID/restart and tmpfs protections.
- Verifies both original bind destinations/modes, original Firebase and persistent owner-workspace pointers and eleven environment keys without printing their values.
- Compares the original image's baked environment to the live original container to determine which run-time environment values require preservation. It models applying only these legitimate overrides to the *new image's* baked environment (not replaying the old `SBI_SOURCE_SHA`), then adds only `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1` and `SBI_R31_DB_STATUS_DSN_FILE=/run/secrets/r31-dbstatus.conninfo`.
- Verifies the two additional Postgres/DSN mounts are absent from the old login and would be **read-only** in the new image; checks current host Unix socket and restricted secret metadata only.
- Checks that Caddy is on the same private network, that the service DNS alias is unique, and that the reserved original-retention name is unused. It never writes an actual `docker run` command or prints private env/mount sources.

A PASS means only that the proposed runtime **shape and environment inheritance** are consistent with current evidence. It does NOT authorize or execute production cutover or prove a PostgreSQL app login.

## Remaining hard gates

1. **Persistent workspace data recovery:** Confirm a protected, current snapshot and restore acceptance for the host-mounted owner SQLite workspace. Preserving an original Docker container does not itself back up mutable host data.
2. **Caddy alias handoff and rollback:** Live stop/name/alias transitions remain untested. Use a separately approved low-risk rehearsal or tightly controlled maintenance/recovery plan; do not assume zero downtime or preserved DNS aliases.
3. **Cutover plan and owner authorization:** An exact root-only release plan must preserve original Firebase credentials, 11 environment settings (with correct image provenance), two existing mounts, one tmpfs, private network, security limits and restart; add only the restricted status secret/socket read-only mounts plus two status flags.
4. **HTTPS acceptance:** Run real administrator, nonadministrator and anonymous Firebase/HTTPS tests and existing login/UI parity only after an approved cutover; rollback on failures. Financial production/RLS isolation release stays blocked.

```text
R31_RESTORE_OPERATOR_OFFLINE_SELF_TEST=PASS_OPERATOR_REPORTED
R31_RESTORE_PRECUTOVER_READONLY=PASS_OPERATOR_REPORTED
R31_LIVE_RESTORE_TEST=NOT_PERFORMED
R31_MINIMAL_IMAGE_BUILD=PASS_OPERATOR_REPORTED
R31_CUTOVER_RUNTIME_ENV_SPEC=READONLY_MODEL_PENDING_AWS_RUN
R31_WORKSPACE_DATA_SNAPSHOT=NOT_VERIFIED
R31_INPLACE_CUTOVER=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
