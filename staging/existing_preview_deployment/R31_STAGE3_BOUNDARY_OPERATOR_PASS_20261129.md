# R31 Stage 3 — Host Socket and Existing Application Boundary: Operator-Reported PASS

Date: 2026-11-29 IST. Source: operator's AWS terminal output running SHA-pinned R31 Stage 3 candidate `bff7959e5a00065809a36e293c63ab19f7e523b6`.

```text
OK
R31_STAGE3_NEW_BOUNDARY_OFFLINE_QA=PASS
=== R31 STAGE 3 POSTGRES SOCKET AND EXISTING CONTAINER BOUNDARY ===
R31_STAGE3_SOURCE=PASS_PINNED_CLEAN
R31_STAGE3_HOST_PG16_SOCKET=PASS_PRESENT_TRAVERSABLE_BY_RESTRICTED_UID
R31_STAGE3_EXISTING_LOGIN=PASS_NONPRIVILEGED_READONLY_IMAGE_PINNED
R31_STAGE3_EXISTING_LOGIN_POSTGRES_MOUNTS=NONE
R31_STAGE3_EXISTING_LOGIN_DBSTATUS_CREDENTIALS=NOT_CONFIGURED
R31_STAGE3_SECRET_PROVISION=NOT_PERFORMED
R31_STAGE3_DOCKER_CHANGES=NONE
R31_STAGE3_APP_POSTGRES_CONNECTION=NOT_YET_CONNECTED
R31_STAGE3_PERMANENT_INPLACE_DEPLOYMENT=NOT_PERFORMED
R31_STAGE3_FINANCIAL_APPLY=LOCKED
R31_STAGE3_PRODUCTION_RELEASE=BLOCKED
```

## Acceptance scope

The targeted Stage 3 **offline source tests** and one **read-only host socket/existing Docker metadata** boundary check passed. The original login image is unchanged, nonprivileged and read-only, and the host PostgreSQL Unix socket is present with observed permissions suitable for the intended nonprivileged UID. No PostgreSQL role or authentication retest was run. No actual Docker-to-PostgreSQL connection has been established.

## Next mandatory authorized step only

Stage the existing dedicated metadata-only role's **already provisioned SCRAM password** privately with the *unchanged* source script from commit `bff7959e5a00065809a36e293c63ab19f7e523b6`, `staging/existing_preview_deployment/r31_stage3_stage_private_status_dsn_approved_only.py`.

This is a **host filesystem security WRITE** and requires independent owner/DBA authorization; script also requires interactive confirmation `APPROVE_R31_PRIVATE_DBSTATUS_SECRET_STAGE_ONLY` and two hidden password entries. The source refuses overwrite, symlinks, wrong owner/mode and weak password policy. It writes only a private host-side conninfo file and does NOT connect PostgreSQL, add a container mount, activate a feature flag, change Caddy or deploy anything.

Only after successful staging may Stage 4's exact two read-only binds and immutable rollback image be considered for separately approved **permanent in-place** deployment. No temporary application or optional historical QA.

```text
R31_STAGE3_NEW_BOUNDARY_QA=PASS_OPERATOR_REPORTED
R31_STAGE3_HOST_SOCKET=PASS_OPERATOR_REPORTED
R31_STAGE3_EXISTING_CONTAINER_BASELINE=PASS_OPERATOR_REPORTED
R31_STAGE3_PRIVATE_SECRET_STAGE=NOT_PERFORMED
R31_STAGE3_RUNNING_APP_PG_CONNECTION=NOT_CONFIGURED
R31_STAGE4_PERMANENT_INPLACE_DEPLOYMENT=NOT_AUTHORIZED
R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
