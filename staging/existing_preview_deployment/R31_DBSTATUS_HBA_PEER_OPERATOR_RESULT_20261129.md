# R31 — Host PostgreSQL Local Authentication Inventory: Operator Result

Date: 2026-11-29 IST. Source: user-supplied AWS Lightsail terminal screenshot showing the GitHub-pinned `r31_dbstatus_host_hba_readonly.sql` result. Recorded by operator report; no database configuration change performed by this document.

```text
{"scope":"R31_DBSTATUS_LOCAL_PG_HBA_READONLY",
 "pg16":true,
 "role_exists":false,
 "hba_parse_errors":0,
 "local_rules":4,
 "candidate_first_rule_number":3,
 "candidate_first_method":"peer",
 "candidate_scram_rule_count":0,
 "candidate_peer_rule_count":1,
 "candidate_trust_rule_count":0,
 "candidate_reject_rule_count":0,
 "review_order_and_role_group_rules":true,
 "hba_modified":false,
 "credentials_created":false,
 "financial_apply_locked":true,
 "production_release_blocked":true}
R31_DBSTATUS_HOST_AUTH_INVENTORY=COMPLETED
```

## Required interpretation

- PostgreSQL 16 HBA file parses without errors. The catalog query's candidate rules show rule 3 / `peer` first. These are candidate rule classifications, **not** proof of a successful actual connection by the intended application identity.
- Role `sbi_r31_dbstatus_login` remains absent. No credential has been created and no HBA configuration was changed.
- Peer authentication is based on the local operating system identity, not a SCRAM password. The proposed permanent Flask process runs as restricted container UID10001. Do not assume the peer username matches the intended database login or that an appropriate `pg_ident` map exists.
- There are no SCRAM rules among the HBA candidates returned by the limited inventory. This does **not** establish that SCRAM can never be used; it means the intended exact role/database local-socket auth must be separately reviewed and configured before password LOGIN activation.
- The catalog's candidate matching only considers literal user/database names and `all`, and is NOT a substitute for a precise `pg_hba.conf` first-match review, including `+role` groups, `sameuser` and include files.
- Existing PostgreSQL services, finance schema, read-only report role and Firebase login must remain untouched.

## Minimum mandatory actions, without historical retesting

1. An authorized DBA reviews the exact first-match effective local HBA rule and `pg_ident`/peer mapping possibilities privately on AWS. No full credentials or private HBA content should be pasted into ChatGPT.
2. Decide the narrowest approved authentication boundary for **only** database `sbi_reconciliation_main`, role `sbi_r31_dbstatus_login`, local Unix-socket connections: an exact SCRAM-SHA-256 entry placed before the generic peer rule is one option, but changes to HBA need independent DBA approval, backup and rollback. A narrowly reviewed peer-to-dedicated-role mapping is an alternative if technically and operationally valid.
3. **Disabled role reservation is a separate database catalog write** and remains optional until explicit owner/DBA approval. Prepared script creates a `NOLOGIN PASSWORD NULL` role, so it does not solve peer authentication on its own. Do not run it merely to obtain a PASS label.
4. Only after auth and provisioned-role privilege approval, activate credentials using a private operator workflow, never here or in GitHub, then validate actual login as restricted role before permanent in-place application release.
5. The admin-only live Database Status route and HTTPS deployment are still unapproved. This must not be confused with employee financial-data integration, which remains blocked by missing tenant isolation.

```text
R31_DBSTATUS_HBA_INVENTORY=COMPLETED_PEER_FIRST_RULE_3
R31_DBSTATUS_ROLE_EXISTS=NO
R31_DBSTATUS_PASSWORD_AUTH=NOT_CONFIGURED_FOR_INTENDED_ROLE
R31_DBSTATUS_ROLE_PROVISIONING=AWAITING_EXPLICIT_DBA_AUTHORIZATION
R31_DBSTATUS_APP_DB_CONNECTION=NOT_CONFIGURED
R31_DBSTATUS_INPLACE_DEPLOYMENT=NOT_APPROVED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
