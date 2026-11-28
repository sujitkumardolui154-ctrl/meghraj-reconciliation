# R31 Stage 3 — Private SCRAM DSN File Created (Operator Evidence)

Date: 2026-11-29 IST. Evidence: exact AWS terminal text provided by the operator.

```text
Existing SCRAM role password (hidden):
Repeat existing role password (hidden):
R31_STAGE3_PRIVATE_DSN_FILE=CREATED_UID10001_MODE0600
R31_STAGE3_SECRET_PARENT=ROOT_ONLY_0700
R31_STAGE3_APP_SOCKET_MOUNT=NOT_PERFORMED
R31_STAGE3_APP_SECRET_MOUNT=NOT_PERFORMED
R31_STAGE3_EXISTING_APP=UNCHANGED
R31_STAGE3_PERMANENT_RELEASE=NOT_AUTHORIZED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Proven

The guarded operator script `r31_stage3_stage_private_status_dsn_approved_only.py` completed without an error, reporting creation of exactly one host-local secret file at `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo` with owner `10001:10001`, mode `0600`, and root-only secret parent directories. The script used hidden prompts for the **existing** dedicated SCRAM password, did not print the secret, and did not change the database password or role privileges.

The earlier successful Phase B restricted role session, Stage 3 source contract tests and host socket/original Docker security checks remain accepted; no retest is needed unless this boundary changes.

## NOT proven / NOT performed

- The DSN password has **not** yet been read or authenticated from the application container. The operator script did not connect to PostgreSQL.
- No PostgreSQL socket or secret has been mounted in the currently running Docker application.
- No new image has been built, no container replaced, no Caddy or Firebase configuration changed, and no permanent application release approved.
- No live HTTPS administrator/nonadministrator acceptance has been executed.
- No employee financial reports, central calculations or financial writes have been authorized.

## Next mandatory decision

Before any live Docker change, authorize **Stage 4, one permanent in-place Database Status-only release** on existing Lightsail and exact existing `https://sbi-preview.13-232-241-221.sslip.io` origin. Preserve original runtime environment/secrets, existing Caddy login route, all existing business mounts/networks and original rollback image. Add **only** these authorized new binds:

1. Host `/var/run/postgresql` to same container directory, read-only, no TCP publication.
2. Host `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo` to container `/run/secrets/r31-dbstatus.conninfo`, read-only, never into the image.

New nonsecret settings: `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1`; `SBI_R31_DB_STATUS_DSN_FILE=/run/secrets/r31-dbstatus.conninfo`. Must run container UID `10001:10001`, no privileges, read-only rootfs, same Firebase and Caddy. Final status may say live only after successful admin HTTPS check.

```text
R31_STAGE3_SECRET_PROVISION=COMPLETE_OPERATOR_REPORTED
R31_STAGE3_DOCKER_PG_SOCKET=NOT_MOUNTED
R31_STAGE3_DOCKER_PG_SECRET=NOT_MOUNTED
R31_STAGE3_RUNNING_APP_PG_CONNECTION=NOT_VERIFIED
R31_STAGE4_PERMANENT_DEPLOYMENT=NOT_APPROVED
R31_STAGE5_ADMIN_HTTPS_E2E=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
