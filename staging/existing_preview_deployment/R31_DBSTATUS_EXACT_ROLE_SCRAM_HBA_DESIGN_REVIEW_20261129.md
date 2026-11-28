# R31 — Proposed Exact-Role Local SCRAM-SHA-256 Authentication Change

Date: 2026-11-29 IST. **SOURCE-ONLY DESIGN REVIEW. NO PostgreSQL HBA FILE EDIT, RELOAD, ROLE CREATION, PASSWORD SET, APPLICATION SOCKET MOUNT OR DEPLOYMENT HAS OCCURRED.**

## Evidence used (do not repeat unrelated QA)

Read-only operator HBA inventory: `pg16=true`, `role_exists=false`, `hba_parse_errors=0`, `local_rules=4`, `candidate_first_rule_number=3`, `candidate_first_method=peer`, `candidate_scram_rule_count=0`, `candidate_peer_rule_count=1`, `candidate_trust_rule_count=0`, `candidate_reject_rule_count=0`.

The role `sbi_r31_dbstatus_login` was also independently verified absent in the PostgreSQL catalog. It will **not** authenticate until independently approved role provisioning and LOGIN activation have been performed. Do NOT use the broader existing `sbi_pr129_report_login` account instead.

## Minimal PostgreSQL 16 rule proposal (text only, NOT a command)

```conf
# R31 — only the dedicated Database Status login on the central database
local   sbi_reconciliation_main   sbi_r31_dbstatus_login   scram-sha-256
```

- `local`: Unix-domain-socket access only. This does not open port 5432 or add a `host` rule.
- `sbi_reconciliation_main`: exact database only; do not use `all`.
- `sbi_r31_dbstatus_login`: exact role only; do not use `all` or `+role`.
- `scram-sha-256`: requires a separately provisioned, SCRAM-compatible private password. Do not store credentials in the HBA file, shell history, GitHub or ChatGPT.
- **Rule placement:** DBA must inspect the actual effective `pg_hba.conf` and any `include*`/`@` files, and place this specific rule before the first rule that matches the target local connection (currently first simple candidate is peer rule 3). Do not reorder or replace existing peer rules that other services rely on.

## Why not simply append?

PostgreSQL HBA authentication uses the first matching record, with no fallback on failure. Appending SCRAM after the peer rule would not cause the application connection to use SCRAM. `pg_catalog.pg_hba_file_rules` shows the present parsed configuration and rule order but does not prove which configuration was last loaded or a successful authentication. Validate actual behavior with the dedicated role after any approved reload.

## Required DBA review / decision before editing

1. Verify the exact host PostgreSQL 16 main config and `SHOW hba_file` privately on AWS. Check line 3's original database/user match, included files, regular expressions, `+role`, `sameuser`, `samerole`, quoted tokens and first-match precedence. The prior simplified inventory is **not** an exhaustive effective-match test.
2. Confirm the target role is initially provisioned by the separate guarded role script as `NOLOGIN PASSWORD NULL`, with no business privileges. Its role creation is a separate **explicitly authorized** database catalog write.
3. Confirm the chosen host socket is the intended permanent application's approved private route, and assess security implications of mounting it into an externally reachable, Firebase-authenticated Docker container. An exact HBA rule alone does NOT authorize a socket/secret mount.
4. Prepare private, root-controlled backups of the original effective HBA files and a rollback owner. Approve only the exact addition above; do not change existing roles' authentication, `listen_addresses`, PostgreSQL public ports, or other finance security settings.
5. After **separate explicit approval** of the HBA file change, apply only the exact rule, check `pg_hba_file_rules` error count and order **before** the controlled config reload. A reload is a server-level config change and must be approved independently. Preserve a simple rollback to original file plus approved reload.
6. After approved SCRAM password/LOGIN provisioning and *only then*, test a real local-socket session as the dedicated role. Confirm `session_user=current_user='sbi_r31_dbstatus_login'`, `current_database()='sbi_reconciliation_main'`, metadata catalog visible, no business relation/column SELECT, DML/DDL, sequences or SECURITY DEFINER access. Credentials must stay private. Denied finance SELECT is expected, not an app error.
7. Approve the permanent in-place login-image socket/secret mount only after authentication and restricted role tests pass. Enable only the default-OFF admin metadata page; run the minimum live admin/non-admin HTTPS checks, never expose raw finance summary views to employees.

## Separate provisions that this review does NOT grant

- DBA role creation or alteration, password issuance, HBA file edit, reload, socket mount, Docker network changes, Firebase changes, deployment or financial Apply.
- The prepared disabled-role SQL is **not** executed by this document. The rollback SQL is **not** executed by this document.
- Do not present a role with `NOLOGIN` as an active status endpoint. Do not treat the original `sbi_pr129_report_login` read-only financial reporting privileges as appropriate for an administrator's connectivity-only dashboard.

## Decision record

```text
R31_DBSTATUS_HBA_FIRST_SIMPLE_CANDIDATE=PEER_RULE_3
R31_DBSTATUS_TARGET_SCOPED_SCRAM_RULE=PROPOSED_NOT_APPLIED
R31_DBSTATUS_ROLE_PRESENT=NO
R31_DBSTATUS_HBA_CHANGE_APPROVAL=PENDING
R31_DBSTATUS_HBA_RELOAD=NOT_EXECUTED
R31_DBSTATUS_DISABLED_ROLE_PROVISIONING=NOT_EXECUTED
R31_DBSTATUS_PASSWORD_AND_LOGIN=NOT_CONFIGURED
R31_DBSTATUS_PERMANENT_AWS_DEPLOYMENT=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

References: PostgreSQL 16 documentation `https://www.postgresql.org/docs/16/auth-pg-hba-conf.html` and `https://www.postgresql.org/docs/16/view-pg-hba-file-rules.html`.
