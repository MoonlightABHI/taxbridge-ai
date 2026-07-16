# Technical Architecture

## Chosen MVP stack

- **Backend and frontend shell:** FastAPI with Jinja templates.
- **Database:** SQLite locally, PostgreSQL recommended for production.
- **ORM:** SQLAlchemy 2.x.
- **File parsing:** Python `pdfplumber`, CSV and JSON parsers.
- **PDF reports:** ReportLab.
- **Authentication:** signed HTTP-only cookie sessions and PBKDF2 password hashing.
- **File storage:** encrypted local file storage in MVP; S3-compatible storage in production.
- **Hosting:** Render/Fly.io/Railway/AWS App Runner for backend; managed PostgreSQL; object storage later.

## Why not Next.js in this MVP

A split Next.js + API + worker stack is attractive for scale, but it adds auth, upload, deployment and CORS complexity before product-market validation. For a CA-first MVP, server-rendered FastAPI is faster to ship, easier to audit and still supports JSON API endpoints for a later React/Next.js frontend.

## Production target architecture

```text
Browser/Client Portal
        |
        | HTTPS
        v
FastAPI web app/API  ---- PostgreSQL
        |
        | async job queue later
        v
Parser worker(s) ---- S3-compatible object storage + KMS
        |
        v
Report generator
```

## Data flow

1. CA creates client.
2. System creates invite token.
3. Client uploads documents.
4. App encrypts file bytes and stores hash/metadata.
5. Parser extracts canonical data.
6. Mismatch engine compares all uploaded documents.
7. Findings/checklist/status/score are persisted.
8. PDF report is generated on demand.

## Security controls in code

- PBKDF2-HMAC-SHA256 password hashing with per-password random salt.
- Signed HTTP-only cookie session.
- Server-side access checks by firm owner.
- Encrypted file storage with Fernet.
- SHA-256 file hashes.
- Upload size limit.
- Audit log for login, uploads, analysis, reports and checklist changes.

## Production hardening backlog

- HTTPS-only secure cookies.
- CSRF tokens for form posts.
- Malware scanning.
- Rate limiting.
- S3 object lifecycle policies.
- KMS key rotation.
- Postgres row-level constraints and backups.
- Observability: logs, traces, Sentry.
- Background parsing queue.
- DLP controls and PII masking in logs.
