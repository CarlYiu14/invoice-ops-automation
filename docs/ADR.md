# Architecture Decision Record

## ADR-001: Queue persistence format
- **Decision**: Use JSON file payload for exception queue persistence.
- **Rationale**: Keeps replay workflow transparent and auditable without external infrastructure requirements.
- **Trade-off**: Lower concurrency and reliability guarantees than a message broker.

## ADR-002: Exception taxonomy and retry policy
- **Decision**: Split exceptions into `BusinessException` and `SystemException`.
- **Rationale**: Business failures are deterministic and should be routed for correction; system failures are retriable.
- **Trade-off**: Classification requires disciplined error-code governance.

## ADR-003: Input data contract enforcement
- **Decision**: Validate source rows before transaction processing and route violations to `input_rejects.csv`.
- **Rationale**: Prevents malformed data from contaminating transaction KPIs and downstream queue analysis.
- **Trade-off**: Requires maintaining schema rules as source contracts evolve.

## ADR-004: Environment profile strategy
- **Decision**: Maintain dedicated orchestrator profiles for `dev`, `uat`, and `prod`.
- **Rationale**: Enables independent control of retry policy, SLA thresholds, and robot identity.
- **Trade-off**: Requires profile synchronization during version upgrades.
