# U5J.28B — Isolated invoice_qa database preparation

This QA-only package is based on **five original unchanged migration blobs** from invoice code review commit `4b1710a76177f31e58f18469a35a065aa597643b` (001 invoice, 002 vendor-header, 003 verified SOL uniqueness, 004 cancellation audit, 005 credit note registry). The active private UI and Tailscale routes do not change.

Run `bash staging/invoice-gst/u5j28_initialize_invoice_qa.sh --check` (read-only; verifies migration fingerprints and existing PostgreSQL cluster). ONLY after reviewing output, the operator may run `--create`, which creates `invoice_qa` with ALLOW_CONNECTIONS initially false, revokes PUBLIC CONNECT/TEMPORARY, and applies all five migrations atomically in that new DB. It stops without modifications if `invoice_qa` exists. No private credentials, vendor logo, branch source rows, customer invoices or credit notes are added. No application role/URL is configured. PostgreSQL superusers retain cluster-level access; this is logical isolation within the same host, NOT independent host or proven tenant RLS.

**Deferred:** private SBI branch master, verified vendor and original logo, restricted runtime database role with reviewed access, backup/restore test, authenticated Firebase QA and legal GST multi-month policy. Keep `SBI_INVOICE_GST_ENABLED=0`, `SBI_CREDIT_NOTE_ENABLED=0`, finalization/cancellation flags 0, `FINANCIAL_APPLY=LOCKED` and `PRODUCTION_RELEASE=BLOCKED`.

If migration creation fails, the database may remain `invoice_qa` with PUBLIC already revoked or connections disabled; **do not automatically drop or recreate it**. Inspect and repair only in isolated QA following owner review.
