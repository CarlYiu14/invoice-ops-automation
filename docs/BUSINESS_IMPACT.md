# Business Impact Assessment

## Purpose
Provide a practical value model for invoice automation deployment outcomes.

## Baseline Assumptions
- Average manual handling time per invoice: 4.5 minutes
- Daily invoice volume: 600
- Working days per month: 22
- Manual exception triage rate: 100% of records

## Automation Scenario
- Straight-through processing rate: 55%
- Exception routing rate: 45%
- Average automated handling time per invoice: 0.4 minutes equivalent operator oversight

## Estimated Operational Impact
- Manual effort before automation: `600 * 4.5 = 2700 minutes/day`
- Effort after automation: `(600 * 0.4) + exception triage overhead`
- Estimated effort reduction: 55-65% depending on exception quality
- Faster month-end close due to deterministic queue prioritization

## Quality and Risk Impact
- Standardized exception codes reduce triage ambiguity.
- `run_id` traceability shortens incident RCA timelines.
- SLA-based KPI alerts expose degradation early.

## Scale Considerations
- Throughput benchmark can validate growth readiness.
- Replay and cleanup scripts reduce support operational overhead.
