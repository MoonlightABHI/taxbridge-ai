from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.document import Document
from app.models.finding import ChecklistItem, Finding

REQUIRED_KINDS = {"FORM16": "Form 16", "AIS": "AIS", "FORM26AS": "Form 26AS"}
THRESHOLD_RUPEES = 100


@dataclass
class FindingDraft:
    code: str
    severity: str
    title: str
    description: str
    source: str
    suggested_action: str
    amount_delta: int | None = None


@dataclass
class ChecklistDraft:
    title: str
    reason: str
    requested_document: str | None = None
    status: str = "open"


@dataclass
class AnalysisResult:
    status: str
    readiness_score: int
    findings: list[FindingDraft] = field(default_factory=list)
    checklist: list[ChecklistDraft] = field(default_factory=list)
    summary: dict[str, Any] = field(default_factory=dict)


def _sum_docs(documents: list[Document], kind: str, field_name: str) -> int:
    total = 0
    for doc in documents:
        if doc.kind == kind:
            total += int((doc.extracted_json or {}).get("totals", {}).get(field_name, 0) or 0)
    return total


def _all_employers(documents: list[Document], *kinds: str) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for doc in documents:
        if doc.kind in kinds:
            rows.extend((doc.extracted_json or {}).get("employers", []) or [])
    return rows


def _pan_values(documents: list[Document]) -> set[str]:
    vals = set()
    for doc in documents:
        pan = (doc.extracted_json or {}).get("pan")
        if pan:
            vals.add(str(pan).upper())
    return vals


def _support_keywords(documents: list[Document]) -> set[str]:
    vals: set[str] = set()
    for doc in documents:
        if doc.kind in {"SUPPORTING", "SALARY_SLIP"}:
            vals.update(str(k).lower() for k in ((doc.extracted_json or {}).get("keywords", []) or []))
    return vals


def _total_old_regime_deductions(documents: list[Document]) -> int:
    total = 0
    for doc in documents:
        if doc.kind == "FORM16":
            for employer in (doc.extracted_json or {}).get("employers", []) or []:
                total += int(employer.get("deductions_80c", 0) or 0)
                total += int(employer.get("deductions_80d", 0) or 0)
                total += int(employer.get("hra_exemption", 0) or 0)
    return total


def _new_regime_detected(documents: list[Document]) -> bool:
    for doc in documents:
        if doc.kind == "FORM16":
            for employer in (doc.extracted_json or {}).get("employers", []) or []:
                regime = str(employer.get("regime", "")).lower()
                if "new" in regime or "115bac" in regime:
                    return True
    return False


