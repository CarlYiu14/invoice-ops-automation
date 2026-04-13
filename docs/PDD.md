# Process Definition Document

## Process Identifier
`InvoiceOpsValidation`

## Business Objective
Standardize invoice pre-posting validation by replacing manual checks with a rules-driven transaction pipeline and queue-based exception routing.

## Scope

### In Scope
- Structured ingestion of invoice transactions
- Master-data verification (vendor, PO)
- Rule execution for duplicate, amount, and tax controls
- Retry handling for transient system faults
- Exception queue payload generation
- Transaction log and KPI publication

### Out of Scope
- AP posting and payment release
- Vendor onboarding workflows
- Human approval UI

## Input Contracts
- `data/input/invoices.csv`
- `data/input/vendor_master.csv`
- `data/input/po_master.csv`
- `config/orchestrator_settings.json`
- `config/orchestrator.<env>.json` (environment profiles)

## Output Contracts
- `data/output/processed_invoices.csv`
- `data/output/exception_queue.json`
- `data/output/run_summary.json`
- `data/output/run_report.md`
- `data/output/logs/transaction_log.csv`
- `data/output/failure_screenshots/*`
- `data/output/automation.db`

## Process Flow
1. Load execution profile and retry policy.
2. Load reference masters and invoice transaction set.
3. Execute transaction loop with attempt lifecycle.
4. Validate rule chain for each transaction.
5. Persist success records and audit logs.
6. Route exceptions to queue with diagnostic metadata.
7. Publish run-level KPI and reporting artifacts.
8. Execute incident triage and replay workflows when exceptions require intervention.

## Control Rules
1. Required fields must be populated.
2. Vendor must exist in vendor master.
3. PO must exist in PO master.
4. Invoice ID must be unique within run scope.
5. Subtotal must be within PO tolerance threshold.
6. Tax amount must align with configured jurisdiction rate tolerance.

## Exception Model
- **BusinessException**: deterministic rule failures; non-retriable.
- **SystemException**: transient runtime failures; retriable by policy.
- **Retry Exhaustion**: escalated as `MAX_RETRY_EXCEEDED`.

Reference: `docs/ERROR_CATALOG.md` and `docs/EXCEPTION_MATRIX.md`.
