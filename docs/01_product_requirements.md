# Product Requirements Document

## Product name

TaxBridge AI

## Product positioning

TaxBridge AI is a CA-first filing-readiness and reconciliation SaaS for Indian salaried-tax workflows. It helps firms collect Form 16, AIS, Form 26AS, salary slips and supporting documents, extract values, detect mismatches, request clarifications and decide whether a client file is ready for ITR preparation.

## Non-goals

- No direct ITR filing in MVP.
- No ERI API integration in MVP.
- No Income Tax portal/TRACES scraping.
- No final legal/tax advice.
- No automated AIS feedback submission.

## Personas

### 1. CA firm owner / partner

Needs a reliable pre-filing quality-control layer, staff workflow visibility and reportable review trail.

### 2. CA staff / article assistant

Needs to chase documents, parse data, compare numbers and prepare a clean review pack for the senior CA.

### 3. Salaried client / employee

Needs a simple upload link, clear missing-document checklist and confidence that the CA saw the mismatches before filing.

### 4. HR/payroll manager

Needs fewer employee escalations around Form 16, previous employer salary, tax regime choice and proof submission.

## Core jobs to be done

- Collect all tax documents through a secure link.
- Identify missing Form 16/AIS/26AS files.
- Extract PAN, employer TAN, salary, taxable salary, TDS, deductions and other income.
- Compare Form 16 vs 26AS TDS.
- Compare Form 16 vs AIS salary/TDS.
- Identify multiple employers.
- Identify other income in AIS not covered by Form 16.
- Identify capital gains/ITR form eligibility risk.
- Identify old/new regime conflict.
- Generate client clarification checklist.
- Produce CA-ready PDF report.

## MVP acceptance criteria

- A CA can register, login and create clients.
- A client receives a token upload link and can upload documents without login.
- Uploaded files are encrypted at rest.
- Form 16 sample PDFs, AIS JSON/CSV and 26AS CSV are parsed.
- Mismatch rules produce readable findings.
- Dashboard shows statuses: Documents Pending, Parsing Complete, Mismatch Found, Needs Client Clarification, Ready for CA Review, Ready to File.
- PDF report downloads successfully.
- Seed demo can be run locally.
- Automated tests pass.
