from app.services.validation import validate_invoice, money
from decimal import Decimal

def test_money_decimal_precision():
    assert money("12.345") == Decimal("12.34")

def test_required_fields_are_reported():
    issues = validate_invoice({})
    assert {x["field"] for x in issues} >= {"vendor_name","invoice_number","invoice_date","total_amount"}

def test_valid_gst_format_not_flagged():
    issues = validate_invoice({"vendor_name":"A","invoice_number":"1","invoice_date":"2026-01-01",
      "total_amount":"118","gstin":"27AAPFU0939F1ZV"})
    assert not any(x["field"]=="gstin" for x in issues)
