# V2.5 FINAL — sanitized rulebook excerpt
Rules 56–62: Filename, explicit source location, issuer headers and approved template mappings; no customer geography inference; conflicts blank; evidence retained. Explicit source issuing location takes priority over filename inference.
63: Master reference only.
64: Requested source invoice scope only; retain missing requested invoices.
65: Unused branches excluded from QA.
66: Learn only verified business corrections.
67: Resolve supported aliases and SOL identities.
68: Normalize before review.
69: Suppress successful verification markers from error flags.
70: Flag unresolved mandatory values and contradictions.
71: Retain unresolved invoices.
72: Preserve raw source branch.
73: Persist explicitly approved corrections with evidence and backup.
74: Deliver approved workbook only.
75: Manual review does not block workbook delivery.
76: Field-level A/B/C/D classification.
77: A direct verified automatic.
78: B evidence-supported automatic.
79: Exhaust eligible intelligence before C.
80: D conflicts require verified resolution.
81: Only C/D review flags in Column O.
82: Preserve 16 columns.
83: Retain verified fields.
84: Reuse approved corrections.
85: Retain internal classification evidence.
86: Requested invoice absent from original sources: retain invoice number in J only; all other fields including O blank; no manual review or further action. Conflicts remain reviewable.
Month: preserve exact displayed source month; never substitute invoice date or filename. For present source invoices with unverified month, leave blank and flag. Rule 86 takes precedence for absent invoices.

This excerpt excludes private business identifiers and mappings; it is not the complete controlling rulebook.

## Rule 87 — Independent GST operating controls (approved 2026-12-09)
MXP GST only: FINANCIAL_APPLY=NOT_APPLICABLE; GST_PROCESSING=ENABLED; REPORT_GENERATION=ENABLED; VERIFIED_LEARNING=ENABLED; FINANCIAL_DATABASE_ACCESS=NONE. Original invoice files are required for report execution, not unlocking. No payment settlement or financial database writes are authorized. All original SBI Reconciliation Engine controls remain unchanged. Production deployment remains blocked pending separate authorization; normal GST workbook generation is permitted.
