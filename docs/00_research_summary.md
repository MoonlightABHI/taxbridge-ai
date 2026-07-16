# Research Summary - TaxBridge AI

## Validated problem statement

Indian salaried-tax filing has a large pre-filing reconciliation problem. The user often has Form 16 from one or more employers, AIS/TIS from the Income Tax portal, Form 26AS/TRACES tax-credit data, salary slips, and deduction proofs. These documents can disagree on salary, TDS, employer TAN, deductions, regime choice, other income, capital gains, and tax credit availability.

The pain is strongest for CA firms during filing season because they must manually collect documents, compare values, ask clients for clarifications, and decide whether the file is ready to prepare the ITR. Employees suffer from confusion and surprise tax liability. HR/payroll teams suffer from employee escalations around Form 16, regime declarations, previous-employer salary, and proof submission.

## Evidence from official sources

- The Income Tax Department says AIS gives a comprehensive view of taxpayer information, including TDS/TCS, SFT information, payment of taxes, demand/refund and other information; it also allows feedback and shows reported/modified values.
- The Income Tax Department says TIS is an information-category-wise aggregate used for prefilling where applicable.
- From AY 2023-24, Form 26AS on TRACES displays only TDS/TCS related data, while other information is available in AIS.
- The Income Tax Department's tax credit mismatch FAQ says a mismatch exists when claimed TDS/TCS/challan amounts differ from 26AS, and for TDS mismatches the taxpayer should inform the employer/deductor so they can file a revised TDS return.
- Official salaried individual guidance identifies Form 16 as employer-provided proof of income, deductions/exemptions and TDS, and Form 12BB as employee-provided evidence for HRA, home-loan interest and deduction claims.
- Official old-vs-new regime FAQ says new regime is default from AY 2024-25, employees should intimate employers during the year, and many Chapter VI-A deductions are not available under the new regime except limited specified deductions.

## Evidence from market/news/community sources

- Chartered accountants and associations have publicly reported Form 16/AIS/26AS mismatch and portal reconciliation issues during filing season.
- Personal finance media repeatedly warns salaried employees to reconcile Form 16, AIS and 26AS to avoid notices, denial of credit, delayed refunds or unexpected tax demand.
- CA forums show long-running confusion between Form 16 Part A/26AS TDS data and Form 16 Part B taxable salary after exemptions/deductions.
- Competitors such as ClearTax, TaxCloud, Quicko and TaxBuddy solve ITR filing, assisted filing and data autofill. The gap is a focused CA-first intake/reconciliation product that sits before filing and generates a client clarification trail.

## Who suffers most

1. **Small and mid-sized CA firms** - highest willingness to pay; repeated seasonal workflow; many files; currently use WhatsApp/email/Excel/manual comparisons.
2. **HR/payroll teams** - meaningful pain, but sales cycles are longer and they may only need a payroll-year-end module.
3. **Employees** - high confusion, but lower willingness to pay directly; best reached through CA/HR workflows.

## Current manual workflow

- Client emails/WhatsApps Form 16, AIS, 26AS, bank interest certificates and proofs.
- CA staff manually renames files and tracks missing documents in Excel.
- Staff opens Form 16, AIS and 26AS side by side.
- Staff compares salary/TDS totals and employer TANs.
- Staff identifies multiple-employer cases, missing previous Form 16s and old/new regime issues.
- Staff messages client for clarifications and proof.
- Senior CA reviews and decides whether to prepare ITR.

## Narrow wedge

Build a CA-first “Form 16 + AIS + 26AS mismatch checker and filing-readiness report.” It should produce:

- extracted values,
- mismatches,
- reasons and suggested actions,
- client checklist,
- readiness score,
- PDF report for CA/client review.

Do not build direct ITR filing in v1.

## Source list used

Official:

- Income Tax Department AIS FAQ: https://www.incometax.gov.in/iec/foportal/ais-faq
- Income Tax Department Tax Credit Mismatch FAQ: https://www.incometax.gov.in/iec/foportal/help/e-filing-manage-tax-credit-mismatch-faq
- Income Tax Department Salaried Individuals AY 2026-27: https://www.incometax.gov.in/iec/foportal/help/individual/return-applicable-1
- Income Tax Department Old vs New Regime FAQ: https://www.incometax.gov.in/iec/foportal/help/new-tax-vs-old-tax-regime-faqs
- Income Tax Department ERI services/API pages: https://www.incometax.gov.in/iec/foportal/help/eri/servicesavailable
- DPDP Act 2023, India Code: https://www.indiacode.nic.in/bitstream/123456789/22037/1/a2023-22.pdf
- CERT-In Directions 2022: https://www.cert-in.org.in/PDF/CERT-In_Directions_70B_28.04.2022.pdf

Market/news/community:

- Economic Times: Form 26AS/AIS/Form 16 mismatch filing issue reports.
- Economic Times: salaried employee TDS shock and AIS/26AS tracking guidance.
- Business Standard: Form 16/AIS mismatch common issue.
- Financial Express: Form 16/26AS TDS mismatch risk.
- CAclubindia: AIS/26AS correction and Form 16/26AS mismatch discussions.
- ClearTax/TaxCloud, Quicko, TaxBuddy product pages and guides.
