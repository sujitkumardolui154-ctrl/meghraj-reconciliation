# R31 Single-Route Candidate — Targeted Offline QA Operator Receipt

Date: 2026-11-29 (IST)
Branch: `feature/sbi-r31-inplace-single-route-candidate-20261129`
Reviewed candidate SHA provided in prior AWS command: `6b2ac641276c849cfe19d59f3fcf11eb549ac9e4`.
Evidence: user-supplied AWS terminal output, **not independently collected**.

```text
Ran 11 tests in 0.132s

OK
R31_SINGLE_ROUTE_TARGETED_OFFLINE_TESTS=PASS
```

The 11 new source/unit tests against fake Firebase session objects and a mocked PostgreSQL adapter completed successfully. No real Firebase, HTTP tenant isolation, SQL connection, Docker network change or data modification is proved by these test outputs.

The current message did **not** include the preceding `R31_SINGLE_ROUTE_SOURCE_*` source checker lines. Therefore its separate source-verification PASS is not independently established from the displayed excerpt; do not backfill it.

Previously recorded operator findings can be reused within their narrow scopes:
- Existing public HTTPS login: two real non-admin Firebase accounts passed login/session.
- Private QA PostgreSQL 16: forced-RLS catalog and two role mappings passed.
- Operator-entered test emails matched protected Firebase→PostgreSQL QA approval map.
- Running login image: the R31.11.4 feature flags were not enabled/confirmed; candidate module unverified; anonymous QA path returned HTTP 401, which does **not** prove route registration.
- In-place source review identified the broad staging flag could register a writable QA receipt sync endpoint, so it must not be switched on to conduct this test.

Remaining mandatory authorization:
1. Review exact running AWS image/Caddy/network/secret-mount metadata, **read only**.
2. Independently approve single-route runtime trust boundary and any deployment/rollback plan.
3. Independently approve synthetic fixture lifecycle for real A/B HTTP-positive and cross-owner negative tests; zero existing source rows cannot prove row filtering.
4. Approve changes to the existing public URL security/access design; do not infer network privacy from Firebase authentication.
5. Real HTTPS-to-PostgreSQL, both tenant directions, session revocation, method/header spoofing, rate limit, TLS/ingress and cleanup acceptance remain separate.

No AWS deployment, financial writes or authorization is claimed.

`R31_SINGLE_ROUTE_LIVE_HTTPS_RLS=NOT_TESTED`
`R31_SINGLE_ROUTE_AWS_DEPLOYMENT=NOT_PERFORMED`
`FINANCIAL_APPLY=LOCKED`
`PRODUCTION_RELEASE=BLOCKED`