def analyze_documents(documents: list[Document], client_pan: str | None = None) -> AnalysisResult:
    kinds = {d.kind for d in documents}
    findings: list[FindingDraft] = []
    checklist: list[ChecklistDraft] = []

    missing = [label for kind, label in REQUIRED_KINDS.items() if kind not in kinds]
    for label in missing:
        checklist.append(ChecklistDraft(title=f"Upload {label}", reason=f"{label} is required for filing-readiness reconciliation.", requested_document=label))
        findings.append(FindingDraft(
            code=f"MISSING_{label.upper().replace(' ', '_')}",
            severity="high",
            title=f"{label} missing",
            description=f"The file cannot be marked ready because {label} has not been uploaded.",
            source="document intake",
            suggested_action=f"Ask client to upload the latest {label} downloaded from the official portal or employer.",
        ))

    parse_warnings = []
    for doc in documents:
        warnings = (doc.extracted_json or {}).get("warnings", [])
        for warning in warnings:
            parse_warnings.append(f"{doc.original_filename}: {warning}")
    if parse_warnings:
        findings.append(FindingDraft(
            code="PARSER_CONFIDENCE_LOW",
            severity="medium",
            title="Some uploaded files need manual extraction review",
            description="; ".join(parse_warnings[:5]),
            source="parser",
            suggested_action="Open extracted values before relying on the report. Re-upload clearer PDFs/CSV/JSON where needed.",
        ))

    pans = _pan_values(documents)
    if client_pan:
        pans.add(client_pan.upper())
    if len(pans) > 1:
        findings.append(FindingDraft(
            code="PAN_MISMATCH",
            severity="high",
            title="PAN mismatch across client profile and uploaded documents",
            description=f"Detected multiple PAN values: {', '.join(sorted(pans))}.",
            source="PAN extraction",
            suggested_action="Confirm the correct taxpayer PAN and re-upload documents for the same person only.",
        ))

    form16_salary = _sum_docs(documents, "FORM16", "gross_salary")
    form16_taxable_salary = _sum_docs(documents, "FORM16", "taxable_salary")
    form16_tds = _sum_docs(documents, "FORM16", "tds")
    ais_salary = _sum_docs(documents, "AIS", "gross_salary")
    ais_tds = _sum_docs(documents, "AIS", "tds")
    f26_salary = _sum_docs(documents, "FORM26AS", "gross_salary")
    f26_tds = _sum_docs(documents, "FORM26AS", "tds")
    ais_interest = _sum_docs(documents, "AIS", "interest_income")
    ais_dividend = _sum_docs(documents, "AIS", "dividend_income")
    ais_capital_gains = _sum_docs(documents, "AIS", "capital_gains")
    old_deductions = _total_old_regime_deductions(documents)

    if form16_tds and f26_tds and abs(form16_tds - f26_tds) > THRESHOLD_RUPEES:
        delta = form16_tds - f26_tds
        findings.append(FindingDraft(
            code="TDS_FORM16_26AS_MISMATCH",
            severity="high",
            title="TDS in Form 16 does not match Form 26AS",
            description=f"Form 16 TDS is Rs {form16_tds:,}, while Form 26AS salary TDS is Rs {f26_tds:,}. Difference: Rs {abs(delta):,}.",
            source="Form 16 vs Form 26AS",
            suggested_action="Check whether the employer filed/revised the salary TDS return and whether the latest Form 16 has been issued. Do not mark ready until CA reviews supporting proof.",
            amount_delta=delta,
        ))

    if form16_tds and ais_tds and abs(form16_tds - ais_tds) > THRESHOLD_RUPEES:
        delta = form16_tds - ais_tds
        findings.append(FindingDraft(
            code="TDS_FORM16_AIS_MISMATCH",
            severity="medium",
            title="TDS in Form 16 differs from AIS",
            description=f"Form 16 TDS is Rs {form16_tds:,}, while AIS total TDS from uploaded data is Rs {ais_tds:,}. Difference: Rs {abs(delta):,}.",
            source="Form 16 vs AIS",
            suggested_action="Review AIS TDS details and submit AIS feedback on incorrect entries where applicable. Retain Form 16 and salary slip proof.",
            amount_delta=delta,
        ))

    compare_salary = ais_salary or f26_salary
    compare_source = "AIS" if ais_salary else "Form 26AS"
    if form16_salary and compare_salary and abs(form16_salary - compare_salary) > max(1000, round(form16_salary * 0.01)):
        delta = form16_salary - compare_salary
        findings.append(FindingDraft(
            code="SALARY_MISMATCH",
            severity="medium",
            title=f"Salary reported in Form 16 differs from {compare_source}",
            description=f"Form 16 gross salary is Rs {form16_salary:,}; {compare_source} salary is Rs {compare_salary:,}. Difference: Rs {abs(delta):,}.",
            source=f"Form 16 vs {compare_source}",
            suggested_action="Check whether all employers have been included, whether AIS has updated Annexure II salary, and whether Form 16 Part B taxable salary differs due to exemptions/deductions.",
            amount_delta=delta,
        ))

    employers = _all_employers(documents, "FORM16", "FORM26AS", "AIS")
    unique_tans = {str(e.get("tan")) for e in employers if e.get("tan")}
    if len(unique_tans) > 1:
        findings.append(FindingDraft(
            code="MULTIPLE_EMPLOYERS",
            severity="medium",
            title="Multiple employers detected",
            description=f"Detected {len(unique_tans)} employer TANs across uploaded documents.",
            source="Form 16/AIS/26AS employers",
            suggested_action="Ask the client to confirm all employers, previous-employer Form 16s, joining/leaving dates, and whether previous salary was disclosed to the current employer.",
        ))
        checklist.append(ChecklistDraft(
            title="Confirm previous/current employer salary details",
            reason="Multiple employers can cause under-deduction of TDS if previous salary was not disclosed to the current employer.",
            requested_document="All Form 16s and final payslips",
        ))

    other_income_total = ais_interest + ais_dividend
    if other_income_total > 0:
        findings.append(FindingDraft(
            code="AIS_OTHER_INCOME_PRESENT",
            severity="low",
            title="AIS contains income outside salary",
            description=f"AIS shows Rs {ais_interest:,} interest income and Rs {ais_dividend:,} dividend income. These may not appear in Form 16.",
            source="AIS",
            suggested_action="Ask client to confirm bank interest, FD interest, dividend statements, Form 16A, and whether taxes/advance tax cover this income.",
            amount_delta=other_income_total,
        ))
        checklist.append(ChecklistDraft(
            title="Confirm non-salary income shown in AIS",
            reason="Other income may require separate reporting and may affect tax liability/readiness.",
            requested_document="Bank interest certificate, Form 16A, dividend statement",
        ))

    if ais_capital_gains > 0:
        severity = "high" if ais_capital_gains > 125000 else "medium"
        findings.append(FindingDraft(
            code="CAPITAL_GAINS_ITR_FORM_RISK",
            severity=severity,
            title="AIS indicates capital gains activity",
            description=f"AIS shows capital gains or securities-related value of Rs {ais_capital_gains:,}. ITR-1 eligibility may be affected depending on details.",
            source="AIS",
            suggested_action="Collect broker capital gains statement and decide ITR-1 vs ITR-2 after CA review.",
            amount_delta=ais_capital_gains,
        ))
        checklist.append(ChecklistDraft(
            title="Upload capital gains statement",
            reason="Capital gains entries in AIS need broker-level validation before return preparation.",
            requested_document="Broker capital gains report",
        ))

    if _new_regime_detected(documents) and old_deductions > 0:
        findings.append(FindingDraft(
            code="REGIME_DEDUCTION_CONFLICT",
            severity="high",
            title="New regime detected but old-regime deductions/exemptions appear in Form 16",
            description=f"Detected Rs {old_deductions:,} of HRA/80C/80D-like claims while Form 16 text indicates new regime.",
            source="Form 16 regime/deduction extraction",
            suggested_action="Verify the intended tax regime. Old-regime deductions are generally not available under the new regime except limited allowed deductions; CA must review before filing.",
            amount_delta=old_deductions,
        ))

    support_keywords = _support_keywords(documents)
    if old_deductions > 0 and not support_keywords:
        findings.append(FindingDraft(
            code="DEDUCTION_PROOF_PENDING",
            severity="medium",
            title="Deduction/exemption claims need supporting documents",
            description=f"Form 16 indicates Rs {old_deductions:,} of old-regime deductions/exemptions, but no supporting proof file was detected.",
            source="Form 16 + support document intake",
            suggested_action="Ask client to upload proofs used for HRA/80C/80D/home loan/NPS, or mark as reviewed if already checked offline.",
            amount_delta=old_deductions,
        ))
        checklist.append(ChecklistDraft(
            title="Upload deduction and exemption proofs",
            reason="CA should verify documents for claimed deductions before filing-readiness sign-off.",
            requested_document="80C/80D/HRA/home loan/NPS proofs",
        ))

    total_income_estimate = max(form16_salary, ais_salary, f26_salary) + other_income_total + ais_capital_gains
    if total_income_estimate > 5_000_000:
        findings.append(FindingDraft(
            code="ITR1_INCOME_LIMIT_RISK",
            severity="medium",
            title="Total income may exceed ITR-1 limit",
            description=f"Estimated income from uploaded files is Rs {total_income_estimate:,}, above Rs 50 lakh.",
            source="Filing-readiness heuristic",
            suggested_action="Do not assume ITR-1. CA should evaluate ITR-2/other applicable return form.",
            amount_delta=total_income_estimate - 5_000_000,
        ))

    score = 100
    for f in findings:
        score -= {"high": 22, "medium": 12, "low": 5, "info": 2}.get(f.severity, 5)
    score = max(0, min(100, score))

    severities = {f.severity for f in findings}
    if missing:
        status = "Documents Pending"
    elif "high" in severities:
        status = "Mismatch Found"
    elif "medium" in severities:
        status = "Needs Client Clarification"
    elif "low" in severities:
        status = "Ready for CA Review"
    else:
        status = "Ready to File"

    summary = {
        "documents_uploaded": len(documents),
        "kinds_present": sorted(kinds),
        "form16_salary": form16_salary,
        "form16_taxable_salary": form16_taxable_salary,
        "form16_tds": form16_tds,
        "ais_salary": ais_salary,
        "ais_tds": ais_tds,
        "form26as_salary": f26_salary,
        "form26as_tds": f26_tds,
        "ais_interest": ais_interest,
        "ais_dividend": ais_dividend,
        "ais_capital_gains": ais_capital_gains,
        "unique_employer_tans": sorted(unique_tans),
        "estimated_total_income": total_income_estimate,
    }
    return AnalysisResult(status=status, readiness_score=score, findings=findings, checklist=checklist, summary=summary)


def persist_analysis(db: Session, client: Client) -> AnalysisResult:
    # Replace previous auto-generated findings/checklist for simple MVP idempotence.
    for item in list(client.findings):
        db.delete(item)
    for item in list(client.checklist_items):
        db.delete(item)
    db.flush()

    result = analyze_documents(list(client.documents), client_pan=client.pan)
    client.status = result.status
    client.readiness_score = result.readiness_score

    for f in result.findings:
        db.add(Finding(
            client_id=client.id,
            code=f.code,
            severity=f.severity,
            title=f.title,
            description=f.description,
            source=f.source,
            suggested_action=f.suggested_action,
            amount_delta=f.amount_delta,
        ))
    for c in result.checklist:
        db.add(ChecklistItem(
            client_id=client.id,
            title=c.title,
            reason=c.reason,
            requested_document=c.requested_document,
            status=c.status,
        ))
    db.commit()
    db.refresh(client)
    return result
