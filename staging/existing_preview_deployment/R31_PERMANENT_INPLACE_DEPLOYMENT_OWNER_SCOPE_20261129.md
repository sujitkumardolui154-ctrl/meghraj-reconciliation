# R31 — Permanent In-Place Deployment Scope (Owner Direction)

**Date:** 2026-11-29 IST  
**Owner direction:** **NO TEMPORARY APPLICATION DEPLOYMENT.** The intended R31 business capability must be a durable, maintainable update of the existing SBI Reconciliation Workspace on the **same AWS Lightsail host**, at **https://sbi-preview.13-232-241-221.sslip.io/login**, with the existing Firebase login and Caddy routing preserved. No second public platform or domain purchase.

## Critical distinction

The prior `r31_inplace_single_route_qa.py` returns fixed **synthetic QA markers** only (`QA-A`, `QA-B`) from a dedicated isolated QA PostgreSQL instance. That is a **test-only proof endpoint**, not a production business-data reconciliation/API integration. The current tracked `app.py` reports `financial_data_connected=False`; do **not** deploy the synthetic-only API as the permanent customer/employee financial product and label it complete.

The owner **does not authorize a temporary application deployment**. This document records permanent installation as the future business goal; it does **not** authorize applying changes to the running AWS host today.

## Minimal permanent implementation path

1. Design/develop the **actual durable feature** in the existing application codebase (existing hostname and Firebase session), with clear and independently reviewed data source. No real financial-calculation/Apply capability is inferred or enabled from QA.
2. Preserve per-employee authorization and a restricted database role boundary; protect secrets, keep the database unpublished, and ensure transactions remain read-only until the financial Apply feature is separately approved.
3. Create a rollback-capable permanent release candidate in the existing Lightsail application. An independent deployment operator/security reviewer must approve the network, secrets, IAM, rollback plan and pre/post unchanged financial locks before the permanent in-place release.
4. Verify the **mandatory real HTTPS two-owner isolation** on the permanent candidate with two separately approved non-customer synthetic fixtures in the *isolated QA database*, if using the QA evidence path. **Only the fixtures are short-lived**. After test, remove fixtures with independent zero-row verification; the intended production application remains installed.
5. The QA route may be disabled or removed after the QA phase; do not confuse it with the durable business feature. A permanent read-only business API must have its own separately reviewed purpose/data source.
6. Validate baseline image and Caddy fingerprints, existing staff login, failure paths and financial lock continuity; deploy no historical or real finance writes without separate authorization.

## Already-passed tests — reuse, do not rerun unchanged

- Two distinct real non-admin Firebase users authenticated on the existing HTTPS origin.
- Operator-attested Firebase identities matched the protected QA PG role map.
- Isolated QA PG forced RLS roles/catalog checks and no-public-port state.
- Single-route synthetic QA candidate **11/11 offline tests**.
- Existing Lightsail login and Caddy read-only security baseline.

These PASS results have precise scopes and do **not** establish production business-data tenancy.

## Mandatory remaining verification

- Securely implemented and explicitly authorized permanent read-only application integration and rollback path.
- Actual HTTPS A/B own-only data acceptance with separately approved synthetic evidence and verified cleanup, using the right employee-to-role mapping; no route status 401 / empty data shortcut.
- Final operator security validation of the released feature and `FINANCIAL_APPLY=LOCKED` / `PRODUCTION_RELEASE=BLOCKED` until independent release gates are met.

## What is not authorized

- No temporary application deployment; no automatic permanent AWS deployment either without explicit runtime change approval.
- No enabling `SBI_R31_PRIVATE_STAGING_ENABLED` in the public login (registers broader QA functionality, including a receipt-sync write route).
- No direct mounting of protected QA PostgreSQL credentials into the running public login or joining it to the isolated database network without a reviewed security boundary.
- No real customer/SBI data inserted into QA, no production PostgreSQL financial writes, no new Firebase credential or claim changes.
- No representing the synthetic-only route as completed permanent business functionality.
- No repeated optional broker/mTLS test suites unless the selected security design actually requires them.

## Status

```text
R31_OWNER_DEPLOYMENT_MODE=PERMANENT_INPLACE_EXISTING_LIGHTSAIL
R31_TEMPORARY_APPLICATION_DEPLOYMENT=NOT_AUTHORIZED
R31_SYNTHETIC_QA_FIXTURES=SHORT_LIVED_ONLY_IF_SEPARATELY_APPROVED
R31_PERMANENT_BUSINESS_API=NOT_YET_IMPLEMENTED_OR_DEPLOYED
R31_REAL_HTTPS_TWO_OWNER_RLS=NOT_TESTED
R31_PERMANENT_RUNTIME_CHANGE_AUTHORIZATION=NOT_GRANTED
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
```
