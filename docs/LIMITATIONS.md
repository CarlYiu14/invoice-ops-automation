# Current Limitations

## Technical Constraints
- Queue persistence is file-based JSON, not a distributed message queue.
- SQLite is used as a lightweight local ledger and is not tuned for concurrent multi-robot writes.
- Failure screenshot artifacts are simulated text captures, not browser-native screenshots.

## Operational Constraints
- Replay operates on current local artifacts and assumes consistent local file state.
- Cleanup automation is designed for controlled local execution and does not include remote archival.
- Incident playbook relies on CLI subprocess orchestration and is not currently scheduler-integrated.

## Scope Boundaries
- No direct integration with external ERP, orchestrator APIs, or ticketing systems.
- No multi-tenant security isolation or role-based access controls in code.
- No infrastructure deployment templates are included in this repository.

## Planned Direction
- Add optional broker-backed queue adapter.
- Add external system adapters with secure credential loading.
- Add archival backend support for long-term retention workflows.
