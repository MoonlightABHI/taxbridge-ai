# TaxBridge AI

TaxBridge AI is an India-focused SaaS MVP for Chartered Accountants, HR/payroll teams, and salaried employees. It is deliberately **not** a full ITR filing platform. The v1 product solves the pre-filing workflow: secure document collection, Form 16/AIS/26AS extraction, mismatch detection, client clarification checklists, and CA-ready filing-readiness reports.

## MVP wedge

**Form 16 + AIS + Form 26AS mismatch checker and filing-readiness report for CA firms.**

The first customer is a CA/firm user who needs to prepare many salaried clients before ITR filing season. The employee/client upload portal is login-free through a secure invite token.

## What works now

- CA workspace registration/login
- CA dashboard with client statuses
- Client creation with PAN and assessment year
- Secure client upload link
- CA-side and client-side document upload
- Encrypted local file storage with SHA-256 hashes
- Form 16 PDF parser using `pdfplumber`
- AIS JSON/CSV/PDF-style text parser
- Form 26AS CSV/JSON/PDF-style text parser
- Salary slip/supporting document intake
- Mismatch/risk engine
- Filing-readiness score and status labels
- Client clarification checklist
- Downloadable PDF report generated with ReportLab
- Audit log
- Seed/demo data and pytest coverage

## What this MVP intentionally does not do

- Direct ITR filing
- ERI API integration
- Government portal scraping
- AIS feedback submission
- TRACES login/download automation
- Final tax advice or statutory certification

## Local setup

```bash
cd taxbridge-ai
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python scripts/generate_sample_docs.py
python scripts/seed_demo.py
uvicorn app.main:app --reload
```

Open `http://127.0.0.1:8000`.

Demo credentials after seeding:

```text
Email: demo@taxbridge.ai
Password: demo12345
```

## Run tests

```bash
pytest -q
```

Expected: all tests pass.

## Project structure

```text
app/
  core/               config, auth, database, encrypted storage
  models/             SQLAlchemy models
  services/           parsers, mismatch engine, report generator, audit
  templates/          server-rendered UI
  static/             CSS
scripts/
  generate_sample_docs.py
  seed_demo.py
docs/                 product, architecture, legal/compliance, sales docs
sample_data/          dummy PDFs/JSON/CSV and sample report
tests/                parser, engine, app smoke tests
```

## Environment variables

See `.env.example`.

Key variables:

- `APP_SECRET_KEY`: signs session cookies. Use a long random value in production.
- `DATABASE_URL`: defaults to SQLite. Use PostgreSQL in production.
- `DATA_DIR`: encrypted file storage directory.
- `FILE_ENCRYPTION_KEY`: Fernet key. If blank locally, the app creates `DATA_DIR/.local_fernet_key`. In production, use a managed secret/KMS-backed key.
- `SESSION_MAX_AGE_SECONDS`: signed session lifetime.

Generate a Fernet key:

```bash
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

## Production notes

For a real SaaS launch:

- Use PostgreSQL instead of SQLite.
- Replace local encrypted files with S3-compatible object storage plus KMS envelope encryption.
- Put the app behind HTTPS only.
- Add CSRF protection for form posts if continuing with cookie sessions.
- Add rate limiting, malware scanning, DLP, and stronger audit trails.
- Use a dedicated transactional email provider for client upload links.
- Use Razorpay Checkout/subscriptions; do not store card data.
- Run privacy/legal review under DPDP Act obligations before accepting real tax documents.

## Disclaimer

TaxBridge AI is a document reconciliation and filing-readiness tool. It is not a substitute for professional judgement by a qualified Chartered Accountant, and it does not file returns or communicate with the Income Tax Department in this MVP.
