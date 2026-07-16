from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.core.auth import hash_password  # noqa: E402
from app.core.database import SessionLocal, init_db  # noqa: E402
from app.core.storage import save_bytes  # noqa: E402
from app.models.client import Client  # noqa: E402
from app.models.document import Document  # noqa: E402
from app.models.user import User  # noqa: E402
from app.services.mismatch_engine import persist_analysis  # noqa: E402
from app.services.parsers import parse_document  # noqa: E402

SAMPLES = ROOT / "sample_data"


def ensure_samples() -> None:
    if not (SAMPLES / "form16_current_employer.pdf").exists():
        import scripts.generate_sample_docs as gen
        gen.main()


def attach_doc(db, client: Client, kind: str, filename: str, content_type: str) -> None:
    raw = (SAMPLES / filename).read_bytes()
    saved = save_bytes(filename, raw, client.id, content_type)
    parsed = parse_document(kind, filename, raw, content_type)
    extracted = parsed.data
    extracted["warnings"] = parsed.warnings
    extracted["text_preview"] = parsed.text[:4000]
    db.add(Document(
        client_id=client.id,
        kind=kind,
        original_filename=saved["original_filename"],
        content_type=content_type,
        encrypted_path=saved["encrypted_path"],
        sha256=saved["sha256"],
        size_bytes=saved["size_bytes"],
        parse_status="parsed",
        extracted_json=extracted,
    ))


def main() -> None:
    ensure_samples()
    init_db()
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.email == "demo@taxbridge.ai").one_or_none()
        if not user:
            user = User(email="demo@taxbridge.ai", password_hash=hash_password("demo12345"), firm_name="TaxBridge Demo CA Firm", plan="starter")
            db.add(user)
            db.commit()
            db.refresh(user)
        client = db.query(Client).filter(Client.email == "priya@example.com", Client.firm_id == user.id).one_or_none()
        if not client:
            client = Client(firm_id=user.id, name="Priya Sharma", email="priya@example.com", pan="ABCDE1234F", assessment_year="AY 2026-27")
            db.add(client)
            db.commit()
            db.refresh(client)
        if not client.documents:
            attach_doc(db, client, "FORM16", "form16_current_employer.pdf", "application/pdf")
            attach_doc(db, client, "FORM16", "form16_previous_employer.pdf", "application/pdf")
            attach_doc(db, client, "AIS", "ais_sample.json", "application/json")
            attach_doc(db, client, "FORM26AS", "form26as_sample.csv", "text/csv")
            attach_doc(db, client, "SUPPORTING", "supporting_documents.txt", "text/plain")
            db.commit()
        persist_analysis(db, client)
        print("Seeded demo workspace")
        print("Login: demo@taxbridge.ai / demo12345")
        print(f"Client: http://127.0.0.1:8000/app/clients/{client.id}")
        print(f"Client upload link: http://127.0.0.1:8000/upload/{client.invite_token}")
    finally:
        db.close()


if __name__ == "__main__":
    main()
