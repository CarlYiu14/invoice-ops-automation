import unittest

from src.data_contracts import validate_invoice_row


class DataContractTests(unittest.TestCase):
    def test_invalid_currency_is_rejected(self):
        row = {
            "invoice_id": "INV-X1",
            "vendor_id": "V-100",
            "po_number": "PO-100",
            "province": "ON",
            "subtotal": "100.00",
            "tax_amount": "13.00",
            "total_amount": "113.00",
            "currency": "EUR",
            "invoice_date": "2026-03-01",
        }
        valid, reason = validate_invoice_row(row, 2)
        self.assertFalse(valid)
        self.assertEqual(reason, "INVALID_CURRENCY")

    def test_total_mismatch_is_rejected(self):
        row = {
            "invoice_id": "INV-X2",
            "vendor_id": "V-100",
            "po_number": "PO-100",
            "province": "ON",
            "subtotal": "100.00",
            "tax_amount": "13.00",
            "total_amount": "999.00",
            "currency": "CAD",
            "invoice_date": "2026-03-01",
        }
        valid, reason = validate_invoice_row(row, 3)
        self.assertFalse(valid)
        self.assertEqual(reason, "TOTAL_MISMATCH")


if __name__ == "__main__":
    unittest.main()
