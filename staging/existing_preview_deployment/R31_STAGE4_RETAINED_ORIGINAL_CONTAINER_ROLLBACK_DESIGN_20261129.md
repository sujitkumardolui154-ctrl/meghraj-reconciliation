# R31 Stage 4 — Retain the Original Container for Immediate Rollback (SOURCE-ONLY)

Date: 2026-11-29 IST. This report records operator-supplied AWS evidence and defines the next read-only deployment-safety gate. **No AWS container was stopped, renamed, recreated or deployed by this branch.**

## Last acceptance evidence

```text
R31_ROLLBACK_READINESS_SYNTAX=PASS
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
R31_ROLLBACK_READINESS_FULL_LAUNCH_RECONSTRUCTION=NOT_PERFORMED
R31_ROLLBACK_READINESS_EXECUTABLE_ROLLBACK_TEST=NOT_PERFORMED
R31_ROLLBACK_READINESS_CUTOVER_APPROVAL=NOT_GRANTED
R31_ROLLBACK_READINESS_DOCKER_CHANGES=NONE
R31_ROLLBACK_READINESS_DATABASE_QUERIES=NONE
R31_ROLLBACK_READINESS_SENSITIVE_VALUES=NOT_PRINTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Safer rollback choice — do NOT delete the original container during cutover

Rather than relying only on reconstruction of a former `docker run` configuration from inspect JSON, the eventual **separately authorized cutover** should retain the original stopped Docker container so that its exact environment, image, 11 environment entries, original two mounts, network/security limits, command, labels and Firebase credentials stay intact.

**Design only, NOT executed:**

1. Privately verify the running original container, its exact immutable ID/image, Caddy network DNS alias, local original image and original persistent host mount, and validate that a reserved retained-original container name is unused.
2. Require explicit release approval and hold exclusive deployment lock. Stop the original container and rename it to a reserved **retained original** name, keeping its container object intact. Do **NOT** `docker rm` the original.
3. Create the new candidate with the **same former service name and explicit Caddy network alias**, same original env values and mount/security/resource settings, plus only the two new PG socket/conninfo read-only mounts and admin-status nonsecret flags.
4. In case of failure, stop/remove **only the new candidate**; rename the stopped original back to its previous name, then start and verify the original. Caddy must remain unchanged. Never run two containers advertising the same Caddy alias concurrently.
5. Do not destroy the retained original after first release. A later formal acceptance/retention decision is necessary.

This is a proposed **design**, **not** an executable or tested rollback procedure. Docker rename/start network behavior, real Firebase/Caddy HTTPS post-rollback identity, app port availability and resource/permissions require validation before a live cutover. Do not claim zero downtime.

## One next command — read-only retained-container feasibility check

The script `r31_retained_original_container_rollback_feasibility_readonly.py` reuses the already-passed, root-only original runtime/backup/static-image validator and additionally checks the future restore plan's prerequisites without any Docker modification. Checks include:

- Original image and new minimal image SHA pinned; original container still running and unchanged; root-only inspect backup matches live static configuration.
- Existing Docker network is connected to the running Caddy container, and the original `sbi-login-workspace` DNS alias is unique among running containers on that network.
- Reserved retained-original container name is free; no original Docker container removal is part of the plan.
- Original Gunicorn command, non-root read-only root filesystem, all-capabilities-drop, no-new-privileges, restart/resource limits, one tmpfs, two verified original bind destinations/permissions, 11 unique env keys, original host persistence and Firebase env pointer are consistent with the original deployment recipe.
- The host PostgreSQL Unix socket exists and is a socket; private conninfo secret is still UID/GID 10001, mode 0600, with root-only 0700 parent. Neither is opened or exposed.

Only safe PASS/STOP labels are printed; no password, Docker inspect, env value, network name, mount source, conninfo or private backup is emitted. If the original runtime differs from expected historical launch settings, STOP rather than reconstruct missing flags by guessing.

## Unchanged gate state

```text
R31_MINIMAL_IMAGE_BUILD=PASS_OPERATOR_REPORTED
R31_ORIGINAL_LIVE_LOGIN=UNCHANGED_OPERATOR_REPORTED
R31_ORIGINAL_RUNTIME_BACKUP=PASS_STATIC_PARITY_OPERATOR_REPORTED
R31_RETAINED_ORIGINAL_RESTORE_STRATEGY=DESIGN_ONLY
R31_RETAINED_ROLLBACK_FEASIBILITY=SOURCE_READY_NOT_EXECUTED
R31_EXECUTABLE_ROLLBACK=NOT_PREPARED_OR_TESTED
R31_PERMANENT_INPLACE_CUTOVER=NOT_AUTHORIZED
R31_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

The separate U5J private invoice/credit/GST application is unchanged and outside this R31 administrator-status-only scope.
