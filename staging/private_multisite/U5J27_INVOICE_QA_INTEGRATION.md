# U5J.27 — Private Invoice/Credit Note/GST staging composition

This is a **development/QA-only** integration branch based on private multisite candidate 65554cc5d8287a79e2e7f6b0c46f65bfa88c18c8. Invoice modules/UI are copied **unchanged** from invoice v2 source 4b1710a76177f31e58f18469a35a065aa597643b, preserving their own existing test history. Three new changes: private Flask blueprint registration behind `SBI_PRIVATE_INVOICE_UI_ENABLED=1`; copying dependencies into a new Docker image; exact :8443 origin validation mirroring the operator-tested private patch.

**NO live cutover by this commit.** Current Tailscale routing, Firebase credentials, central PostgreSQL and public Caddy unchanged.

Build a separate container on a new loopback port, preserving prior one. The UI sections appear in `index.html`, but active server reads/previews require explicit Firebase entitlements and an **isolated** `invoice_qa` PostgreSQL database with approved vendor/master data. Default `SBI_INVOICE_GST_ENABLED`, `SBI_CREDIT_NOTE_ENABLED`, `SBI_INVOICE_GST_FINALIZE_ENABLED`, `SBI_CREDIT_NOTE_FINALIZE_ENABLED` and `SBI_INVOICE_GST_CANCELLATION_ENABLED` must remain unset during UI-only acceptance. Do not connect `SBI_INVOICE_GST_DATABASE_URL` to `sbi_reconciliation_main`.

Run `python -m unittest discover -s tests -p test_private_invoice_module_integration.py -v` plus private multisite and impacted invoice/credit tests in **separate CI**. Reuse unchanged invoice blob QA receipts; new composition requires new focused acceptance. Real Firebase login & employee claims, unauthorized users, CSRF, PDF/logo correctness, isolated DB and historical lookup remain release gates. Finance Apply LOCKED / production BLOCKED.
