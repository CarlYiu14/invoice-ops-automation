# Changelog

## v2.8
- Added `docs/ERROR_CATALOG.md` to standardize exception triage and response actions.
- Added `scripts.validate_config` for lightweight orchestrator config schema validation.
- Added config validation usage to README and operations runbook.
- Added `docs/LIMITATIONS.md` and `docs/ENGINEERING_NOTES.md` to document scope boundaries and implementation trade-offs.

## v2.7
- Added incident template modes to `scripts.incident_playbook`:
  - `timeout-incident` (system timeout and retry-exhaustion triage path)
  - `data-quality-incident` (data validation/business exception triage path)
- Added resolved-parameter reporting (`incident_type`, effective filters, execution modes) in `incident_playbook_report.json`.
- Added template-based incident playbook examples to README and operations runbook.

## v2.6
- Added `scripts.incident_playbook` to orchestrate run lookup, filtered replay, and cleanup in a single CLI workflow.
- Added incident playbook usage examples to README and operations runbook.
- Added standardized incident playbook output artifact for triage/audit (`incident_playbook_report.json`).

## v2.5
- Added `SECURITY.md` and `docs/RETENTION_POLICY.md` for security posture and artifact lifecycle governance.
- Added `docs/BUSINESS_IMPACT.md` with operational value modeling.
- Added `scripts.cleanup_artifacts` for run-based and age-based artifact cleanup with dry-run support.
- Added integration test `tests/test_end_to_end.py` covering mixed valid/exception/reject flow.

## v2.4
- Added `scripts.run_lookup` for run-level artifact correlation across summary, queue, transaction log, processed records, and replay report.
- Added run lookup command examples to README and operations runbook.
- Added standard `run_lookup_report.json` output for incident triage workflows.

## v2.3
- Added full traceability identifiers (`run_id`, `correlation_id`) across run summary, queue items, and transaction logs.
- Added queue replay `--dry-run` mode for non-destructive replay validation.
- Added benchmark runner script with multi-volume performance output artifacts.
- Added performance testing guide documentation.

## v2.2
- Added data contract validation for input rows with reject routing to `input_rejects.csv`.
- Added KPI coverage for input reject count and reject rate.
- Added architecture decisions and incident postmortem documentation.
- Added GitHub Actions CI pipeline with tests and smoke execution checks.

## v2.1
- Added filtered queue replay modes by error code, batch date, and invoice ID.
- Enhanced replay report with applied filter metadata and selected item counts.

## v2.0
- Added environment-specific orchestrator configuration (`dev`, `uat`, `prod`).
- Added SLA breach KPIs and daily batch summary output.
- Added queue replay script for exception reprocessing.

## v1.0
- Delivered baseline invoice validation workflow with rule engine, exception queue, and run reporting.
