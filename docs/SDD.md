# Solution Design Document

## Architecture Summary

The solution follows a transaction-processor pattern comparable to queue-centric RPA implementations.

- `src/config.py`  
  Runtime constants, path contracts, and orchestrator profile loading.

- `src/pipeline.py`  
  Main control loop, retry policy enforcement, exception classification, persistence orchestration.

- `src/rules.py`  
  Deterministic validation engine returning structured result codes.

- `src/reporter.py`  
  Standardized output writers for operational logs, queue payload, and KPI reporting.

- `data/output/automation.db`  
  Persistent success ledger for reconciliation and audit.

## Transaction Lifecycle
1. Transaction is dequeued from source dataset.
2. Attempt starts with timestamp and stopwatch.
3. System stability probe executes (simulates transient runtime fault surface).
4. Business validation chain executes.
5. On success: write DB + success output + transaction log.
6. On business failure: create exception item + failure artifact + log.
7. On system failure: apply retry policy until completion or exhaustion.

## Retry Policy
- Configured in `config/orchestrator_settings.json`.
- `max_retries` controls additional attempts after first failure.
- `retry_delay_ms` controls backoff interval between attempts.
- Exhausted transactions are escalated with `MAX_RETRY_EXCEEDED`.

## Logging and Observability
- Attempt-level telemetry persisted to `transaction_log.csv`.
- Failure artifacts generated per failed attempt for incident triage.
- Run-level summary includes throughput and quality KPIs.
- Run-level and transaction-level traceability is enforced through `run_id` and `correlation_id`.

## Data Contracts
- Input schema is strict and required for deterministic execution.
- Output schema is stable for downstream integration.
- Exception payload includes `exception_type`, `error_code`, and attempt metadata.

## Extensibility Notes
- Rule engine is additive; new validations can be introduced without pipeline rewrite.
- Queue adapter and notification adapter can be integrated through reporter layer.
- Incident playbook templates can be extended with additional incident types without changing core pipeline logic.
