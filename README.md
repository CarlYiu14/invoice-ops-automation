# Invoice Operations Automation

A production-style RPA simulation focused on invoice validation, exception handling, and operations governance.

This repository demonstrates a complete automation lifecycle: transaction processing, retry policy, exception routing, replay workflows, incident handling, data contract enforcement, and operational reporting.

## Capabilities

- Environment-specific execution profiles (`dev` / `uat` / `prod`)
- Deterministic business-rule evaluation for each transaction
- Queue retry policy for system exceptions
- Transaction log persistence for audit and RCA
- Simulated failure screenshot artifacts for support workflows
- Structured KPI output in machine-readable and analyst-friendly formats
- SLA breach detection and breach-count KPI
- Daily batch summary accumulation
- Queue replay utility for post-correction reprocessing
- Input data contract enforcement with reject routing
- CI pipeline for repeatable quality gates
- Run-level and transaction-level traceability (`run_id`, `correlation_id`)
- Replay dry-run mode for controlled change validation
- Built-in performance benchmark runner
- Run-level artifact lookup utility (`run_id` backtrace)
- Artifact cleanup utility for retention enforcement
- Security and retention policy documentation
- Incident CLI playbook for triage-to-action workflow
- Lightweight config schema validation utility
- Structured error catalog for triage consistency

## Quick Start

```bash
python -m scripts.validate_config
python -m src.main --env dev
python -m scripts.incident_playbook --incident-type timeout-incident
```

## Repository Layout

```text
invoice-ops-automation/
├─ config/
│  ├─ orchestrator.dev.json
│  ├─ orchestrator.uat.json
│  ├─ orchestrator.prod.json
│  └─ orchestrator_settings.json
├─ data/
│  ├─ input/
│  └─ output/
├─ docs/
│  ├─ ADR.md
│  ├─ DATA_CONTRACT.md
│  ├─ PERFORMANCE.md
│  ├─ BUSINESS_IMPACT.md
│  ├─ ERROR_CATALOG.md
│  ├─ LIMITATIONS.md
│  ├─ ENGINEERING_NOTES.md
│  ├─ PDD.md
│  ├─ SDD.md
│  ├─ UAT.md
│  ├─ INCIDENT_POSTMORTEM.md
│  ├─ EXCEPTION_MATRIX.md
│  ├─ RETENTION_POLICY.md
│  └─ RUNBOOK.md
├─ .github/workflows/
│  └─ ci.yml
├─ SECURITY.md
├─ CHANGELOG.md
├─ src/
│  ├─ config.py
│  ├─ models.py
│  ├─ rules.py
│  ├─ reporter.py
│  ├─ pipeline.py
│  └─ main.py
├─ scripts/
│  ├─ benchmark.py
│  ├─ cleanup_artifacts.py
│  ├─ incident_playbook.py
│  ├─ queue_replay.py
│  ├─ run_lookup.py
│  └─ validate_config.py
└─ tests/
   ├─ test_rules.py
   ├─ test_data_contracts.py
   └─ test_end_to_end.py
```

## Execution

```bash
python -m src.main --env dev
python -m src.main --env uat
python -m src.main --env prod
```

If `--env` is omitted, default settings are loaded from `config/orchestrator_settings.json`.

## Config Validation

```bash
python -m scripts.validate_config
```

## Queue Replay

```bash
python -m scripts.queue_replay
python -m scripts.queue_replay --corrected-input "data/input/invoices_corrected.csv"
python -m scripts.queue_replay --error-code "UNKNOWN_VENDOR,TAX_MISMATCH"
python -m scripts.queue_replay --batch-date "2026-04-13"
python -m scripts.queue_replay --invoice-id "INV-003,INV-004"
python -m scripts.queue_replay --error-code "UNKNOWN_VENDOR" --dry-run
```

## Performance Benchmark

```bash
python -m scripts.benchmark
python -m scripts.benchmark --sizes "1000,3000,5000" --env uat
```

## Run Lookup

```bash
python -m scripts.run_lookup
python -m scripts.run_lookup --run-id "<run_id>"
python -m scripts.run_lookup --run-id "<run_id>" --output-file "data/output/run_lookup_custom.json"
```

## Incident Playbook

```bash
python -m scripts.incident_playbook --error-code "UNKNOWN_VENDOR"
python -m scripts.incident_playbook --run-id "<run_id>" --invoice-id "INV-003"
python -m scripts.incident_playbook --run-id "<run_id>" --apply-replay --skip-cleanup
python -m scripts.incident_playbook --incident-type timeout-incident
python -m scripts.incident_playbook --incident-type data-quality-incident
```

## Artifact Cleanup

```bash
python -m scripts.cleanup_artifacts --older-than-days 14 --dry-run
python -m scripts.cleanup_artifacts --older-than-days 14
python -m scripts.cleanup_artifacts --run-id "<run_id>" --dry-run
```

## Portfolio Submission

For portfolio submission, use the repository URL as the sample work link. The recommended reviewer path is:
1. `README.md` for system scope and execution commands
2. `docs/PDD.md` and `docs/SDD.md` for design intent
3. `docs/RUNBOOK.md` and `docs/ERROR_CATALOG.md` for operational maturity
4. `scripts/incident_playbook.py` for end-to-end incident workflow

## Output Artifacts

- `data/output/processed_invoices.csv`
- `data/output/input_rejects.csv`
- `data/output/exception_queue.json`
- `data/output/run_summary.json`
- `data/output/run_report.md`
- `data/output/daily_batch_summary.csv`
- `data/output/logs/transaction_log.csv`
- `data/output/failure_screenshots/*`
- `data/output/queue_replay_report.json`
- `data/output/performance_benchmark.json`
- `data/output/performance_benchmark.md`
- `data/output/run_lookup_report.json`
- `data/output/cleanup_report.json`
- `data/output/incident_playbook_report.json`
- `data/output/automation.db`

## Controls and Governance

- Business exceptions are non-retriable and routed directly to queue
- System exceptions follow configured retry policy
- Retry exhaustion is promoted as `MAX_RETRY_EXCEEDED`
- Every attempt is timestamped and persisted with status and diagnostics

## KPI Coverage

- Success rate / exception rate
- Business vs system exception volume
- Retry utilization and retry exhaustion count
- Average attempts per transaction
- Average processing time per attempt
- SLA breach count and breach flag
- Input reject count and reject rate
