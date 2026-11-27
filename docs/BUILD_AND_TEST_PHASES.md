# Build and End-to-End Testing Phases

| Phase | Scope | Exit evidence |
|---|---|---|
| 0 | Laptop readiness: Python, Node/npm, Git, Tesseract, VS Code | Version checks and Tesseract CLI check |
| 1 | Project extraction, virtual environment, dependencies, environment file | Backend starts; frontend starts |
| 2 | Backend foundation, configuration, SQLite, SQLAlchemy, health API | `/api/health`, database created |
| 3 | Upload and secure file storage | Valid PDF/JPG/PNG accepted; invalid/oversized files rejected |
| 4 | PDF and image preprocessing | Multi-page PDF rasterization and image normalization tested |
| 5 | Tesseract OCR | Text-native PDF and scanned invoice OCR tests |
| 6 | PaddleOCR optional secondary engine | Installation check, fallback test, error handling |
| 7 | Invoice extraction | Rule-based baseline + LLM structured extraction |
| 8 | OpenRouter model routing | Primary Ling, Gemma fallback, free-only guard, rate-limit handling |
| 9 | Data and financial validation | Required fields, GSTIN format, Decimal arithmetic, tax and total checks |
| 10 | Human review UI | Editable fields, validation findings, save corrections |
| 11 | Persistent history | Refresh, search, filter, open old invoice, document retrieval |
| 12 | Finance submission simulation | Only valid/reviewed invoice can be submitted; duplicate submission guarded |
| 13 | Dashboard and analytics | Counts match database records |
| 14 | Theme and responsive QA | System/light/dark; no clipping or overlap at mobile/tablet/desktop widths |
| 15 | Backend tests | Pytest unit + API + integration tests |
| 16 | Frontend tests and build | Component tests, lint/type checks, production build |
| 17 | Postman and full E2E | Upload → OCR → extraction → edit → validate → submit → history |
| 18 | Reliability and security | File limits, MIME checks, secrets ignored, logs, failure recovery |
| 19 | Docker | Backend/frontend containers start and persist SQLite/uploads |
| 20 | Finalization | README, API docs, screenshots, test report, GitHub-ready repository |

## Acceptance criteria
1. A page refresh never deletes invoice history.
2. Every invoice has a stable UUID and retrievable detail endpoint.
3. OCR/LLM failures are persisted as meaningful statuses and do not crash the API.
4. Financial calculations use `Decimal`, never binary float.
5. No invoice is submitted when required validation errors remain.
6. LLM fallback candidates must have a `:free` suffix.
7. API keys are read only from environment variables and never returned by APIs.
8. Theme choice is applied consistently and accessible contrast is maintained.
9. The mock finance integration is clearly labelled as a simulation, not a real ERP integration.
