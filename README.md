# GeM Bid Compliance Platform

Procurement teams on the Government e-Marketplace (GeM) still check vendor certificates by hand. This project automates that first pass for a CPCL-style bid: it reads GST, Udyam (MSME), and EPFO PDFs, extracts the registration fields, compares them with registry records, and returns a single compliance verdict.

The live demo uses **mock registries** and synthetic certificates. It does not call GSTN, Udyam, or EPFO production systems.

**Live demo:** https://gem-compliance.apps.grok.bot

![Demo console landing page](docs/screenshots/console-landing.png)

![Compliant sample bid report](docs/screenshots/compliant-report.png)

![Suspended GST sample report](docs/screenshots/suspended-report.png)

## What a reviewer can try in one minute

1. Open the demo console.
2. Run **Compliant bid** — Super Mech Engineers, all three certificates active and matching.
3. Run **Suspended GST registration** — Apex Boiler Services is on the mock GSTN list as Suspended.
4. Run **Name mismatch across documents** — a Super Mech GST certificate paired with a Western Piping Udyam certificate.
5. Optionally download the sample PDFs and upload them yourself.

No API key is required for the public demo. If `GOOGLE_API_KEY` is unset, extraction falls back to regex parsers, which is enough for the sample certificates.

## Features

- PDF upload for GST, Udyam, and EPFO certificates, individually or as one bid
- Field extraction with Gemini structured output, plus a regex fallback when no key is configured
- Registry checks: ID exists, status is Active, name matches, GSTIN state code matches
- Cross-document name consistency for a unified bid report
- Demo console with sample scenarios, empty/error/loading states, and a detailed report
- Optional `X-API-Key` protection for non-demo deployments
- Pytest suite, Ruff lint, Docker image, and GitHub Actions CI

## Architecture

```
Browser demo (/ui)
        │
        ▼
FastAPI  ──►  extractor.py   PDF text (PyMuPDF) → Gemini or regex fields
        │
        ├──►  verifier.py    mock GSTN / Udyam / EPFO JSON + name matching
        │
        └──►  unified report COMPLIANT / NON_COMPLIANT with reasons
```

| Path | Role |
| --- | --- |
| `app/main.py` | HTTP routes, upload limits, demo samples |
| `app/extractor.py` | PDF parsing and field extraction |
| `app/verifier.py` | Registry lookup, name matching, bid roll-up |
| `app/samples.py` | Synthetic certificates for the public demo |
| `static/index.html` | Recruiter-facing demo console |
| `mock_portal_data/` | Stand-in GSTN, Udyam, and EPFO records |

## Tech stack

- Python 3.10+ and FastAPI
- PyMuPDF for PDF text extraction
- Pydantic models for request and response validation
- LangChain Google GenAI for optional Gemini extraction
- Pytest and Ruff
- Docker / Docker Compose

## Run locally

```bash
git clone https://github.com/PrashantMaurya007/Gem_Compliance_Platform.git
cd Gem_Compliance_Platform

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # optional; the app runs without a Gemini key
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

| Surface | URL |
| --- | --- |
| Demo console | http://localhost:8000/ui/ |
| API info | http://localhost:8000/api |
| OpenAPI docs | http://localhost:8000/docs |
| Health | http://localhost:8000/health |

Docker:

```bash
docker compose up --build
```

## Tests and lint

```bash
pytest -q
ruff check .
```

`python run_tests.py` is a legacy script that writes temporary PDFs, hits the same endpoints, and deletes the files.

## Configuration

Copy `.env.example` and set only what you need.

| Variable | Purpose | Default |
| --- | --- | --- |
| `GOOGLE_API_KEY` | Gemini key for LLM extraction. Leave blank to use regex only. | empty |
| `GEMINI_MODEL` | Gemini model name | `gemini-2.5-flash` |
| `ALLOWED_ORIGINS` | Comma-separated CORS origins | local demo origins |
| `API_KEY` | If set, `/verify/*` and `/mock-records/*` require `X-API-Key` | empty |
| `REQUIRE_API_KEY` | Force the API key check | `true` when `API_KEY` is set |
| `MAX_FILE_SIZE_MB` | Upload cap | `10` |
| `LOG_LEVEL` | Logging verbosity | `INFO` |

Keep secrets in the environment or a host secret store. Do not commit `.env`.

## API

| Method | Path | Purpose |
| --- | --- | --- |
| `GET` | `/` | Redirects to the demo console |
| `GET` | `/api` | Platform metadata |
| `GET` | `/health` | Liveness and registry load status |
| `GET` | `/demo/samples` | Sample certificate catalog |
| `POST` | `/demo/run/{scenario}` | One-click sample bid (`compliant`, `suspended`, `mismatch`) |
| `POST` | `/verify/gst` | Verify one GST PDF |
| `POST` | `/verify/udyam` | Verify one Udyam PDF |
| `POST` | `/verify/epfo` | Verify one EPFO PDF |
| `POST` | `/verify/bid` | Unified bid verification |
| `GET` | `/mock-records/{type}` | Inspect mock registry rows |

## How verification works

1. Reject files that are not PDFs or that exceed the size cap.
2. Extract text with PyMuPDF. Image-only scans are rejected; OCR is not implemented.
3. Extract fields with Gemini when a key is present, otherwise with regex.
4. Look up the ID in the mock registry and check status, name, and GST state code.
5. For a bid, compare names across the documents that were submitted.
6. Return `COMPLIANT` only when every submitted document passes and the names agree.

## Limits

- Registries are local JSON files, not live government APIs.
- There is no audit database; each request is stateless.
- Scanned certificates without a text layer are rejected.
- A shared API key is enough for a service demo, not for multi-user production auth.

## Security notes

- The public demo is intentionally open and rate-limited. Set `API_KEY` before putting this on a private network.
- Uploaded PDFs are parsed in memory and are not stored.
- Sample certificates are synthetic and labelled as demo data.

## License

MIT. See [LICENSE](LICENSE).
