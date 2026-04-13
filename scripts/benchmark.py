import argparse
import csv
import json
import time
from pathlib import Path
from uuid import uuid4

from src.config import INVOICE_FILE, OUTPUT_DIR
from src.pipeline import run_pipeline
from src.reporter import utc_now


def _parse_sizes(raw: str) -> list[int]:
    return [int(item.strip()) for item in raw.split(",") if item.strip()]


def _load_seed_rows(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig") as file:
        return list(csv.DictReader(file))


def _build_dataset(seed_rows: list[dict[str, str]], size: int) -> list[dict[str, str]]:
    generated: list[dict[str, str]] = []
    for idx in range(size):
        base = seed_rows[idx % len(seed_rows)].copy()
        base["invoice_id"] = f"B-{idx + 1:06d}"
        if idx % 20 == 0:
            base["vendor_id"] = "V-999"  # Intentional business exception sample.
        if idx % 35 == 0:
            base["po_number"] = "PO-404"  # Intentional business exception sample.
        generated.append(base)
    return generated


def _write_dataset(path: Path, rows: list[dict[str, str]]) -> None:
    fieldnames = [
        "invoice_id",
        "vendor_id",
        "po_number",
        "province",
        "subtotal",
        "tax_amount",
        "total_amount",
        "currency",
        "invoice_date",
    ]
    with path.open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run pipeline performance benchmark.")
    parser.add_argument(
        "--sizes",
        default="1000,5000,10000",
        help="Comma-separated dataset sizes for benchmark runs.",
    )
    parser.add_argument(
        "--env",
        choices=["dev", "uat", "prod"],
        default="dev",
        help="Execution profile used for benchmark.",
    )
    args = parser.parse_args()

    sizes = _parse_sizes(args.sizes)
    benchmark_dir = OUTPUT_DIR / "benchmark"
    benchmark_dir.mkdir(parents=True, exist_ok=True)
    seed_rows = _load_seed_rows(INVOICE_FILE)

    results = []
    for size in sizes:
        dataset_rows = _build_dataset(seed_rows, size)
        dataset_file = benchmark_dir / f"invoices_benchmark_{size}.csv"
        _write_dataset(dataset_file, dataset_rows)

        start = time.perf_counter()
        summary = run_pipeline(environment=args.env, invoice_file=dataset_file)
        elapsed_s = round(time.perf_counter() - start, 3)
        throughput = round(size / elapsed_s, 2) if elapsed_s else 0.0
        results.append(
            {
                "size": size,
                "elapsed_seconds": elapsed_s,
                "throughput_records_per_sec": throughput,
                "success_rate_pct": summary["kpis"]["success_rate_pct"],
                "exception_rate_pct": summary["kpis"]["exception_rate_pct"],
            }
        )

    payload = {
        "benchmark_run_id": f"bench-{uuid4().hex[:12]}",
        "executed_at": utc_now(),
        "environment": args.env,
        "results": results,
    }
    output_json = OUTPUT_DIR / "performance_benchmark.json"
    output_md = OUTPUT_DIR / "performance_benchmark.md"
    with output_json.open("w", encoding="utf-8") as file:
        json.dump(payload, file, indent=2)

    lines = [
        "# Performance Benchmark",
        "",
        f"- Benchmark run id: `{payload['benchmark_run_id']}`",
        f"- Executed at: `{payload['executed_at']}`",
        f"- Environment: `{payload['environment']}`",
        "",
        "| Size | Elapsed (s) | Throughput (records/s) | Success Rate | Exception Rate |",
        "|---:|---:|---:|---:|---:|",
    ]
    for item in results:
        lines.append(
            f"| {item['size']} | {item['elapsed_seconds']} | {item['throughput_records_per_sec']} | "
            f"{item['success_rate_pct']}% | {item['exception_rate_pct']}% |"
        )
    output_md.write_text("\n".join(lines), encoding="utf-8")
    print(f"Benchmark complete. Results written to {output_json}")


if __name__ == "__main__":
    main()
