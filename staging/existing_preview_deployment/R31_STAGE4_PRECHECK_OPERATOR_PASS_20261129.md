# R31 Stage 4 — Operator Preflight PASS: Private Secret and Original Login Preserved

Date: 2026-11-29 IST. Operator supplied exact AWS terminal output.

```text
R31_STAGE4_PRECHECK_SOURCE=PASS_PINNED_CLEAN
R31_STAGE4_HOST_SECRET_FILE=PASS_UID10001_MODE0600_SIZE_ONLY
R31_STAGE4_HOST_SECRET_PARENTS=PASS_ROOT_0700
R31_STAGE4_SECRET_CONTENT=NOT_READ
R31_STAGE4_LOGIN_CONTAINER=PASS_UNIQUE_COMPOSE_COMPATIBLE_MATCH
R31_STAGE4_EXISTING_LOGIN=PASS_UNCHANGED_ORIGINAL_IMAGE
R31_STAGE4_EXISTING_LOGIN_NETWORK_COUNT=1
R31_STAGE4_EXISTING_LOGIN_MOUNT_COUNT=2
R31_STAGE4_EXISTING_LOGIN_ENV_COUNT=11
R31_STAGE4_EXISTING_LOGIN_RUNTIME_VALUES=NOT_DISCLOSED
R31_STAGE4_PG_SOCKET_BIND=NOT_PRESENT
R31_STAGE4_STATUS_SECRET_BIND=NOT_PRESENT
R31_STAGE4_RUNTIME_PROFILE_REVIEW=REQUIRED_BEFORE_PERMANENT_REPLACEMENT
R31_STAGE4_DOCKER_BUILD=NOT_PERFORMED
R31_STAGE4_DOCKER_CONTAINER_REPLACEMENT=NOT_PERFORMED
R31_STAGE4_ADMIN_POSTGRES_CONNECTION=NOT_TESTED_FROM_APP
FINANCIAL_APPLY=LOCKED
```

## Acceptance boundary

The source is pinned and clean, the new host-side status credential has approved restricted ownership and mode, and one unchanged original login container still runs with an immutable image and **one attached Docker network, two existing mounts and 11 environment variables**. No PostgreSQL or credential mounts are attached to the old app.

The existing service's exact runtime configuration (network alias, original mount sources/destinations, secret-bearing environment, restart policy, process command and orchestrator/Compose ownership) has not yet been reconstructed privately. A new permanent container cannot safely be launched using guessed flags or only the counts above.

## Exactly one next mandatory activity

Perform the sanitized *read-only* original runtime profile via `r31_stage4_original_runtime_profile_readonly.py` from the next pinned GitHub commit. This intentionally reveals only counts, classifications and finite status labels; it must not print credentials, env values, bind sources, Docker inspect JSON or network credentials. It does not read the stored DSN or run SQL.

Once verified, the owner/DBA must independently authorize a root-only private backup of the original full runtime configuration and an in-place release with tested rollback. This is a DIFFERENT authorization from SCRAM role creation and host credential staging. No temporary application or new Caddy hostname will be created.

The source-only proposed new read-only mounts remain:
- `/var/run/postgresql:/var/run/postgresql:ro`
- `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo:/run/secrets/r31-dbstatus.conninfo:ro`

The status app remains disabled until a permanent release allows its two nonsecret flags. The feature serves pg_catalog metadata to an approved Firebase administrator only; customer financial rows, tenant reports and financial writes remain blocked.

## Status

```text
R31_STAGE4_PRIOR_SECURITY_PREFLIGHT=PASS_OPERATOR_REPORTED
R31_STAGE4_ORIGINAL_RUNTIME_PROFILE=SOURCE_READY_READ_ONLY
R31_STAGE4_POSTGRES_APP_SOCKET_AND_SECRET=NOT_MOUNTED
R31_STAGE4_PERMANENT_DEPLOYMENT=NOT_AUTHORIZED
R31_STAGE5_REAL_HTTPS_ADMIN_ACCEPTANCE=NOT_TESTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
