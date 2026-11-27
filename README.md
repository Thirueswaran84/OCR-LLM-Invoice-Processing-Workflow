# OCR + LLM-Based Invoice Processing Workflow

A local-first invoice automation application: upload → preprocess → OCR → LLM extraction → validation → human review → mock finance submission → persistent history.

## Stack
- Backend: Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic, PyMuPDF, OpenCV, Pillow, Tesseract, optional PaddleOCR, OpenRouter
- Frontend: React, TypeScript, Vite, Tailwind CSS, React Router
- Tests: Pytest, HTTPX; frontend build/test scripts
- Packaging: Docker Compose

## Important status
This ZIP is a runnable development baseline, not a claim that every environment-specific integration has already been verified on your laptop. OCR and LLM integrations are optional/configurable. First install dependencies and run the local/offline workflow, then we will test each integration in phases. Real finance/ERP integration is intentionally mocked.

## Prerequisites
- Python 3.12.10
- Node.js LTS (check `node --version` and `npm --version`)
- Git
- Tesseract OCR (already installed by project owner)
- Docker Desktop is optional until the Docker phase.
- OpenRouter API key is optional; only use model IDs ending in `:free`.

## Quick start (Windows PowerShell)
1. Extract this ZIP into `C:\TYN_Projects\OCR + LLM-Based-Invoice-Processing-Workflow`.
2. Open that folder in VS Code.
3. Backend:
   ```powershell
   cd backend
   py -3.12 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   Copy-Item .env.example .env
   # Set TESSERACT_CMD if tesseract is not on PATH.
   uvicorn app.main:app --reload
   ```
4. Frontend (new terminal):
   ```powershell
   cd frontend
   npm install
   npm run dev
   ```
5. Open http://localhost:5173. Swagger: http://127.0.0.1:8000/docs.

## OpenRouter (optional)
Set `OPENROUTER_API_KEY` in `backend/.env`. Default model IDs are free variants:
- `inclusionai/ling-3.2-flash:free`
- `google/gemma-4-26b-a4b-it:free`

The code only accepts `:free` model IDs in its configured fallback list. Free endpoints are rate-limited and may become unavailable. A key does not make every model permanently available.

## OCR behavior
- PDFs are rendered page-by-page using PyMuPDF; text-native PDFs are first read directly.
- Tesseract is primary.
- PaddleOCR is optional and can be enabled after installing PaddlePaddle + PaddleOCR. If unavailable, the application records the fallback limitation instead of crashing.
- This baseline stores raw OCR text and structured results for review.

## Data and privacy
Uploads and SQLite data remain local by default under `backend/data/`. Do not upload real confidential invoices to a hosted LLM without organizational approval. Only OCR text is sent to OpenRouter when configured. Use synthetic invoices during development.

## API overview
- `GET /api/health`
- `POST /api/invoices` (multipart upload; runs pipeline)
- `GET /api/invoices`
- `GET /api/invoices/{invoice_id}`
- `PATCH /api/invoices/{invoice_id}` (edit extracted fields)
- `POST /api/invoices/{invoice_id}/validate`
- `POST /api/invoices/{invoice_id}/submit`
- `GET /api/analytics/summary`

## Initial validation
Backend tests:
```powershell
cd backend
pytest -q
```
Frontend production build:
```powershell
cd frontend
npm run build
```

## Planned delivery phases
See `docs/BUILD_AND_TEST_PHASES.md`. Do not treat deployment or finance integration as complete until its dedicated tests pass.
