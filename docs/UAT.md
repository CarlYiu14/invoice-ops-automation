# User Acceptance Test Specification

## Objective
Validate functional correctness, retry behavior, and reporting completeness for invoice transaction processing.

## Test Coverage

| ID | Category | Scenario | Expected Outcome |
|---|---|---|---|
| UAT-01 | Functional | Valid transaction | Persisted as success in DB and CSV |
| UAT-02 | Functional | Tax mismatch | Routed to queue with `TAX_MISMATCH` |
| UAT-03 | Functional | Unknown vendor | Routed to queue with `UNKNOWN_VENDOR` |
| UAT-04 | Functional | Unknown PO | Routed to queue with `UNKNOWN_PO` |
| UAT-05 | Functional | Duplicate invoice ID | Routed to queue with `DUPLICATE_INVOICE` |
| UAT-06 | Resilience | Transient system timeout | Retry executed per policy; success or escalation logged |
| UAT-07 | Observability | Exception attempt | Failure artifact and transaction log entry created |
| UAT-08 | Reporting | End-of-run publication | KPI summary and breakdown generated |

## Acceptance Criteria
- All input transactions receive terminal status (success or queued exception).
- Retry execution aligns with configured `max_retries`.
- Every attempt is traceable through `transaction_log.csv`.
- Exception queue payload is complete and machine-readable.
- Run summary totals reconcile with input count and transaction log volume.

## Evidence Artifacts
- `data/output/logs/transaction_log.csv`
- `data/output/exception_queue.json`
- `data/output/run_summary.json`
- `data/output/run_report.md`
