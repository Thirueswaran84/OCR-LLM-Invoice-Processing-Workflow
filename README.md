# OCR + LLM-Based Invoice Processing Workflow

A local-first invoice automation application: upload → preprocess → OCR → LLM extraction → validation → human review → mock finance submission → persistent history.

## Stack

- **Backend:** Python 3.12, FastAPI, SQLAlchemy, SQLite, Pydantic
- **OCR:** PyMuPDF, Tesseract OCR, OpenCV, Pillow
- **LLM:** Groq API (`openai/gpt-oss-20b`)
- **Frontend:** React, TypeScript, Vite, Tailwind CSS, React Router
- **Testing:** Pytest, HTTPX, frontend build/test scripts
- **Packaging:** Docker Compose

## Important Status

This project contains the current development implementation of the invoice-processing workflow.

- Groq is the configured LLM provider.
- PyMuPDF and Tesseract OCR are used for document text extraction.
- OpenCV and Pillow support image preprocessing.
- Real finance/ERP integration is intentionally mocked.

Environment-specific integrations should be verified by running the application and its tests. Do not consider deployment or real finance integration complete until their dedicated implementation and tests are finished.

## Prerequisites

- Python 3.12.10
- Node.js LTS (check `node --version` and `npm --version`)
- Git
- Tesseract OCR (already installed by the project owner)
- Groq API key
- Docker Desktop is optional until the Docker phase.

## Quick Start (Windows PowerShell)

Project directory:

`C:\TYN_Projects\OCR-LLM-Invoice-Processing-Workflow`

### 1. Backend Setup

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
Copy-Item .env.example .env
```

Configure your Groq API key in `backend/.env`, using the exact environment-variable name specified in `backend/.env.example`.

If Tesseract is not available on PATH, configure `TESSERACT_CMD` according to the project configuration.

Start the backend:

```powershell
uvicorn app.main:app --reload
```

Backend Swagger documentation:

http://127.0.0.1:8000/docs

### 2. Frontend Setup

Open a new terminal in VS Code:

```powershell
cd frontend
npm install
npm run dev
```

Open the application:

http://localhost:5173

## Groq LLM Configuration

The application uses **Groq** for LLM-based invoice data extraction.

- **Provider:** Groq
- **Model:** `openai/gpt-oss-20b`
- **Authentication:** Groq API key
- **Configuration:** `backend/.env`

Configure your Groq API key using the environment-variable name specified in `backend/.env.example`.

Keep your API credentials private.

**Never commit or upload your actual `.env` file or expose your API key.**

Model availability, rate limits, and API behavior depend on the Groq service and account configuration.

## OCR Behavior

The current OCR implementation uses:

- **PyMuPDF:** Processes PDF documents, renders PDF pages when required, and extracts text directly from text-based PDFs.
- **Tesseract OCR:** Recognizes text from scanned or image-based invoices.
- **OpenCV:** Supports image preprocessing.
- **Pillow:** Supports image handling and processing.

## Data and Privacy

- Uploaded invoice files and SQLite data remain local by default under `backend/data/`.
- Local databases and invoice uploads are excluded from GitHub through `.gitignore`.
- Python virtual environments, frontend dependencies, and generated build files are also excluded from GitHub.
- Invoice/OCR text required for LLM extraction is sent to Groq when the integration is enabled.
- Do not upload real confidential invoices to an external LLM without appropriate organizational approval.
- Use synthetic or redacted invoices during development and testing.
- Keep `backend/.env` private. Only the placeholder template `backend/.env.example` belongs in source control.

## API Overview

- `GET /api/health`
- `POST /api/invoices` — Multipart invoice upload and processing.
- `GET /api/invoices` — Retrieve invoice records.
- `GET /api/invoices/{invoice_id}` — Retrieve an individual invoice.
- `PATCH /api/invoices/{invoice_id}` — Edit extracted invoice fields.
- `POST /api/invoices/{invoice_id}/validate` — Validate invoice data.
- `POST /api/invoices/{invoice_id}/submit` — Execute the mock finance-submission workflow.
- `GET /api/analytics/summary` — Retrieve invoice analytics.

For the complete API specification, start the backend and visit:

http://127.0.0.1:8000/docs

## Initial Validation

### Backend Tests

```powershell
cd backend
pytest -q
```

### Frontend Production Build

```powershell
cd frontend
npm run build
```

Run the tests and production build in your environment after making changes.

## Planned Delivery Phases

See `docs/BUILD_AND_TEST_PHASES.md`.

Do not treat deployment or finance/ERP integration as complete until its dedicated implementation and tests pass.

## GitHub Repository

https://github.com/Thirueswaran84/OCR-LLM-Invoice-Processing-Workflow
