# Error Catalog

## Business Exceptions

| Code | Trigger Condition | Retry | Recommended Action |
|---|---|---|---|
| `MISSING_FIELD` | Required transaction attribute is empty | No | Correct source record and replay |
| `UNKNOWN_VENDOR` | `vendor_id` not found in vendor master | No | Update vendor mapping or source key |
| `UNKNOWN_PO` | `po_number` not found in PO master | No | Validate procurement reference and replay |
| `DUPLICATE_INVOICE` | Duplicate invoice identifier in same run scope | No | Investigate duplicate source generation |
| `AMOUNT_MISMATCH` | Subtotal outside PO tolerance | No | Validate pricing and approval trail |
| `TAX_MISMATCH` | Tax amount inconsistent with expected jurisdiction tax | No | Correct tax calculation input |
| `UNSUPPORTED_REGION` | Province not configured in tax map | No | Extend tax rules or route for manual handling |

## System Exceptions

| Code | Trigger Condition | Retry | Recommended Action |
|---|---|---|---|
| `SYSTEM_TIMEOUT` | Runtime timeout while processing transaction | Yes | Execute replay after platform stabilization |
| `SYSTEM_FAILURE` | Unhandled runtime failure | Yes | Review logs and retry |
| `MAX_RETRY_EXCEEDED` | Retry ceiling reached without success | Escalate | Open incident and prioritize support triage |

## Data Contract Reject Codes

| Code | Trigger Condition | Retry | Recommended Action |
|---|---|---|---|
| `INVALID_CURRENCY` | Currency outside allowed values | No | Correct source file and rerun |
| `INVALID_PROVINCE` | Province outside configured jurisdictions | No | Correct source file and rerun |
| `INVALID_NUMERIC` | Numeric parsing failed | No | Correct formatting and rerun |
| `NEGATIVE_AMOUNT` | Amount field below zero | No | Validate business source and rerun |
| `TOTAL_MISMATCH` | `subtotal + tax` does not equal `total` within tolerance | No | Correct source values and rerun |
| `INVALID_DATE_FORMAT` | Date not in `YYYY-MM-DD` format | No | Correct date formatting and rerun |
