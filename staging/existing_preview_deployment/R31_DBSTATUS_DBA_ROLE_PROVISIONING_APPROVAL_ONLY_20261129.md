# R31 — One-Time DBA Role Provisioning Approval Package (NOT AN EXECUTION SCRIPT)

Date: 2026-11-29 IST. Provisioning status: **PENDING EXPLICIT APPROVAL — NO DATABASE MUTATIONS PERFORMED**.

## Purpose

Grant the existing Flask app's administrator-only *Database Status* page the ability to validate PostgreSQL catalog health **without** exposing the existing `sbi_pr129_report_login` financial-summary SELECT credentials. Do not create another database, do not deploy a temporary app, do not open port 5432 publicly.

## Required exact identity and privileges

- Host: existing Lightsail PostgreSQL 16 `main` cluster; database: `sbi_reconciliation_main`; connection: approved local Unix socket `/var/run/postgresql` only; application runtime remains non-root UID 10001.
- New distinct login: `sbi_r31_dbstatus_login`. It **does not exist yet**, per read-only operator catalog on 2026-11-29. Do not modify the broader `sbi_pr129_report_login` or existing finance schemas/roles.
- PostgreSQL role attributes: LOGIN; NOSUPERUSER; NOCREATEDB; NOCREATEROLE; NOREPLICATION; NOBYPASSRLS; NOINHERIT. No direct grants, memberships or ownership on business tables, views, schemas, sequences or SECURITY DEFINER routines.
- Effective (including inherited or PUBLIC) SELECT/column SELECT, DML/column UPDATE, business schema CREATE, database CREATE, sequence USAGE/SELECT and callable business SECURITY DEFINER privileges **must all equal zero**, tested under the new role, not inferred from intended DDL.
- Use only the minimal CONNECT ability and standard `pg_catalog` visibility needed to verify database identity and existence of the two summaries. **No SELECT on the summaries themselves.** The status page must say `METADATA ONLY`, not claim finance reports are accessible.
- Any existing PUBLIC grants or unsafe `search_path`/role setting that undermine this restriction must be reviewed before approval; do not revoke shared PUBLIC privileges on a live database without a separate impact analysis.
- Issue a unique randomly generated password via an approved operator secret channel and keep it out of shell history, Docker image, GitHub and ChatGPT. Review PG HBA local socket SCRAM/password authentication for the dedicated role and avoid exposing new network ports. No proof of current PG HBA suitability is recorded yet.

## Required acceptance order (minimum)

1. **Explicit owner/DBA authorization** for role creation and corresponding restricted local authentication policy. This is a database security write operation and is *not* implied by earlier source-test approval.
2. DBA performs one approved, reversible role provisioning procedure with rollback owner, and verifies the exact login through a live restricted-role session. Do not silently reuse the broader reporting role.
3. Rerun **only** existing `r31_dbstatus_metadata_only_role_preflight.sql`. Expected: `role_exists=true`, `restricted_login=true`, `member_of_other_roles=0`, all business read/write/schema CREATE/sequence/SECURITY DEFINER counts `0`, `database_create_privilege=false`.
4. Security owner separately approves connection of the **existing** authenticated login container to the local socket and mounts the dedicated non-root-readable secret as a single read-only `/run/secrets/` file, with a specific immutable image rollback plan. No application deployment before this independent decision.
5. Permanent in-place application image update, retaining the same Caddy hostname and Firebase identity. Enable **only** admin database status feature. Minimal real HTTPS acceptance: authorized admin sees actual live PG catalog health, non-admin/anonymous are refused, failed DB connection returns unavailable. No invoice/payment row exposure or financial Apply.

## Rollback requirements

- Prior login image digest independently pinned: `sha256:f1b4c1376a4665de8eea49bb8c18283d743622549a3d4206ca445df32bb262f5`. Availability observed; **rollback has not been executed**.
- Retain original Caddy routing, Firebase session middleware and configuration baseline. No broad QA staging flags or QA PostgreSQL networks/secrets in the permanent app.
- If connection approval/test fails, leave the existing login untouched (or revert to its verified digest if an explicitly approved update was already made), disable feature, unmount only dedicated status secret/socket, and revoke only the dedicated role once its sessions and business dependencies have been assessed. No blanket DROP/REVOKE on existing database financial roles.

## Important approvals not yet granted

`R31_DBSTATUS_DEDICATED_ROLE_CREATE=PENDING_EXPLICIT_APPROVAL`
`R31_DBSTATUS_PG_HBA_SOCKET_AUTH=NOT_REVIEWED`
`R31_DBSTATUS_RUNTIME_SECRET_MOUNT=NOT_AUTHORIZED`
`R31_DBSTATUS_PERMANENT_INPLACE_RELEASE=NOT_AUTHORIZED`
`R31_DBSTATUS_EMPLOYEE_FINANCIAL_REPORTS=BLOCKED_UNVERIFIED_RLS`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
