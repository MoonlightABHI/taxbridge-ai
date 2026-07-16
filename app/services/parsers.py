from __future__ import annotations

import csv
import io
import json
import re
from dataclasses import dataclass
from typing import Any

import pdfplumber

MONEY_RE = r"(?:Rs\.?|INR|₹)?\s*([0-9][0-9,]*(?:\.\d+)?)"
PAN_RE = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")
TAN_RE = re.compile(r"\b([A-Z]{4}[0-9]{5}[A-Z])\b")


@dataclass
class ParseResult:
    source_kind: str
    text: str
    data: dict[str, Any]
    warnings: list[str]


def _num(value: Any) -> int:
    if value is None:
        return 0
    if isinstance(value, (int, float)):
        return int(round(float(value)))
    s = str(value).strip().replace(",", "").replace("₹", "").replace("Rs.", "").replace("INR", "")
    match = re.search(r"-?\d+(?:\.\d+)?", s)
    if not match:
        return 0
    return int(round(float(match.group(0))))


def _find_money(text: str, labels: list[str]) -> int:
    for label in labels:
        pattern = rf"{re.escape(label)}\s*[:\-]?\s*{MONEY_RE}"
        match = re.search(pattern, text, flags=re.I)
        if match:
            return _num(match.group(1))
    return 0


def _find_text_after(text: str, labels: list[str], default: str | None = None) -> str | None:
    for label in labels:
        pattern = rf"{re.escape(label)}\s*[:\-]?\s*([^\n\r]+)"
        match = re.search(pattern, text, flags=re.I)
        if match:
            return match.group(1).strip()
    return default


def _extract_pdf_text(raw: bytes) -> str:
    with pdfplumber.open(io.BytesIO(raw)) as pdf:
        pages = []
        for page in pdf.pages:
            pages.append(page.extract_text(x_tolerance=1, y_tolerance=3) or "")
        return "\n".join(pages)


def extract_text(filename: str, raw: bytes, content_type: str | None = None) -> str:
    lower = filename.lower()
    if lower.endswith(".pdf") or content_type == "application/pdf":
        return _extract_pdf_text(raw)
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1", errors="ignore")


def base_payload(source_kind: str, text: str) -> dict[str, Any]:
    pan = None
    pan_match = PAN_RE.search(text.upper())
    if pan_match:
        pan = pan_match.group(1)
    name = _find_text_after(text, ["Employee Name", "Taxpayer Name", "Name of Employee", "Name"])
    ay = _find_text_after(text, ["Assessment Year", "AY"])
    fy = _find_text_after(text, ["Financial Year", "FY"])
    return {
        "source_kind": source_kind,
        "pan": pan,
        "name": name,
        "assessment_year": ay,
        "financial_year": fy,
        "employers": [],
        "totals": {
            "gross_salary": 0,
            "taxable_salary": 0,
            "tds": 0,
            "chapter_vi_a": 0,
            "interest_income": 0,
            "dividend_income": 0,
            "capital_gains": 0,
            "other_income": 0,
            "advance_tax": 0,
            "self_assessment_tax": 0,
        },
        "transactions": [],
    }


