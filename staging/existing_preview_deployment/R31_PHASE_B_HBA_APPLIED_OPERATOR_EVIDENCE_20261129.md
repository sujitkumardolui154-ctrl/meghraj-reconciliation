# R31 Phase B — Exact Local SCRAM HBA Rule: Operator-Reported Success

Date: 2026-11-29 IST.
Source: user-posted AWS Lightsail terminal result after running approved guarded HBA script at source commit `ea5a5231f0a9f0f93bc02509a864f38e590f5227`.

```text
R31_HBA_TARGET=EXACT_DB_AND_ROLE_LOCAL_SCRAM_ONLY
R31_HBA_BASELINE=PEER_LINE_124
R31_HBA_ROLE=NOLOGIN_PASSWORD_NULL
R31_HBA_EFFECT=REQUIRES_DB_SUPERUSER_APPROVAL
R31_HBA_ROOT_ONLY_BACKUP=CREATED
R31_HBA_EXACT_LOCAL_SCRAM_RULE=INSTALLED_AND_RELOAD_REQUESTED
R31_HBA_ORIGINAL_BACKUP=RETAINED_ROOT_ONLY
R31_DBSTATUS_ROLE_LOGIN=STILL_DISABLED
R31_DBSTATUS_ROLE_PASSWORD=STILL_NULL
R31_DBSTATUS_SOCKET_SECRET=NOT_CONFIGURED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```

## Scope of acceptance

The script's HBA file backup, exact-role line insertion, parsed-rule checks and PostgreSQL reload request completed without reported error. **Reload requested is not independent proof that authentication succeeded under the newly loaded rule.** The dedicated role remains `NOLOGIN PASSWORD NULL`; it cannot yet authenticate.

The script did not install any password, enable LOGIN, mount a PostgreSQL socket into the existing application, release financial operations, change Firebase/Caddy, or deploy the Database Status UI.

## Next mandatory action only

After separate DBA authorization, privately set a SCRAM-SHA-256 password using an interactive `psql \password sbi_r31_dbstatus_login` prompt while the role remains NOLOGIN. Never place the secret in ChatGPT, GitHub, shell history, command arguments or screenshots. Then run the already prepared exact-source guarded `r31_dbstatus_phase_b_activate_login_approved_only.sql` and make **one** real local-socket metadata-only session as the restricted user to confirm authentication. Stop on any safety gate, do not bypass by granting finance SELECT, editing extra HBA rules or switching to `sbi_pr129_report_login`.

No historical or optional QA reruns.

```text
R31_PHASE_B_EXACT_HBA=APPLIED_AND_RELOAD_REQUESTED_OPERATOR_REPORTED
R31_PHASE_B_BACKUP=CREATED_ROOT_ONLY_OPERATOR_REPORTED
R31_DBSTATUS_ROLE_LOGIN=NOLOGIN
R31_DBSTATUS_PASSWORD=NULL
R31_DBSTATUS_ACTUAL_SCRAM_SESSION=NOT_YET_VERIFIED
R31_DBSTATUS_APPLICATION_CONNECTION=NOT_CONFIGURED
R31_PERMANENT_DEPLOYMENT=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
