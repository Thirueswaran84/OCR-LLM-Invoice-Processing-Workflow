import re
from decimal import Decimal, InvalidOperation

def money(value):
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value)).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None

def validate_invoice(data: dict) -> list[dict]:
    issues = []
    for field in ("vendor_name", "invoice_number", "invoice_date", "total_amount"):
        if not data.get(field):
            issues.append({"field": field, "severity": "error", "message": f"{field.replace('_',' ').title()} is required."})
    gstin = data.get("gstin")
    if gstin and not re.fullmatch(r"[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]", str(gstin).upper()):
        issues.append({"field":"gstin","severity":"warning","message":"GSTIN format does not match the standard 15-character pattern."})
    subtotal = money(data.get("subtotal"))
    tax_values = [money(data.get(k)) for k in ("cgst","sgst","igst")]
    total_tax = money(data.get("total_tax"))
    total = money(data.get("total_amount"))
    if subtotal is not None and all(v is not None for v in tax_values) and total is not None:
        calculated_tax = sum(tax_values, Decimal("0.00"))
        if total_tax is not None and abs(calculated_tax-total_tax) > Decimal("0.02"):
            issues.append({"field":"total_tax","severity":"error","message":"Tax components do not match total tax."})
        if abs(subtotal+calculated_tax-total) > Decimal("0.02"):
            issues.append({"field":"total_amount","severity":"error","message":"Subtotal + tax components do not match invoice total."})
    return issues
