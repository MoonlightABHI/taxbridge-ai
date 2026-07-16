from __future__ import annotations

import csv
import json
from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "sample_data"
OUT.mkdir(exist_ok=True)


def _write_pdf(path: Path, title: str, lines: list[str]) -> None:
    c = canvas.Canvas(str(path), pagesize=A4)
    width, height = A4
    y = height - 25 * mm
    c.setFont("Helvetica-Bold", 15)
    c.drawString(20 * mm, y, title)
    y -= 12 * mm
    c.setFont("Helvetica", 10)
    for line in lines:
        if y < 25 * mm:
            c.showPage()
            y = height - 25 * mm
            c.setFont("Helvetica", 10)
        c.drawString(20 * mm, y, line)
        y -= 6 * mm
    c.save()


def main() -> None:
    _write_pdf(
        OUT / "form16_current_employer.pdf",
        "Form 16 - Current Employer - Sample",
        [
            "Employee Name: Priya Sharma",
            "Employee PAN: ABCDE1234F",
            "Assessment Year: AY 2026-27",
            "Financial Year: FY 2025-26",
            "Employer Name: Acme India Private Limited",
            "Employer TAN: BLRA12345B",
            "Tax Regime: Old Regime",
            "Gross Salary: Rs 1200000",
            "Taxable Salary: Rs 1040000",
            "Standard Deduction: Rs 50000",
            "HRA Exemption: Rs 90000",
            "Section 80C: Rs 150000",
            "Section 80D: Rs 25000",
            "Employer NPS 80CCD(2): Rs 0",
            "Tax Deducted at Source: Rs 118000",
        ],
    )
    _write_pdf(
        OUT / "form16_previous_employer.pdf",
        "Form 16 - Previous Employer - Sample",
        [
            "Employee Name: Priya Sharma",
            "Employee PAN: ABCDE1234F",
            "Assessment Year: AY 2026-27",
            "Financial Year: FY 2025-26",
            "Employer Name: Beta Services LLP",
            "Employer TAN: MUMA54321C",
            "Tax Regime: Old Regime",
            "Gross Salary: Rs 350000",
            "Taxable Salary: Rs 310000",
            "Standard Deduction: Rs 0",
            "Section 80C: Rs 0",
            "Section 80D: Rs 0",
            "Tax Deducted at Source: Rs 21000",
        ],
    )
    ais = {
        "taxpayer": {"name": "Priya Sharma", "pan": "ABCDE1234F", "assessment_year": "AY 2026-27"},
        "transactions": [
            {"category": "Salary", "source": "Acme India Private Limited", "tan": "BLRA12345B", "amount": 1200000, "tds": 118000},
            {"category": "Salary", "source": "Beta Services LLP", "tan": "MUMA54321C", "amount": 350000, "tds": 21000},
            {"category": "Interest from savings bank", "source": "HDFC Bank", "amount": 18500, "tds": 0},
            {"category": "Dividend", "source": "NSDL/CDSL", "amount": 7200, "tds": 0},
            {"category": "Capital Gains u/s 112A", "source": "Broker", "amount": 145000, "tds": 0},
        ],
    }
    (OUT / "ais_sample.json").write_text(json.dumps(ais, indent=2), encoding="utf-8")

    with (OUT / "form26as_sample.csv").open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=["section", "deductor", "tan", "amount_paid", "tax_deducted"])
        writer.writeheader()
        writer.writerow({"section": "192", "deductor": "Acme India Private Limited", "tan": "BLRA12345B", "amount_paid": "1200000", "tax_deducted": "118000"})
        writer.writerow({"section": "192", "deductor": "Beta Services LLP", "tan": "MUMA54321C", "amount_paid": "350000", "tax_deducted": "18000"})

    (OUT / "supporting_documents.txt").write_text(
        "Client shared HRA rent receipts, 80C ELSS/PPF proof, 80D medical insurance premium receipt.\n",
        encoding="utf-8",
    )
    print(f"Generated sample files in {OUT}")


if __name__ == "__main__":
    main()
