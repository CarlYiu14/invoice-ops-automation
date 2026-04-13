# Performance Test Guide

## Objective
Measure pipeline throughput and stability under increasing batch volumes.

## Execution
```bash
python -m scripts.benchmark
python -m scripts.benchmark --sizes "1000,3000,5000" --env uat
```

## Output Artifacts
- `data/output/performance_benchmark.json`
- `data/output/performance_benchmark.md`
- `data/output/benchmark/invoices_benchmark_<size>.csv`

## Interpretation
- Use throughput trend to evaluate scaling behavior.
- Monitor exception rate drift at higher volumes.
- Compare results across environment profiles for retry-policy impact.
