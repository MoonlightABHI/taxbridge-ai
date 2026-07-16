# Security and Privacy Document

## Data sensitivity

TaxBridge AI processes PAN, salary, TDS, employer, bank-interest, investment and deduction proof data. This is personal and financial data. Production launch must be privacy-first.

## MVP controls implemented

- Minimal local auth.
- PBKDF2 password hashing.
- Signed HTTP-only cookies.
- Firm-level access checks.
- Encrypted file blobs with Fernet.
- Raw file SHA-256 hashes.
- Upload size limit.
- Audit logs.
- No direct government portal credentials stored.
- No card data stored.

## DPDP-oriented operating principles

- Purpose limitation: collect documents only for tax reconciliation and filing-readiness review.
- Notice and consent: upload portal should show clear purpose, retention and deletion language.
- Data minimization: do not ask for portal passwords in MVP.
- Access rights: support client requests for data summary, correction and deletion.
- Retention: default delete uploaded docs after filing season or firm-configured retention window.
- Breach response: define escalation and user notification process before production.

## Compliance risks

- Handling PAN/tax data increases privacy and reputational risk.
- Tax data can be misused for fraud; access control and auditability matter.
- Automated tax advice could be interpreted as professional advice; the product must require CA review.
- ERI/API integration has regulatory and operational requirements; avoid it until licensing, consent and legal review are complete.
- Government portal scraping or credential storage creates high legal/security risk and should be avoided.

## Production hardening checklist

- HTTPS and HSTS.
- Secure cookie flag.
- CSRF tokens.
- Strong password policy and optional MFA.
- Organization roles: owner, manager, staff, read-only.
- Per-client access audit trail.
- Malware scanning for uploads.
- Object storage encryption with KMS.
- Database encryption/backups.
- Centralized logs with PII redaction.
- Signed upload URLs with expiry.
- Automated document deletion workflows.
- Privacy policy, DPA, incident response plan.
