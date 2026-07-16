# API Specification

The MVP is server-rendered HTML-first with JSON endpoints where useful. All authenticated routes require a signed session cookie.

## Public routes

### GET /
Landing page.

### GET /health
Returns service status.

Response:

```json
{"ok": true, "app": "TaxBridge AI"}
```

### GET /register
Registration page.

### POST /register
Form fields: `firm_name`, `email`, `password`.
Creates workspace and starts session.

### GET /login
Login page.

### POST /login
Form fields: `email`, `password`.

### POST /logout
Clears session.

### GET /upload/{token}
Client upload portal.

### POST /upload/{token}
Multipart form fields:

- `kind`: FORM16, AIS, FORM26AS, SALARY_SLIP, SUPPORTING
- `files`: one or more files

## Authenticated web routes

### GET /app
CA dashboard.

### POST /app/clients
Form fields: `name`, `email`, `pan`, `assessment_year`.

### GET /app/clients/{client_id}
Client file dashboard.

### POST /app/clients/{client_id}/documents
Multipart upload for CA-side document upload.

### POST /app/clients/{client_id}/analyze
Runs mismatch engine and persists findings/checklist/status/score.

### GET /app/clients/{client_id}/report.pdf
Generates CA-ready PDF report.

### GET /app/documents/{document_id}/download
Decrypts and downloads original file if the document belongs to the current firm.

### POST /app/documents/{document_id}/delete
Deletes DB record and encrypted blob.

### POST /app/checklist/{item_id}/toggle
Toggles checklist item open/closed.

### GET /app/settings
Settings and audit log.

## JSON endpoints

### GET /api/clients
Returns client list.

Example:

```json
[
  {"id": 1, "name": "Priya Sharma", "email": "priya@example.com", "pan": "ABCDE1234F", "status": "Mismatch Found", "readiness_score": 39}
]
```

### GET /api/clients/{client_id}/analysis
Returns computed analysis without necessarily persisting it.

Example shape:

```json
{
  "client": {"id": 1, "name": "Priya Sharma", "pan": "ABCDE1234F", "status": "Mismatch Found", "readiness_score": 39},
  "computed_status": "Mismatch Found",
  "computed_readiness_score": 39,
  "summary": {"form16_tds": 139000, "form26as_tds": 136000},
  "findings": [{"code": "TDS_FORM16_26AS_MISMATCH", "severity": "high"}],
  "checklist": [{"title": "Confirm previous/current employer salary details", "status": "open"}]
}
```
