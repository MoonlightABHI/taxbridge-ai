from __future__ import annotations

from pathlib import Path

from app.models.document import Document
from app.services.mismatch_engine import analyze_documents
from app.services.parsers import parse_document

ROOT = Path(__file__).resolve().parents[1]
SAMPLES = ROOT / "sample_data"


def _doc(kind: str, filename: str, content_type: str) -> Document:
    raw = (SAMPLES / filename).read_bytes()
    parsed = parse_document(kind, filename, raw, content_type)
    extracted = parsed.data
    extracted["warnings"] = parsed.warnings
    return Document(
        client_id=1,
        kind=kind,
        original_filename=filename,
        content_type=content_type,
        encrypted_path="/tmp/none",
        sha256="x" * 64,
        size_bytes=len(raw),
        parse_status="parsed",
        extracted_json=extracted,
    )


def test_form16_parser_extracts_salary_tds_and_pan():
    d = _doc("FORM16", "form16_current_employer.pdf", "application/pdf")
    data = d.extracted_json
    assert data["pan"] == "ABCDE1234F"
    assert data["totals"]["gross_salary"] == 1200000
    assert data["totals"]["tds"] == 118000
    assert data["employers"][0]["tan"] == "BLRA12345B"


def test_ais_and_26as_reconciliation_flags_realistic_issues():
    docs = [
        _doc("FORM16", "form16_current_employer.pdf", "application/pdf"),
        _doc("FORM16", "form16_previous_employer.pdf", "application/pdf"),
        _doc("AIS", "ais_sample.json", "application/json"),
        _doc("FORM26AS", "form26as_sample.csv", "text/csv"),
    ]
    result = analyze_documents(docs, client_pan="ABCDE1234F")
    codes = {f.code for f in result.findings}
    assert "TDS_FORM16_26AS_MISMATCH" in codes
    assert "MULTIPLE_EMPLOYERS" in codes
    assert "AIS_OTHER_INCOME_PRESENT" in codes
    assert "CAPITAL_GAINS_ITR_FORM_RISK" in codes
    assert result.status in {"Mismatch Found", "Needs Client Clarification"}
    assert result.readiness_score < 100


def test_supporting_documents_reduce_deduction_proof_flag():
    docs = [
        _doc("FORM16", "form16_current_employer.pdf", "application/pdf"),
        _doc("AIS", "ais_sample.json", "application/json"),
        _doc("FORM26AS", "form26as_sample.csv", "text/csv"),
        _doc("SUPPORTING", "supporting_documents.txt", "text/plain"),
    ]
    result = analyze_documents(docs, client_pan="ABCDE1234F")
    codes = {f.code for f in result.findings}
    assert "DEDUCTION_PROOF_PENDING" not in codes
