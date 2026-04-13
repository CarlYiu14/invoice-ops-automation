# Operations Runbook

## Prerequisites
- Python 3.x runtime available
- Input datasets present in `data/input`
- Execution profile present in `config/orchestrator_settings.json`

## Start Procedure
```bash
python -m scripts.validate_config
python -m src.main --env dev
python -m src.main --env uat
python -m src.main --env prod
```

## Standard Post-Run Validation
1. Verify `data/output/run_summary.json` was generated.
2. Verify `data/output/logs/transaction_log.csv` contains attempt-level entries.
3. Verify success set in `data/output/processed_invoices.csv`.
4. Verify queue set in `data/output/exception_queue.json`.
5. Verify failure artifacts in `data/output/failure_screenshots`.
6. Verify DB write in `data/output/automation.db`.
7. Verify daily summary append in `data/output/daily_batch_summary.csv`.
8. Verify input contract rejects in `data/output/input_rejects.csv`.
9. Verify run traceability fields (`run_id`, `correlation_id`) in logs and queue payload.

## Incident Handling

### System Exceptions
- Confirm retry behavior in transaction logs.
- If exhausted, inspect `MAX_RETRY_EXCEEDED` queue items first.
- Review failure artifact payload for timestamp and diagnostic message.

### Business Exceptions
- Group by `error_code` using queue payload.
- Route records to data owners based on exception matrix.
- Replay corrected records by updating source input and rerunning pipeline.

### Queue Replay Procedure
```bash
python -m scripts.queue_replay
python -m scripts.queue_replay --corrected-input "data/input/invoices_corrected.csv"
python -m scripts.queue_replay --error-code "UNKNOWN_VENDOR,TAX_MISMATCH"
python -m scripts.queue_replay --batch-date "2026-04-13"
python -m scripts.queue_replay --invoice-id "INV-003,INV-004"
python -m scripts.queue_replay --error-code "UNKNOWN_VENDOR" --dry-run
```
Replay output is generated in `data/output/queue_replay_report.json`.

### Run Trace Lookup
```bash
python -m scripts.run_lookup
python -m scripts.run_lookup --run-id "<run_id>"
```
Lookup output is generated in `data/output/run_lookup_report.json`.

### Artifact Cleanup
```bash
python -m scripts.cleanup_artifacts --older-than-days 14 --dry-run
python -m scripts.cleanup_artifacts --older-than-days 14
python -m scripts.cleanup_artifacts --run-id "<run_id>" --dry-run
```
Cleanup output is generated in `data/output/cleanup_report.json`.

### Incident Playbook
```bash
python -m scripts.incident_playbook --error-code "UNKNOWN_VENDOR"
python -m scripts.incident_playbook --run-id "<run_id>" --invoice-id "INV-003"
python -m scripts.incident_playbook --run-id "<run_id>" --apply-replay --skip-cleanup
python -m scripts.incident_playbook --incident-type timeout-incident
python -m scripts.incident_playbook --incident-type data-quality-incident
```
Playbook output is generated in `data/output/incident_playbook_report.json`.

## Change Management
- Rule changes: update `src/rules.py`, execute unit tests, rerun UAT subset.
- Retry and SLA changes: update `config/orchestrator.<env>.json`.
- Schema changes: update ingestion mapping in `src/pipeline.py`.
- Data contract changes: update `src/data_contracts.py` and `docs/DATA_CONTRACT.md`.
- Config schema changes: update `scripts/validate_config.py` and revalidate all config files.
- Triage logic changes: update `docs/ERROR_CATALOG.md` and `docs/EXCEPTION_MATRIX.md` together.
