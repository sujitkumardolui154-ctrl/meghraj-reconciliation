# R31 — Phase A Dedicated Metadata-Only Role: Operator-Reported Success

Date: 2026-11-29 IST  
Evidence: user-provided AWS Lightsail terminal screenshot of the previously approved, SHA-pinned Phase A creation SQL.

```text
R31_DBSTATUS_ROLE_RESERVED=NOLOGIN_PASSWORD_NULL_METADATA_ONLY
R31_DBSTATUS_ROLE_ACTIVATION=NOT_PERFORMED
R31_DBSTATUS_FINANCIAL_APPLY=LOCKED
R31_DBSTATUS_PRODUCTION_RELEASE=BLOCKED
```

## Outcome

The operator ran the existing guarded transaction `r31_dbstatus_create_disabled_role_approved_only.sql` from source commit `fd3dcbadb3ab814d630a21333474162adf2d988c` against host PostgreSQL 16 `sbi_reconciliation_main`. The script reached its success messages, indicating the role was created and its built-in no-business-privilege checks completed without triggering a rollback.

- Role: `sbi_r31_dbstatus_login`
- Access: **NOLOGIN**, no password, NOINHERIT, non-superuser, NOBYPASSRLS, no database/role creation and no financial business-data privileges accepted by the guarded transaction.
- Existing central PostgreSQL, its invoice/payment summary views, finance report role `sbi_pr129_report_login`, Firebase/Caddy and Docker application are unchanged by this SQL.
- This is **not** proof of a successful restricted-role connection; the new identity is intentionally unusable until separate approval.

## Reused evidence — do not rerun

Previous operator checks established exact HBA rule ordering: an existing specific SCRAM rule for a different role, followed by generic **peer rule 3 / line 124** as the first plain match for this dedicated role. No HBA modification, reload or password issuance occurred. Earlier offline source and security suites are retained as passed in their tested scope.

## Minimum remaining steps for the admin-only Database Status feature

1. Phase B: independent DBA approval for the exact local-socket SCRAM rule *before* generic peer; preserve original HBA and prepare rollback, approve a password and set LOGIN for only the dedicated role. Validate one real restricted-role session and its zero business privileges after this deliberate security change.
2. Independently authorize the existing app's restricted local PostgreSQL socket access and protected credential file (not in GitHub or ChatGPT); financial summary SELECT permissions must **not** be given to the status role.
3. Authorize permanent same-host in-place image replacement using original verified rollback digest and unchanged Firebase/Caddy hostname.
4. Narrow real HTTPS admin/non-admin Database Status acceptance; employee finance-row access remains locked pending separately verified tenant isolation.

No optional historical tests or temporary application deployment are authorized.

```text
R31_DBSTATUS_PHASE_A_ROLE=CREATED_NOLOGIN_PASSWORD_NULL
R31_DBSTATUS_PHASE_B_SCRAM=NOT_APPLIED_OR_AUTHORIZED
R31_DBSTATUS_ROLE_LOGIN=DISABLED
R31_DBSTATUS_APP_POSTGRES_CONNECTION=NOT_CONFIGURED
R31_DBSTATUS_PERMANENT_DEPLOYMENT=NOT_PERFORMED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
