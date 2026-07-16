from __future__ import annotations

from datetime import datetime
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.models.client import Client


DISCLAIMER = (
    "This report is a filing-readiness and reconciliation aid generated from uploaded documents. "
    "It is not legal, tax, audit, or statutory advice and is not a substitute for review by a qualified Chartered Accountant. "
    "TaxBridge AI does not file ITRs, submit AIS feedback, access the Income Tax portal, or act as an ERI in this MVP."
)


def _money(value: int | None) -> str:
    if value is None:
        return "-"
    return f"Rs {int(value):,}"


def build_client_report_pdf(client: Client) -> bytes:
    buffer = BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=14 * mm,
        bottomMargin=14 * mm,
        title=f"TaxBridge AI Readiness Report - {client.name}",
    )
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Small", parent=styles["BodyText"], fontSize=8, leading=10))
    styles.add(ParagraphStyle(name="Muted", parent=styles["BodyText"], textColor=colors.HexColor("#4b5563"), fontSize=9, leading=11))
    story = []

    story.append(Paragraph("TaxBridge AI - Filing Readiness Report", styles["Title"]))
    story.append(Paragraph(f"Client: <b>{client.name}</b> | PAN: <b>{client.pan or 'Not captured'}</b> | {client.assessment_year}", styles["BodyText"]))
    story.append(Paragraph(f"Status: <b>{client.status}</b> | Readiness Score: <b>{client.readiness_score}/100</b>", styles["BodyText"]))
    story.append(Paragraph(f"Generated: {datetime.now().strftime('%d-%b-%Y %H:%M')}", styles["Muted"]))
    story.append(Spacer(1, 6 * mm))

    doc_rows = [["Document", "Kind", "Parse status", "Uploaded"]]
    for d in client.documents:
        doc_rows.append([d.original_filename, d.kind, d.parse_status, d.created_at.strftime("%d-%b-%Y")])
    if len(doc_rows) == 1:
        doc_rows.append(["No documents uploaded", "-", "-", "-"])
    table = Table(doc_rows, colWidths=[72 * mm, 28 * mm, 30 * mm, 32 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#eef2ff")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.HexColor("#111827")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(Paragraph("Uploaded Documents", styles["Heading2"]))
    story.append(table)
    story.append(Spacer(1, 6 * mm))

    finding_rows = [["Severity", "Finding", "Suggested action"]]
    for f in client.findings:
        finding_rows.append([
            f.severity.upper(),
            Paragraph(f"<b>{f.title}</b><br/>{f.description}", styles["Small"]),
            Paragraph(f.suggested_action, styles["Small"]),
        ])
    if len(finding_rows) == 1:
        finding_rows.append(["OK", "No mismatch findings generated", "Proceed to CA review."])
    ftable = Table(finding_rows, colWidths=[24 * mm, 70 * mm, 70 * mm])
    ftable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#fef3c7")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(Paragraph("Mismatch and Risk Findings", styles["Heading2"]))
    story.append(ftable)
    story.append(Spacer(1, 6 * mm))

    checklist_rows = [["Status", "Client checklist item", "Requested document"]]
    for c in client.checklist_items:
        checklist_rows.append([c.status, Paragraph(f"<b>{c.title}</b><br/>{c.reason}", styles["Small"]), Paragraph(c.requested_document or "-", styles["Small"])])
    if len(checklist_rows) == 1:
        checklist_rows.append(["closed", Paragraph("No open checklist items", styles["Small"]), Paragraph("-", styles["Small"])])
    ctable = Table(checklist_rows, colWidths=[24 * mm, 86 * mm, 54 * mm])
    ctable.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#dcfce7")),
        ("GRID", (0, 0), (-1, -1), 0.25, colors.HexColor("#d1d5db")),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))
    story.append(Paragraph("Client Clarification Checklist", styles["Heading2"]))
    story.append(ctable)
    story.append(Spacer(1, 6 * mm))

    story.append(Paragraph("Compliance Disclaimer", styles["Heading2"]))
    story.append(Paragraph(DISCLAIMER, styles["Small"]))

    doc.build(story)
    return buffer.getvalue()
