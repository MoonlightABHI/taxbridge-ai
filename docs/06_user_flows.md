# User Flow Document

## CA onboarding

1. CA lands on TaxBridge AI.
2. CA creates workspace with firm name, email and password.
3. Dashboard opens with starter plan and empty client list.
4. CA creates first client.

## Client upload link

1. CA opens client file.
2. System displays secure upload URL based on invite token.
3. CA shares link by email/WhatsApp manually in MVP.
4. Client opens link without account.
5. Client selects document type and uploads files.
6. System encrypts files, parses values and records audit event.

## Employee document upload

Required initial upload set:

- Form 16 from current employer.
- Form 16 from previous employers if job changed.
- AIS downloaded from Income Tax portal, preferably JSON/CSV/PDF.
- Form 26AS from portal/TRACES.
- Salary slips if Form 16 is unclear or current-year TDS proof is needed.
- Deduction proofs for HRA, 80C, 80D, NPS, home loan, etc.

## Form 16 parsing

1. Extract text from PDF.
2. Detect PAN, employee name, assessment year, employer TAN, regime, salary, taxable salary, TDS and deductions.
3. Store canonical JSON.
4. Add parser warning if PAN/TDS/salary confidence is low.

## AIS/26AS upload and parsing

1. Accept JSON/CSV/PDF-style text.
2. Normalize AIS rows into category, source, amount, TDS and TAN.
3. Normalize 26AS rows into section, deductor, TAN, amount paid and tax deducted.
4. Compute totals.

## Mismatch detection

1. Verify required docs are present.
2. Compare PAN across docs.
3. Compare Form 16 TDS vs Form 26AS TDS.
4. Compare Form 16 TDS/salary vs AIS.
5. Detect multiple employer TANs.
6. Detect AIS other income and capital gains.
7. Detect regime/deduction conflicts.
8. Detect deduction claims without supporting documents.
9. Generate status and score.

## Review dashboard

CA sees:

- readiness status,
- score,
- extracted summary,
- uploaded documents,
- mismatch findings,
- checklist,
- report download.

## Client clarification request

MVP creates checklist items such as:

- Upload previous employer Form 16.
- Confirm bank interest and dividend income.
- Upload broker capital gains report.
- Upload deduction/exemption proofs.
- Confirm correct tax regime.

## Filing-readiness status labels

- Documents Pending
- Parsing Complete
- Mismatch Found
- Needs Client Clarification
- Ready for CA Review
- Ready to File
