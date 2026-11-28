# R31 — Exact Local HBA Rule Order Operator Evidence

Date: 2026-11-29 IST. Evidence: operator's AWS Lightsail terminal screenshot of SHA-pinned read-only catalog check at `cf1469880c81a02b4a7a00032f9f26a07514b16a`. **No configuration edited or reloaded.**

```text
scope=R31_DBSTATUS_EXACT_LOCAL_HBA_ORDER_READONLY
hba_parse_errors=0
local_rule_count=4
first_plain_matching_rule=3
first_plain_matching_method=peer
complex_local_rules_needing_private_DBA_review=0
rule 1: line 118, peer, database ALL, role OTHER, plain_candidate=false
rule 2: line 123, scram-sha-256, database EXACT, role OTHER, plain_candidate=false
rule 3: line 124, peer, database ALL, role ALL, plain_candidate=true
rule 6: line 131, peer, database OTHER, role ALL, plain_candidate=false
hba_modified=false
hba_reloaded=false
role_created=false
deployment_authorized=false
financial_apply_locked=true
production_release_blocked=true
R31_DBSTATUS_EXACT_HBA_ORDER_REVIEW=COMPLETED
```

## Interpretation and narrow recommendation

- The existing SCRAM rule at line 123 does not match the intended dedicated role `sbi_r31_dbstatus_login` according to the catalog classifications; do **not** overwrite or repurpose that role's HBA rule.
- The first plain matching rule for the requested database and role is the generic `peer` at line 124. The output reports no complex local matcher candidates. This remains read-only catalog evidence, not proof of the loaded HBA state or a successful credentialed connection.
- **Proposed only, NOT applied:** an exact local-socket rule `local sbi_reconciliation_main sbi_r31_dbstatus_login scram-sha-256` immediately before the existing generic peer rule. Preserve existing peer and specific SCRAM rules, original Caddy/Firebase, unchanged hostname and all financial locks.
- This change requires explicit DBA security change approval, backup of the original HBA file, reviewed actual include/order, planned rollback and independently authorized reload.
- The intended role was last verified **absent**. Its disabled NOLOGIN/PASSWORD NULL creation script is prepared but NOT executed; DBA role creation needs separate authorization. Even after that disabled role exists, the new HBA rule alone cannot authenticate it until separately authorized SCRAM password and LOGIN activation.
- Do not publish the unisolated financial summary views to employees. The administrator-only Database Status application remains default disabled and unconnected.

## Next decision

Obtain explicit DBA/owner approval for **Phase A only**: the dedicated `NOLOGIN PASSWORD NULL` role reservation. Do not run the role creation SQL until granted. A separate approval will be needed for HBA modification/reload, SCRAM credentials/login activation, socket/secret and permanent in-place deployment.

```text
R31_DBSTATUS_HBA_ORDER=VERIFIED_OPERATOR_REPORTED
R31_DBSTATUS_FIRST_MATCH=PEER_RULE_3_LINE_124
R31_DBSTATUS_EXACT_SCRAM_RULE=PROPOSED_NOT_APPLIED
R31_DBSTATUS_ROLE_EXISTS=NO_AS_LAST_VERIFIED
R31_DBSTATUS_ROLE_CREATE=PENDING_EXPLICIT_DBA_AUTHORIZATION
R31_DBSTATUS_HBA_CHANGE_AND_RELOAD=NOT_AUTHORIZED
R31_DBSTATUS_PERMANENT_DEPLOYMENT=BLOCKED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
