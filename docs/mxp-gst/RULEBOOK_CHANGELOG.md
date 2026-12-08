# MXP GST GPT PROMPT — GST Report — Approved 16-Column Format
## Version governance
Every rule change must be recorded in GitHub with version, date, rule IDs, rationale, approval status, QA evidence and release notes. Preserve prior versions. Proposed rules must not be represented as approved. Documentation changes do not authorize deployment or financial apply.
## v2.3 — October 2026 approved reference
Exact source month, fixed output structure; historical workbook is a format and logic development reference.
## v2.4 — Approved 2026-12-08
01 Fixed 16 columns in order: FY | Invoice Branch | Invoice Generate Location | Month | Invoice Date | Branch Code | Client Name | Branch Code | GST NO | Invoice No | Taxable Amount | CGST | SGST | Total Bill Amount | Error / Verification Flags | Original Extracted Branch Name.
02 Preserve exact source month (including OCT=26).
03 Historical matches provisional pending SOL master verification.
04 Explicit source LOCATION accepted when filename lacks city.
05 Include all requested invoice numbers; flag missing source.
06 No guessed codes, amounts or names.
07 Mandatory combined QA.
Preserve leading zeros and identical SOL codes in F/H. Client Name must be proper verified name, not generic SBI or error text. GSTIN: SBI 19AAACS8577K3ZK; SBI FUND 19AAACS7339D1ZB; non-SBI blank.
Retain seven approved worksheets: GST Fixed Output, Historical Branch Evidence, Error Verification, QA Summary, Rulebook v1.9, Exact Source Month Audit, Rulebook v2.3 Month.
## v2.5 — Proposed, pending output approval
01 Scan every populated worksheet row.
02 Support multiple invoices per worksheet.
03 Dynamically identify invoice headers/numbers.
04 Support summary and individual invoice layouts.
05 Independently search all sources for missing invoices.
06 Verify every blank output field.
07 Detect duplicate and conflicting values.
08 Record file/sheet/row/cell provenance.
09 Reconcile financial values to original sources.
10 Block certification if available values remain missing.
11 Use original branch name as primary matching input.
12 Apply SBI intelligent matching.
13 Search original and proper names in approved reference evidence.
14 Apply approved aliases, normalization and exceptions.
15 Missing location must not block verified branch matching.
16 Fuzzy matches are review candidates only.
17 Identical SOL IDs in F/H.
18 Preserve exact original branch name in P.
19 No generic names or error text in G.
20 Independently verify unresolved client names.
21 No previous monthly report dependency.
22 Historical files for logic development/testing only.
23 Maintain permanent approved matching master.
24 No hardcoded month/year/range.
25 Dynamic layout and financial field detection.
26 Intelligent original-to-official name mapping.
27 Billing location independent of branch geography.
28 Add verified aliases to permanent master after approval.
29 Never copy previous monthly financial transactions.
30 Test without prior monthly report.
### R1/R2/R3 history (reported, not independently certified here)
R1: source extraction correction, reported 328/363 financial records.
R2: uploaded branch/office master matching, reported 286/363 populated client names; unresolved candidates remain.
R3: independent source-driven engine; source layout inspection reported complete, implementation and combined QA pending.
R3 supersedes monthly-report dependency only upon approval; approved v2.4 remains baseline.
## Release controls
FINANCIAL_APPLY=LOCKED
PRODUCTION_RELEASE=BLOCKED
No application, database, routing or deployment change authorized by this documentation.

## Mandatory direct GitHub synchronization — owner instruction 2026-12-08
For every new or modified MXP-GST rule, directly commit the versioned rulebook change and release notes to the existing meghraj-reconciliation repository main branch in the same task. Do not create a separate repository or defer synchronization. Record approval status and commit SHA; report failures explicitly. Documentation-only updates preserve financial and production locks. Runtime changes require existing release controls.

## v2.5-R4 — Generalized intelligence rules (2026-12-08)
Owner scope clarification: rules and reusable intelligence only; do not regenerate the 363-invoice November report. Historical and current sample transactions are development/test fixtures, never runtime dependencies.
31. Accept arbitrary user-specified invoice ranges, months, years and record counts; derive expected scope dynamically.
32. Discover source layouts and scan all populated cells; isolate each invoice block and support summary tables. Unknown layouts enter review rather than silently dropping values.
33. Extract original branch text verbatim; normalize only a separate matching key. Match official names and approved aliases against the permanent master, corroborate embedded SOL and contextual evidence, quarantine conflicts. Closest-name candidates require corroboration or approval; never force a fuzzy match.
34. Resolve billing location independently using explicit source fields, reliable filename evidence and approved permanent location rules; never substitute branch geography without evidence.
35. Independently reconcile every populated and blank field against source; distinguish missing source, extraction failure, ambiguity and unsupported layout. Preserve exact service month and text SOL IDs.
36. Validate reusable logic on varied layouts, ranges and periods, including unseen examples, duplicate/conflicting invoices, leading zeros and missing fields. Do not require previous monthly outputs.
37. Maintain approved 16-column contract; version every rule update and directly commit to existing main repository with release notes and approval status.
Release note: scope clarified from batch-specific processing to general intelligence development. Rule specification updated; executable implementation and regression testing not certified. v2.4 remains approved baseline; v2.5 candidate controls pending final approval. No report regeneration, financial apply, deployment or runtime changes in this assignment.
