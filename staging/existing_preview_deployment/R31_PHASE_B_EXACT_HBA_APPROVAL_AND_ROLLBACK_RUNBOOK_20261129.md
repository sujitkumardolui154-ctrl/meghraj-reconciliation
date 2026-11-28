# R31 Phase B — Exact-Role HBA Change, DBA Approved Only

Date: 2026-11-29 IST. Prepared source; **no AWS or PostgreSQL edits performed by ChatGPT**.

## Previously established facts (do not repeat previous tests)

- PostgreSQL 16 `main`, `sbi_reconciliation_main` local host socket online.
- Dedicated `sbi_r31_dbstatus_login` successfully created under Phase A as NOLOGIN / PASSWORD NULL / NOINHERIT, with role-provision SQL's built-in privilege gate passed.
- Existing effective HBA catalog: parser errors 0, exact DB+role first plain match **peer** at rule 3 / line 124; previous rule 2 / line 123 is **SCRAM** but for another role. No complicated match candidates were reported.
- The financial reporting role `sbi_pr129_report_login` is separate and must not be used for admin status.

## Exactly one authorized PostgreSQL HBA change

New line to insert directly above the verified generic peer line:

```conf
local   sbi_reconciliation_main   sbi_r31_dbstatus_login   scram-sha-256
```

### Single bounded operator procedure

File `r31_phase_b_hba_exact_role_apply_approved_only.py` is a guarded operator-only mutation tool, **not** an automatic deployment. It:

1. Must run with host root privileges after DBA/security approval. It reads only the current PostgreSQL metadata to enforce the exact database/version, **NOLOGIN PASSWORD NULL** dedicated role, and first peer match. These immediate guards prevent an unexpected intervening change; they are not repeated historical QA.
2. Obtains the actual `SHOW hba_file` path from the host PostgreSQL service and requires a normal non-symlink PG16 `pg_hba.conf`; it never assumes a hard-coded `/etc` path.
3. Requires the exact, unique `local all all peer` anchor at line **124**, with no existing rule for this status role. Any different file or already-modified rule causes refusal without a file write.
4. Displays the scope, then demands explicit interactive typing of `AUTHORIZE_R31_EXACT_LOCAL_HBA_CHANGE`. That operator confirmation must follow an approved DBA change ticket and a confirmed rollback owner.
5. Makes one durable **root-only** backup under `/var/backups/sbi-r31-dbstatus-hba/` (0700 directory, 0600 backup). Atomic insertion preserves original HBA ownership and mode.
6. Uses only `pg_catalog.pg_hba_file_rules` to confirm zero parsing errors and new first exact candidate is `scram-sha-256` **before** sending one approved `pg_reload_conf()` request. It checks parsed rule classification again afterward. No restart, credentials, PostgreSQL role activation, new domain, network/port change, finance table or application deployment.
7. If a parser/reload step fails after file write, it attempts immediate atomic rollback from the private backup plus a reload. If the HBA file was modified again concurrently or rollback fails, it prints a STOP requiring DBA manual intervention. Do **not** blindly repeat.
8. Outputs `R31_DBSTATUS_ROLE_LOGIN=STILL_DISABLED` and `R31_DBSTATUS_ROLE_PASSWORD=STILL_NULL`. The next *separately authorized* action is secure password issuance while the role remains disabled, followed by guarded LOGIN activation.

## What the bounded edit does NOT prove

- HBA catalogue parsing/reload request alone does not prove the SCRAM authentication path is active for an actual role session. This mandatory connection check occurs **after** private password provisioning and LOGIN activation, with **one** real restricted-role session.
- The script does not prove the latest unrelated financial reports, tenant isolation or finance calculation engine. Do not repeat previous test suites.
- PostgreSQL local socket/secret is NOT mounted in the externally reachable login container; admin Database Status is not yet deployed.
- It is the DBA's responsibility to keep the root-only backup safe and to confirm the existing `postgres` admin peer connection remains usable. The role's non-login state makes the new SCRAM rule unusable until later approval.

## Approval boundary

**A request to 'prepare next' does not itself authorize editing live `pg_hba.conf`.** The operator must verify the approved change ticket and explicitly type the scoped authorization phrase in the AWS terminal. Do not run from unverified source, use `sudo` without the human approval, or paste database secrets here.

References: PostgreSQL 16 `https://www.postgresql.org/docs/16/auth-pg-hba-conf.html`, `https://www.postgresql.org/docs/16/view-pg-hba-file-rules.html`.

## Locks

`R31_HBA_EXACT_LOCAL_SCRAM=PREPARED_NOT_EXECUTED`
`R31_STATUS_ROLE=PHASE_A_NOLOGIN_PASSWORD_NULL`
`R31_STATUS_ROLE_PASSWORD=NOT_ISSUED`
`R31_STATUS_ROLE_LOGIN=DISABLED`
`R31_APP_POSTGRESQL_SOCKET_AND_SECRET=NOT_CONFIGURED`
`R31_PERMANENT_APPLICATION_DEPLOYMENT=NOT_AUTHORIZED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
