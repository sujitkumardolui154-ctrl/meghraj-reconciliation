# R31 Stage 3 — Secure Application-to-PostgreSQL Trust Boundary

Date: 2026-11-29 IST. Status: **SOURCE-ONLY PREPARED; CURRENT AWS LOGIN NOT CONNECTED OR CHANGED**. No historical or optional QA reruns.

## Existing verified baseline (reused)

- Phase B operator confirmed `R31_DBSTATUS_REAL_RESTRICTED_LOGIN=PASS_METADATA_ONLY`, `R31_DBSTATUS_PHASE_B_ACCEPTANCE=PASS`. The restricted dedicated role `sbi_r31_dbstatus_login` authenticates on existing local PostgreSQL socket for `sbi_reconciliation_main`, has no financial data privileges, and is default read-only.
- Exact local SCRAM HBA rule installed/reload requested and guarded role LOGIN activated. No need to rerun previous HBA discovery, host database verification, staged QA or Firebase login tests.
- Running public login `sbi-login-workspace` previously had nonprivileged UID 10001, read-only root filesystem, zero bound host ports and pinned original rollback image `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`.
- **No current container PostgreSQL socket or status credential mount**. The default-OFF database-status page is in *source only*, not deployed. Existing Caddy routes `/control-tower/*` to the login container.

## Stage 3 scope — ONLY the new trust boundary

**Boundary A — Host socket and original application metadata:**

- `r31_stage3_socket_container_boundary_readonly.py` reads the existing host PostgreSQL socket inode/mode and the original login's Docker metadata. It confirms that the socket is a Unix socket accessible to restricted UID10001, original immutable image still matches the baseline, the container is nonprivileged/rootfs read-only/no published ports, the runtime user is `10001:10001`, and there is no user-namespace remap that would invalidate host secret ownership assumptions.
- It refuses to proceed if socket missing, current image changed, DB-status already enabled, socket/secret already mounted, or unexpected host user mapping. It does not inspect finance rows, issue any SQL connection, launch/restart Docker, change HBA or print secrets.

**Boundary B — Private credential staging (owner/DBA-approved host write, separate from deployment):**

- `r31_stage3_stage_private_status_dsn_approved_only.py` **MUTATES only host secret filesystem** after interactive exact phrase `APPROVE_R31_PRIVATE_DBSTATUS_SECRET_STAGE_ONLY` and private double password prompt. It does not change a PostgreSQL password or create another database.
- Exact source host file: `/var/lib/sbi-r31-dbstatus/secrets/r31-dbstatus.conninfo` (parent directories root:root 0700, file owner UID:GID 10001:10001 mode 0600, no overwrite/symlink). Only the already-existing SCRAM password is used; the script never prints it or puts it in process args/environment/shell history.
- Exact eventual container mount (NOT done in Stage 3 source work): `/run/secrets/r31-dbstatus.conninfo` as a read-only single-file bind. The permanent app `SBI_R31_DB_STATUS_DSN_FILE` will point to that exact container path. Backend refuses alternate secret paths, libpq environment credential overrides, non-0600 non-owner secret files, a database other than `sbi_reconciliation_main`, user other than dedicated `sbi_r31_dbstatus_login`, nonlocal host, and unapproved libpq conninfo settings.
- Only if approved at Stage 4, bind the existing *socket directory* `/var/run/postgresql` read-only into the container at the same path, without `--network host`, PG TCP port publication, privileged container, Docker socket mount, PostgreSQL data directory mount, Firebase token copies or shared finance report role credentials.

**Source and image adjustments:**

- Database Status backend source still does `BEGIN TRANSACTION READ ONLY`, catalog-only summary object lookup, all-business-privilege zero check, exact database/role identity, and fails closed with HTTP 503 when unavailable. It does **not** query customer financial rows.
- The permanent status-only image includes `psycopg[binary]` and the prepared `/run/secrets` directory but does **not** include a secret or socket at build time.
- Unconfigured optional owner-evidence API source was excluded from the Stage 3 candidate image. Staging QA PostgreSQL writers and broad staging routes remain excluded/disabled.

## Required operator order, no repetition of previous tests

1. From a pinned clean Git checkout, run the **one new mandatory host socket-to-container boundary inventory**. This is required because the credential/socket mount is a genuinely new security boundary; it is not a repeat of Phase B tests.
2. **After a distinct authorized change decision**, stage the private DSN file using the provided interactive operator script. If password confirmation fails or the file already exists, stop; never overwrite or echo it. This step does not deploy or enable any app route.
3. Separately approve Stage 4 **permanent in-place release**, preserving complete original runtime mounts/network environment and rollback image, using only the two narrowly scoped bind mounts and two nonsecret environment settings. Do not deploy a temporary login app or replace Caddy/hostname.
4. After Stage 4, confirm one real Firebase administrator can open `/control-tower/database-status` and receive live metadata only, while non-admin/anonymous cannot; never claim live connectivity from source-only tests.

## Source-only acceptance (changed boundary only)

`test_r31_stage3_connection_contract.py` contains five offline tests for strict secret path, denial of libpq env overrides, restricted UID/secret file properties, password-quoting contract and read-only Docker host boundary source. Reuse all earlier unrelated unit test passes.

## Status

`R31_PHASE_B_ACTUAL_RESTRICTED_LOGIN=PASS_OPERATOR_REPORTED`
`R31_STAGE3_SECURE_APP_CONNECTION_SOURCE=PREPARED_NOT_DEPLOYED`
`R31_STAGE3_SOCKET_CONTAINER_BOUNDARY=NOT_YET_TESTED`
`R31_STAGE3_PRIVATE_SECRET_FILE=NOT_CREATED`
`R31_STAGE3_APP_SECRET_AND_SOCKET_MOUNTS=NOT_CONNECTED`
`R31_STAGE4_PERMANENT_IN_PLACE_DEPLOYMENT=NOT_APPROVED`
`R31_STAGE5_ADMIN_HTTPS_ACCEPTANCE=NOT_TESTED`
`R31_EMPLOYEE_FINANCIAL_REPORTS=BLOCKED_NO_VERIFIED_TENANT_ISOLATION`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
