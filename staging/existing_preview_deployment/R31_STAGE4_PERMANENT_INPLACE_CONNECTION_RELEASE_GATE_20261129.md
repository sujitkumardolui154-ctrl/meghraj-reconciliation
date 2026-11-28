# R31 Stage 4 — Permanent In-Place Database Status Release: Minimum Approved Plan

**2026-11-29 IST. PREPARATION ONLY; NO AWS runtime modifications, no new app, no public database port.**

## Current verified evidence — do not rerun

1. Exact PostgreSQL host socket and dedicated role `sbi_r31_dbstatus_login` authenticates using SCRAM; `R31_DBSTATUS_REAL_RESTRICTED_LOGIN=PASS_METADATA_ONLY`.
2. Stage 3 host socket and original login container security check passed; original `sbi-login-workspace` running as nonroot 10001:10001 with read-only rootfs and original image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`, with no PG mounts.
3. User confirmed protected host credential file creation:
   `R31_STAGE3_PRIVATE_DSN_FILE=CREATED_UID10001_MODE0600`; root-only 0700 parent directories. No password disclosed, app mounts not performed, no deployment.
4. Stage 3 changed-contract source testing `R31_STAGE3_NEW_BOUNDARY_OFFLINE_QA=PASS`; previous project QA need not repeat.

## ONE new, read-only Stage 4 host check

Run `r31_stage4_private_secret_runtime_delta_readonly.py` from pinned clean source and as root. It checks the host credential file's **metadata only** (does not read the DSN/password), unchanged original running login image and profile, network/mount/environment **counts only**, and absence of preexisting PostgreSQL mounts / status flags. It refuses changed/ambiguous identities, incorrect secret owner/mode, or source drift. It neither calls PostgreSQL nor runs Docker with mutations. Do not paste Docker inspect output or secret contents into chat.

## Exact authorized changes proposed for Stage 4 (not executed)

- Build a new immutable version of the **existing** login service from `staging/aws_login_v150/Dockerfile.r31_permanent_admin_db_status_candidate`, pinned to an explicitly reviewed source SHA and image digest. No temporary application or new public URL. Preserve Firebase/Caddy/Control Tower behavior and all existing *approved* mounts, networks, nonsecret environment and runtime security options.
- Preserve `USER 10001:10001`, immutable read-only root filesystem, nonprivileged mode, no host ports, no host network, no docker.sock, no PG data directories, no finance SQL grants.
- Add **only** these read-only binds to the permanent login runtime:
  1. `/var/run/postgresql:/var/run/postgresql:ro` (directory; local Unix socket transport).
  2. `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo:/run/secrets/r31-dbstatus.conninfo:ro` (single file, UID10001, mode 0600).
- Add precisely two nonsecret environment assignments:
  - `SBI_R31_DB_STATUS_ENABLED=admin-readonly-metadata-v1`
  - `SBI_R31_DB_STATUS_DSN_FILE=/run/secrets/r31-dbstatus.conninfo`
- Database Status backend loads DSN from that exact file and accepts only `sbi_reconciliation_main`, `sbi_r31_dbstatus_login`, `/var/run/postgresql`, 5432. It begins read-only SQL, queries only `pg_catalog`, rechecks role has zero financial table privileges, and fails closed on missing socket/secret or unapproved role.
- Keep existing Caddy config and exact URL `https://sbi-preview.13-232-241-221.sslip.io/login`. `/control-tower/*` already routes to the login service. Do not expose the metadata status feature to normal employees; require real enabled Firebase `dil_dashboard=true` and `dil_admin=true` claims.
- Keep `FINANCIAL_APPLY=LOCKED` and `PRODUCTION_RELEASE=BLOCKED`. Status feature release is not authorization for general employee financial reporting or reconciliation calculations.

## Production change critical safeguard

**Docker does not support attaching new bind mounts to an existing running container without recreating the container.** Therefore a permanent in-place release requires saving a **private host-only** backup of the real container configuration (it may contain credentials), checking any compose/orchestrator definitions and named network aliases, building and inspecting the exact image, and approving a brief cutover with an owner and tested rollback to the original pinned image. Never place full `docker inspect`, raw environment values, secrets or config backup in GitHub/chat. Preserve existing Firebase volumes, session secrets, network endpoint name and Caddy service discovery. Do not create a second public application or switch domains.

The source-only candidate Dockerfile is NOT an executable release manifest. Do not guess `docker run` arguments or replace the original container until a real operator-provided sanitized inventory confirms exact runtime reconstruction. Do not print password or password-derived hashes.

## Post-release acceptance (Stage 5, one new trust-boundary check)

- Authenticated, enabled real Firebase administrator: status route returns live `pg_catalog` identity, two summary-object metadata counts, zero financial business privileges. Connected only on actual 200 response.
- Real non-admin and anonymous: both denied; unsafe methods denied; failed socket or secret returns unavailable, never false success.
- Validate original `/login` and `/dashboard` continue to work; rollback to exact previous image/runtime if not. No historical finance allocation QA reruns.
- Do not confuse successful status-only rollout with financial production release, which remains blocked until separate owner-scoped tenant isolation and engine approval.

## Current flags

```text
R31_STAGE3_PRIVATE_CREDENTIAL=COMPLETE_OPERATOR_REPORTED
R31_STAGE4_READONLY_RUNTIME_DELTA_PREFLIGHT=PREPARED_NOT_EXECUTED
R31_STAGE4_PERMANENT_APP_IMAGE=NOT_BUILT_OR_DEPLOYED
R31_STAGE4_RUNTIME_SOCKET_SECRET_MOUNTS=NOT_CONFIGURED
R31_STAGE5_LIVE_HTTPS_ADMIN_STATUS=NOT_VERIFIED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
