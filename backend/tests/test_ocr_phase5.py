import io
import re

import pymupdf
from PIL import Image, ImageDraw, ImageFont

from app.services.ocr import extract_text


def normalize_text(text: str) -> str:
    """Normalize OCR text for reliable assertions."""
    return re.sub(r"[^A-Z0-9]", "", text.upper())


def create_invoice_image(invoice_number: str, total: str) -> bytes:
    """Generate a synthetic invoice image in memory."""
    image = Image.new("RGB", (1600, 1000), "white")
    draw = ImageDraw.Draw(image)
    font = ImageFont.load_default(size=42)

    lines = [
        "TAX INVOICE",
        "Vendor: Phase Five Test Supplies",
        f"Invoice Number: {invoice_number}",
        "Invoice Date: 2026-11-27",
        f"Total Amount: INR {total}",
    ]

    y = 100

    for line in lines:
        draw.text((100, y), line, fill="black", font=font)
        y += 110

    stream = io.BytesIO()
    image.save(stream, format="PNG")
    image.close()

    return stream.getvalue()


def create_scanned_pdf(path, invoice_pages):
    """Generate a scanned PDF containing synthetic invoice images."""
    document = pymupdf.open()

    try:
        for invoice_number, total in invoice_pages:
            image_bytes = create_invoice_image(
                invoice_number,
                total,
            )

            page = document.new_page(
                width=600,
                height=375,
            )

            page.insert_image(
                page.rect,
                stream=image_bytes,
            )

        document.save(path)
    finally:
        document.close()


def test_native_pdf_extracts_text(tmp_path):
    pdf_path = tmp_path / "native_invoice.pdf"
    document = pymupdf.open()

    try:
        page = document.new_page()

        page.insert_text(
            (50, 100),
            "TAX INVOICE",
            fontsize=20,
        )
        page.insert_text(
            (50, 150),
            "Invoice Number: NATIVE2026001",
            fontsize=16,
        )
        page.insert_text(
            (50, 200),
            "Total Amount: 18500.00",
            fontsize=16,
        )

        document.save(pdf_path)
    finally:
        document.close()

    text, engine = extract_text(pdf_path)
    normalized = normalize_text(text)

    assert engine == "pymupdf_text"
    assert "TAXINVOICE" in normalized
    assert "NATIVE2026001" in normalized
    assert "1850000" in normalized


def test_scanned_pdf_uses_tesseract(tmp_path):
    pdf_path = tmp_path / "scanned_invoice.pdf"

    create_scanned_pdf(
        pdf_path,
        [
            ("SCAN2026001", "24500.00"),
        ],
    )

    text, engine = extract_text(pdf_path)
    normalized = normalize_text(text)

    assert engine == "tesseract"
    assert text.strip()
    assert "TAXINVOICE" in normalized
    assert "SCAN2026001" in normalized
    assert "2450000" in normalized


def test_multipage_scanned_pdf_extracts_all_pages(tmp_path):
    pdf_path = tmp_path / "multipage_invoice.pdf"

    create_scanned_pdf(
        pdf_path,
        [
            ("MULTIPAGE2026001", "36500.00"),
            ("MULTIPAGE2026002", "47500.00"),
        ],
    )

    text, engine = extract_text(pdf_path)
    normalized = normalize_text(text)

    assert engine == "tesseract"
    assert "MULTIPAGE2026001" in normalized
    assert "MULTIPAGE2026002" in normalized
    assert "3650000" in normalized
    assert "4750000" in normalized


def test_png_invoice_uses_tesseract(tmp_path):
    image_path = tmp_path / "invoice.png"

    image_bytes = create_invoice_image(
        "IMAGE2026001",
        "12500.00",
    )

    image_path.write_bytes(image_bytes)

    text, engine = extract_text(image_path)
    normalized = normalize_text(text)

    assert engine == "tesseract"
    assert text.strip()
    assert "TAXINVOICE" in normalized
    assert "IMAGE2026001" in normalized
    assert "1250000" in normalized
