# Invoice Field Mapping

| Business field | JSON key | Validation / notes |
|---|---|---|
| Supplier / vendor | `vendor_name` | Required for finance submission |
| Invoice number | `invoice_number` | Required; used in duplicate detection enhancement |
| Invoice date | `invoice_date` | Prefer ISO `YYYY-MM-DD` |
| Due date | `due_date` | Optional; ISO date |
| GSTIN | `gstin` | Optional format check (15-character pattern) |
| Currency | `currency` | Defaults to INR in this India-oriented demo |
| Taxable subtotal | `subtotal` | Decimal amount |
| CGST | `cgst` | Decimal amount |
| SGST | `sgst` | Decimal amount |
| IGST | `igst` | Decimal amount |
| Total tax | `total_tax` | Decimal amount; compare with components when present |
| Invoice total | `total_amount` | Required for finance submission |
| Line items | `line_items[]` | Description, quantity, unit price, tax rate, amount; LLM output is retained in extracted JSON |

The application treats OCR and LLM output as untrusted. Missing or uncertain values must remain null and be corrected by a human reviewer. Never use an LLM to perform authoritative arithmetic; calculate and compare monetary values using Python `Decimal` in the validation layer.
