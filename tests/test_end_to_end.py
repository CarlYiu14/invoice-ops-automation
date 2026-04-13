import csv
import tempfile
import unittest
from pathlib import Path

from src.pipeline import run_pipeline


class EndToEndPipelineTests(unittest.TestCase):
    def test_pipeline_with_mixed_source_records(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            invoice_file = Path(tmpdir) / "invoices_e2e.csv"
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
            rows = [
                {
                    "invoice_id": "INV-E2E-001",
                    "vendor_id": "V-100",
                    "po_number": "PO-100",
                    "province": "ON",
                    "subtotal": "100.00",
                    "tax_amount": "13.00",
                    "total_amount": "113.00",
                    "currency": "CAD",
                    "invoice_date": "2026-03-01",
                },
                {
                    "invoice_id": "INV-E2E-002",
                    "vendor_id": "V-999",
                    "po_number": "PO-300",
                    "province": "AB",
                    "subtotal": "499.99",
                    "tax_amount": "25.00",
                    "total_amount": "524.99",
                    "currency": "CAD",
                    "invoice_date": "2026-03-01",
                },
                {
                    "invoice_id": "INV-E2E-003",
                    "vendor_id": "V-100",
                    "po_number": "PO-100",
                    "province": "ON",
                    "subtotal": "100.00",
                    "tax_amount": "13.00",
                    "total_amount": "113.00",
                    "currency": "EUR",
                    "invoice_date": "2026-03-01",
                },
            ]
            with invoice_file.open("w", newline="", encoding="utf-8") as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerows(rows)

            summary = run_pipeline(environment="dev", invoice_file=invoice_file)

            self.assertEqual(summary["source_records"], 3)
            self.assertEqual(summary["total_records"], 2)
            self.assertEqual(summary["input_rejects"], 1)
            self.assertEqual(summary["successful"], 1)
            self.assertEqual(summary["exceptions"], 1)


if __name__ == "__main__":
    unittest.main()
