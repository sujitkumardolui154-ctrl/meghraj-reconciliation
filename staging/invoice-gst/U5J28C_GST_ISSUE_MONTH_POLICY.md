# U5J.28C — GST report uses invoice issue month (2026-11-29)

**Owner correction:** In the approved **16-column GST Report**, both **Month**
and **FY** must be derived from `Invoice Date`. The report's monthly filter
must select finalized, noncancelled invoices issued within that calendar month.
Do **not** select by services period or service-month key.

Example: invoice dated **12 October 2026**, for **September 2026** services:
include it in **October 2026** GST report and show Month = **October 2026**.
For services in **March 2026** invoiced **1 April 2026**, GST FY =
**2026-2027**, irrespective of the saved service FY.

## QA-only changes

- `dashboard_source/index.html`: GST reporting label and explanation now
  explicitly say **Invoice issue month (Invoice Date)**. Approved navigation
  remains Invoice & Credit Note separate; GST Report stays in Reports.
- `dashboard_source/invoice_gst_ui.js`: validation/help text corrected.
- `dashboard_source/invoice_gst_feature.py`: SQL bounded by issue-date month;
  previous cross-month-service GST rejection removed because service-period
  allocation is not part of invoice-date reporting. Repeated invoices are
  excluded if cancelled. Access, row caps, finalization locks remain.
- `dashboard_source/invoice_gst_core.py`: GST Month and FY calculated from
  invoice date for each row; source `service_month`, `service_month_key`
  and source FY remain stored unchanged for invoice detail/service workflows.
  Exact 16 column names/order remain unchanged.
- `tests/test_sbi_gst_issue_month_policy.py`: source-only regression checks
  for October/September example, April FY boundary, multi-month service,
  cancellations SQL check, unchanged header, locked drafts and UI label.

## Deployment boundaries

This is **GitHub QA-source correction only**, not applied to AWS. Current
AWS private UI image and backend flags are unchanged. No invoice is issued,
no database migration or write is performed, no reconciliation or financial
apply is enabled. Integration and owner acceptance remain pending.
