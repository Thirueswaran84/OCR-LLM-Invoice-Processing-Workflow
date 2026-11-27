from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"

def test_list_invoices():
    response = client.get("/api/invoices")
    assert response.status_code == 200
    assert "items" in response.json()

def test_upload_png_runs_local_ocr_pipeline():
    from io import BytesIO
    from PIL import Image, ImageDraw
    image = Image.new('RGB', (1200, 700), 'white')
    draw = ImageDraw.Draw(image)
    draw.text((60, 60), 'TAX INVOICE', fill='black')
    draw.text((60, 130), 'Vendor: Example Supplies Pvt Ltd', fill='black')
    draw.text((60, 190), 'Invoice Number: INV-2026-001', fill='black')
    draw.text((60, 250), 'Invoice Date: 2026-11-26', fill='black')
    draw.text((60, 310), 'Total Amount: INR 1180.00', fill='black')
    stream = BytesIO()
    image.save(stream, format='PNG')
    response = client.post('/api/invoices', files={'file': ('sample-invoice.png', stream.getvalue(), 'image/png')})
    assert response.status_code == 200
    body = response.json()
    assert body['id']
    assert body['raw_ocr_text']
    assert body['ocr_engine'] in ('tesseract', 'pymupdf_text', 'tesseract+pymupdf_text')
