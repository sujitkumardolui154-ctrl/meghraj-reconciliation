# R31 Phase B — Dedicated SCRAM LOGIN Activated; Actual Login Acceptance Pending

Date: 2026-11-29 IST. This document records operator-reported AWS terminal evidence only.

## New Phase B operator evidence

```text
R31_DBSTATUS_PHASE_B_LOGIN=ACTIVATED_AFTER_APPROVED_SCRAM_PREREQUISITES
R31_DBSTATUS_APP_SOCKET_SECRET=NOT_CONFIGURED_BY_THIS_SQL
R31_DBSTATUS_FINANCIAL_APPLY=LOCKED
R31_DBSTATUS_PRODUCTION_RELEASE=BLOCKED
```

The already approved guarded SQL inspected the dedicated role `sbi_r31_dbstatus_login`, required its SCRAM-format password verifier and exact-role first matching local HBA SCRAM entry, checked metadata-only business privilege restrictions, then enabled `LOGIN` without changing business data.

**Important limits:** This operator success proves that the activation script's guards passed and the dedicated role was switched to LOGIN. It does NOT prove a password-authenticated PostgreSQL session was established as that role. No application socket/secret was configured, no read-only page was deployed, and the finance reporting views have no verified employee tenant isolation.

## Exactly one newly mandatory acceptance

Run `r31_dbstatus_real_restricted_login_acceptance_readonly.sql` in an actual password-authenticated `psql` session over `/var/run/postgresql` as the **dedicated** `sbi_r31_dbstatus_login`, NOT as postgres or the broad financial reporting role. The query is a single READ ONLY transaction selecting system catalogs only, with an exact database/user/PG16 check, explicit role default read-only, two finance-view metadata identities, no business relation SELECT/UPDATE/DML grants, no inherited memberships, schema/database CREATE, sequences or callable SECURITY DEFINER routines.

It prints only one of:

```text
R31_DBSTATUS_REAL_RESTRICTED_LOGIN=PASS_METADATA_ONLY
STOP_R31_DBSTATUS_REAL_RESTRICTED_LOGIN_OR_PRIVILEGES
```

The command must use the **last password set** through the private PostgreSQL terminal prompts. Do not paste a password into ChatGPT or GitHub, store one in shell history, or include it in screenshots. A real login failure or STOP signal is a hard block: do not weaken privileges or use the broad `sbi_pr129_report_login` account.

Once this single real authentication check passes, Phase B can be accepted; the next separate stage is secure limited socket/secret integration into the existing Flask login application, subject to approved trust boundary. No historical QA reruns or temporary application deployment.

## Retained status

`R31_DBSTATUS_PHASE_B_HBA=APPLIED_OPERATOR_REPORTED`
`R31_DBSTATUS_PHASE_B_SCRAM_PASSWORD=SET_PRIVATELY_OPERATOR_REPORTED`
`R31_DBSTATUS_PHASE_B_LOGIN=ACTIVATED_OPERATOR_REPORTED`
`R31_DBSTATUS_PHASE_B_REAL_ROLE_SESSION=NOT_YET_TESTED`
`R31_DBSTATUS_APP_CONNECTION=NOT_CONFIGURED`
`R31_DBSTATUS_PERMANENT_DEPLOYMENT=BLOCKED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
