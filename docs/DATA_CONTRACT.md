# Data Contract Specification

## Input Dataset
`data/input/invoices.csv`

## Required Columns
- `invoice_id`
- `vendor_id`
- `po_number`
- `province`
- `subtotal`
- `tax_amount`
- `total_amount`
- `currency`
- `invoice_date`

## Validation Rules
1. All required fields must be present and non-empty.
2. `province` must be one of `ON`, `BC`, `AB`, `QC`.
3. `currency` must be one of `CAD`, `USD`.
4. Numeric fields (`subtotal`, `tax_amount`, `total_amount`) must be valid decimal values.
5. Numeric fields must be non-negative.
6. `subtotal + tax_amount` must match `total_amount` within tolerance (`0.05`).
7. `invoice_date` format must be `YYYY-MM-DD`.

## Reject Handling
- Invalid rows are excluded from transaction processing.
- Reject records are written to `data/output/input_rejects.csv`.
- Reject KPIs are published in run summary and run report.

## Ownership
- Source system owner is responsible for correcting rejected rows.
- Corrected records can be replayed through the standard queue replay workflow.