def parse_form16(filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    text = extract_text(filename, raw, content_type)
    normalized = text.replace("\u00a0", " ")
    data = base_payload("FORM16", normalized)
    tan_match = TAN_RE.search(normalized.upper())
    employer = {
        "name": _find_text_after(normalized, ["Employer Name", "Name and address of employer", "Employer"]),
        "tan": tan_match.group(1) if tan_match else _find_text_after(normalized, ["Employer TAN", "TAN of Deductor", "TAN"]),
        "regime": (_find_text_after(normalized, ["Tax Regime", "Regime"]) or "unknown").lower(),
        "gross_salary": _find_money(normalized, ["Gross Salary", "Salary as per provisions contained in section 17(1)", "Total Gross Salary"]),
        "taxable_salary": _find_money(normalized, ["Taxable Salary", "Income chargeable under the head Salaries", "Income Chargeable under Salaries"]),
        "tds": _find_money(normalized, ["Tax Deducted at Source", "TDS Deducted", "Total TDS", "Tax deducted"]),
        "standard_deduction": _find_money(normalized, ["Standard Deduction", "Deduction u/s 16(ia)"]),
        "professional_tax": _find_money(normalized, ["Professional Tax", "Tax on employment"]),
        "hra_exemption": _find_money(normalized, ["HRA Exemption", "House Rent Allowance", "10(13A)"]),
        "deductions_80c": _find_money(normalized, ["Section 80C", "80C"]),
        "deductions_80d": _find_money(normalized, ["Section 80D", "80D"]),
        "nps_employer": _find_money(normalized, ["80CCD(2)", "Employer NPS", "NPS Employer Contribution"]),
    }
    employer["chapter_vi_a"] = employer["deductions_80c"] + employer["deductions_80d"] + employer["nps_employer"]
    data["employers"].append(employer)
    data["totals"]["gross_salary"] = employer["gross_salary"]
    data["totals"]["taxable_salary"] = employer["taxable_salary"] or employer["gross_salary"]
    data["totals"]["tds"] = employer["tds"]
    data["totals"]["chapter_vi_a"] = employer["chapter_vi_a"]
    warnings = []
    if not data["pan"]:
        warnings.append("PAN not found in Form 16 text")
    if not employer["tds"]:
        warnings.append("TDS amount not found in Form 16 text")
    return ParseResult("FORM16", normalized, data, warnings)


def _parse_json(raw: bytes) -> Any:
    try:
        return json.loads(raw.decode("utf-8"))
    except Exception:
        return None


def _flatten_json_rows(obj: Any) -> list[dict[str, Any]]:
    if isinstance(obj, list):
        return [row for row in obj if isinstance(row, dict)]
    if isinstance(obj, dict):
        for key in ("transactions", "items", "rows", "ais", "data"):
            if isinstance(obj.get(key), list):
                return [row for row in obj[key] if isinstance(row, dict)]
        return [obj]
    return []


def _parse_csv_rows(raw: bytes) -> list[dict[str, str]]:
    text = raw.decode("utf-8", errors="ignore")
    reader = csv.DictReader(io.StringIO(text))
    return [dict(row) for row in reader]


def _row_get(row: dict[str, Any], names: list[str]) -> Any:
    lowered = {str(k).strip().lower(): v for k, v in row.items()}
    for name in names:
        if name.lower() in lowered:
            return lowered[name.lower()]
    for key, val in lowered.items():
        if any(name.lower() in key for name in names):
            return val
    return None


def parse_ais(filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    lower = filename.lower()
    rows: list[dict[str, Any]] = []
    text = ""
    json_obj = _parse_json(raw) if lower.endswith(".json") else None
    if json_obj is not None:
        rows = _flatten_json_rows(json_obj)
        text = json.dumps(json_obj, ensure_ascii=False, indent=2)
    elif lower.endswith(".csv"):
        rows = _parse_csv_rows(raw)
        text = raw.decode("utf-8", errors="ignore")
    else:
        text = extract_text(filename, raw, content_type)

    data = base_payload("AIS", text)

    if rows:
        for row in rows:
            category = str(_row_get(row, ["category", "information_category", "type", "description"]) or "").lower()
            source = str(_row_get(row, ["source", "information_source", "deductor", "employer"]) or "")
            amount = _num(_row_get(row, ["amount", "reported_value", "processed_value", "value", "income_amount"]))
            tds = _num(_row_get(row, ["tds", "tax_deducted", "tds_amount"]))
            tan = str(_row_get(row, ["tan", "deductor_tan"]) or "") or None
            data["transactions"].append({"category": category, "source": source, "amount": amount, "tds": tds, "tan": tan})
            if "salary" in category:
                data["totals"]["gross_salary"] += amount
                data["totals"]["tds"] += tds
                data["employers"].append({"name": source, "tan": tan, "gross_salary": amount, "tds": tds})
            elif "interest" in category:
                data["totals"]["interest_income"] += amount
                data["totals"]["other_income"] += amount
                data["totals"]["tds"] += tds
            elif "dividend" in category:
                data["totals"]["dividend_income"] += amount
                data["totals"]["other_income"] += amount
                data["totals"]["tds"] += tds
            elif "capital" in category or "112a" in category:
                data["totals"]["capital_gains"] += amount
            elif "advance" in category:
                data["totals"]["advance_tax"] += amount
            elif "self" in category and "tax" in category:
                data["totals"]["self_assessment_tax"] += amount
    else:
        data["totals"]["gross_salary"] = _find_money(text, ["Salary", "Salary Income", "Annexure II salary"])
        data["totals"]["tds"] = _find_money(text, ["TDS", "Tax Deducted"])
        data["totals"]["interest_income"] = _find_money(text, ["Interest", "Interest Income"])
        data["totals"]["dividend_income"] = _find_money(text, ["Dividend", "Dividend Income"])
        data["totals"]["capital_gains"] = _find_money(text, ["Capital Gains", "112A"])
        data["totals"]["other_income"] = data["totals"]["interest_income"] + data["totals"]["dividend_income"]

    warnings = [] if data["totals"]["gross_salary"] or data["transactions"] else ["Could not confidently identify AIS salary or transactions"]
    return ParseResult("AIS", text, data, warnings)


def parse_26as(filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    lower = filename.lower()
    rows: list[dict[str, Any]] = []
    text = ""
    if lower.endswith(".csv"):
        rows = _parse_csv_rows(raw)
        text = raw.decode("utf-8", errors="ignore")
    elif lower.endswith(".json"):
        obj = _parse_json(raw)
        rows = _flatten_json_rows(obj)
        text = json.dumps(obj, ensure_ascii=False, indent=2)
    else:
        text = extract_text(filename, raw, content_type)

    data = base_payload("FORM26AS", text)

    if rows:
        for row in rows:
            section = str(_row_get(row, ["section", "tds_section"]) or "").strip()
            deductor = str(_row_get(row, ["deductor", "deductor_name", "employer", "source"]) or "")
            tan = str(_row_get(row, ["tan", "deductor_tan"]) or "") or None
            amount_paid = _num(_row_get(row, ["amount_paid", "amount_paid_credited", "paid_credited", "amount", "income_amount"]))
            tax_deducted = _num(_row_get(row, ["tax_deducted", "tds", "tds_amount", "tax_deposited"]))
            data["transactions"].append({"section": section, "deductor": deductor, "tan": tan, "amount_paid": amount_paid, "tax_deducted": tax_deducted})
            if section == "192" or "salary" in deductor.lower():
                data["totals"]["gross_salary"] += amount_paid
                data["totals"]["tds"] += tax_deducted
                data["employers"].append({"name": deductor, "tan": tan, "gross_salary": amount_paid, "tds": tax_deducted})
    else:
        data["totals"]["gross_salary"] = _find_money(text, ["Amount Paid/Credited", "Salary", "Total Amount Paid"])
        data["totals"]["tds"] = _find_money(text, ["Tax Deducted", "Total TDS", "TDS"])
        tans = TAN_RE.findall(text.upper())
        for tan in tans:
            data["employers"].append({"name": None, "tan": tan, "gross_salary": 0, "tds": 0})

    warnings = [] if data["totals"]["tds"] or data["transactions"] else ["Could not confidently identify Form 26AS TDS entries"]
    return ParseResult("FORM26AS", text, data, warnings)


def parse_salary_slip(filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    text = extract_text(filename, raw, content_type)
    data = base_payload("SALARY_SLIP", text)
    data["totals"]["gross_salary"] = _find_money(text, ["Gross Pay", "Gross Salary", "Earnings"])
    data["totals"]["tds"] = _find_money(text, ["TDS", "Income Tax"])
    return ParseResult("SALARY_SLIP", text, data, [])


def parse_supporting(filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    text = extract_text(filename, raw, content_type)
    data = base_payload("SUPPORTING", text)
    keywords = []
    for key in ["80C", "80D", "HRA", "rent", "home loan", "NPS", "medical", "insurance", "ELSS", "PPF"]:
        if key.lower() in text.lower():
            keywords.append(key)
    data["keywords"] = keywords
    return ParseResult("SUPPORTING", text, data, [])


def parse_document(kind: str, filename: str, raw: bytes, content_type: str | None = None) -> ParseResult:
    kind = kind.upper()
    if kind == "FORM16":
        return parse_form16(filename, raw, content_type)
    if kind == "AIS":
        return parse_ais(filename, raw, content_type)
    if kind == "FORM26AS":
        return parse_26as(filename, raw, content_type)
    if kind == "SALARY_SLIP":
        return parse_salary_slip(filename, raw, content_type)
    return parse_supporting(filename, raw, content_type)
