# R31 Phase B — Exact Local SCRAM Authentication and Dedicated Status Login

**2026-11-29 IST · DBA change package only · NOT EXECUTED · No optional QA or historical retest.**

## Evidence already accepted

- The host PostgreSQL 16 `main` and `sbi_reconciliation_main` database are online. Two finance summary views exist. Existing broad role `sbi_pr129_report_login` must not be used for Database Status.
- The dedicated role `sbi_r31_dbstatus_login` was successfully reserved through Phase A with `NOLOGIN`, `PASSWORD NULL`, `NOINHERIT`, zero business privileges and scoped session settings. Operator proof: `R31_DBSTATUS_ROLE_RESERVED=NOLOGIN_PASSWORD_NULL_METADATA_ONLY`.
- Effective HBA catalog rules prior to changes: local rule 2 line 123 is SCRAM for *another role*; general rule 3 line 124 is peer and is the first plain match for the new status login. Parser errors 0 and complex local rules 0.
- The administrator-only Database Status source is default OFF; it has never connected to PostgreSQL from the running app. It must receive a restricted metadata-only connection, NOT the existing financial SELECT role.

## Change scope approved separately from this document

1. One exact-role local PostgreSQL SCRAM authentication record, with no new TCP host/port or modification to other roles' HBA entries.
2. Issue one independent private random secret for the dedicated role, and change only that role from NOLOGIN to LOGIN under the guarded activation script.
3. One post-change restricted-role authentication session (mandatory new trust-boundary acceptance). No rereading financial data and no historical QA.
4. A bounded rollback of only the dedicated role/login and exact HBA change. The application socket mount and permanent deployment are separate pending approvals.

## Exact HBA line (PROPOSAL ONLY; not applied)

```conf
# R31 permanent administrator Database Status only
local   sbi_reconciliation_main   sbi_r31_dbstatus_login   scram-sha-256
```

Place immediately before the general `local all all peer` rule previously observed at line 124. Preserve the existing SCRAM rule for another role at the previous line and all other peer rules. Because PostgreSQL takes the first match without fallback, appending after the generic peer rule will not activate SCRAM. See https://www.postgresql.org/docs/16/auth-pg-hba-conf.html.

## DBA sequence — EACH mutating step needs independent change authorization

**A. Privately back up and review effective HBA.** In an authorized DBA terminal, obtain the *actual* `SHOW hba_file` path; privately compare it with the previously inspected rule order and any includes. Create a root-controlled, timestamped backup with restrictive ownership/mode. Preserve a working local `postgres` admin session. Confirm the HBA file that will be edited is the one loaded by PG16 `main`. No secret or full HBA text should be pasted into ChatGPT/GitHub.

**B. Add only the exact line above, then validate the parsed order.** Use the DBA-approved editor and backup. The parsed `pg_hba_file_rules` must have zero errors and the first actual candidate for `sbi_reconciliation_main` + `sbi_r31_dbstatus_login` must be `scram-sha-256` before generic peer. Parsing a changed file is not evidence it was loaded.

**C. Approved HBA reload.** Reload PostgreSQL configuration *only after* the backup and syntax/order review. This action changes effective authentication for connections matching the new rule and requires a rollback plan. No restart is necessary solely to reload HBA on PostgreSQL 16. Verify existing administrative peer access remains operational. The earlier source inspection did not perform this reload.

**D. Private SCRAM password while role remains NOLOGIN.** Within one approved interactive PostgreSQL superuser `psql` session, ensure `password_encryption` for that session is `scram-sha-256` (for example `SET password_encryption = 'scram-sha-256';`); then use the interactive `\password sbi_r31_dbstatus_login` meta-command. It prompts locally without echoing plaintext and stores an encrypted verifier. Do NOT paste a literal password into SQL, source control, ChatGPT, environment variables or shell history. The independent source explains this PostgreSQL-supported workflow: https://www.postgresql.org/docs/16/sql-alterrole.html.

**E. Explicit approval, then guarded LOGIN activation.** Run ONLY `r31_dbstatus_phase_b_activate_login_approved_only.sql`, pinned to its approved source SHA, using `psql -f - < FILE` from an existing privileged local socket session. It is an intentional PostgreSQL role-catalog WRITE. It aborts unless role remains disabled and least-privileged, the stored hash is SCRAM, and the parsed first matching HBA rule is SCRAM with no complex matchers or parser errors. It enables only LOGIN for the status role, with no financial grants, socket mount, application deploy or password output.

**F. Exactly one mandatory restricted-login acceptance.** Independently initiate one local-socket `psql` connection *as* `sbi_r31_dbstatus_login` and provide the password privately at the terminal prompt. Verify the database and session role identity plus `transaction_read_only=on`, and that finance-table SELECT/INSERT/UPDATE/DELETE, schema create, sequences and security-definer access remain unavailable via existing role privilege evidence. Do not inspect customer records. If connection is denied, stop; do not weaken the role or use the broader reporting login. A real password-authenticated session is needed because HBA file metadata cannot prove the loaded authentication path.

## Rollback — independently authorized, NO blanket finance changes

- If SCRAM rule amendment fails: restore the private backup of the precise original HBA file, revalidate and perform the approved reload. Ensure the original postgres admin peer connection works.
- If the dedicated login must be deactivated: use `r31_dbstatus_phase_b_disable_login_approved_only.sql` to set that role to `NOLOGIN PASSWORD NULL`. This does not forcibly terminate existing sessions, so the DBA must account for sessions in a controlled incident/rollback procedure.
- Never drop or revoke `sbi_pr129_report_login` or change the two finance summary views. Do not run the earlier disabled-role DROP script after login activation because it intentionally refuses active roles.
- Existing application image/Caddy/Firebase remain unchanged in this Phase B. Subsequent secret mount and permanent deployment need separate explicit approval.

## Operational status

```text
R31_DBSTATUS_PHASE_A_DISABLED_ROLE=CREATED_OPERATOR_CONFIRMED
R31_DBSTATUS_PHASE_B_SCRAM_HBA_RULE=DESIGN_ONLY_NOT_INSTALLED
R31_DBSTATUS_PHASE_B_HBA_RELOAD=NOT_EXECUTED
R31_DBSTATUS_PHASE_B_PRIVATE_PASSWORD=NOT_SET
R31_DBSTATUS_PHASE_B_LOGIN_ACTIVATION=NOT_EXECUTED
R31_DBSTATUS_PHASE_B_RESTRICTED_LOGIN_AUTH=NOT_TESTED
R31_DBSTATUS_APP_SOCKET_AND_SECRET=NOT_APPROVED
R31_DBSTATUS_PERMANENT_INPLACE_DEPLOYMENT=NOT_APPROVED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
