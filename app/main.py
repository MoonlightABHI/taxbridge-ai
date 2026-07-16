from __future__ import annotations

import json
from typing import Annotated

from fastapi import Depends, FastAPI, File, Form, HTTPException, Request, UploadFile, status
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.auth import create_session_token, hash_password, require_user, verify_password
from app.core.config import settings
from app.core.database import get_db, init_db
from app.core.storage import delete_encrypted_file, read_encrypted_file, save_upload
from app.models.audit import AuditLog
from app.models.client import Client
from app.models.document import Document
from app.models.finding import ChecklistItem, Finding
from app.models.user import User
from app.services.audit import log_event
from app.services.mismatch_engine import analyze_documents, persist_analysis
from app.services.parsers import parse_document
from app.services.report_generator import build_client_report_pdf

app = FastAPI(title="TaxBridge AI", version="0.1.0")
templates = Jinja2Templates(directory="app/templates")
app.mount("/static", StaticFiles(directory="app/static"), name="static")


@app.on_event("startup")
def on_startup() -> None:
    init_db()
    settings.data_dir.mkdir(parents=True, exist_ok=True)


def redirect(path: str) -> RedirectResponse:
    return RedirectResponse(path, status_code=status.HTTP_303_SEE_OTHER)


def get_client_for_user(db: Session, user: User, client_id: int) -> Client:
    client = db.get(Client, client_id)
    if client is None or client.firm_id != user.id:
        raise HTTPException(status_code=404, detail="Client not found")
    return client


def template(request: Request, name: str, context: dict) -> HTMLResponse:
    context.setdefault("settings", settings)
    return templates.TemplateResponse(request, name, context)


@app.get("/", response_class=HTMLResponse)
def landing(request: Request):
    return template(request, "landing.html", {})


@app.get("/health")
def health():
    return {"ok": True, "app": settings.app_name}


@app.get("/register", response_class=HTMLResponse)
def register_page(request: Request):
    return template(request, "register.html", {"error": None})


@app.post("/register")
def register(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    firm_name: Annotated[str, Form()],
    db: Session = Depends(get_db),
):
    existing = db.scalar(select(User).where(func.lower(User.email) == email.lower()))
    if existing:
        return template(request, "register.html", {"error": "An account already exists for this email."})
    try:
        user = User(email=email.lower().strip(), password_hash=hash_password(password), firm_name=firm_name.strip() or "CA Firm")
    except ValueError as exc:
        return template(request, "register.html", {"error": str(exc)})
    db.add(user)
    db.commit()
    db.refresh(user)
    log_event(db, actor_user_id=user.id, client_id=None, action="user_registered", details=user.email, ip_address=request.client.host if request.client else None)
    response = redirect("/app")
    response.set_cookie(settings.session_cookie_name, create_session_token(user.id), httponly=True, samesite="lax", max_age=settings.session_max_age_seconds)
    return response


@app.get("/login", response_class=HTMLResponse)
def login_page(request: Request):
    return template(request, "login.html", {"error": None})


@app.post("/login")
def login(
    request: Request,
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    db: Session = Depends(get_db),
):
    user = db.scalar(select(User).where(func.lower(User.email) == email.lower().strip()))
    if not user or not verify_password(password, user.password_hash):
        return template(request, "login.html", {"error": "Invalid email or password."})
    log_event(db, actor_user_id=user.id, client_id=None, action="user_login", details=user.email, ip_address=request.client.host if request.client else None)
    response = redirect("/app")
    response.set_cookie(settings.session_cookie_name, create_session_token(user.id), httponly=True, samesite="lax", max_age=settings.session_max_age_seconds)
    return response


@app.post("/logout")
def logout():
    response = redirect("/")
    response.delete_cookie(settings.session_cookie_name)
    return response


@app.get("/app", response_class=HTMLResponse)
def dashboard(request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)):
    clients = db.scalars(select(Client).where(Client.firm_id == user.id).order_by(Client.updated_at.desc())).all()
    counts = {
        "total": len(clients),
        "ready": sum(1 for c in clients if c.status in {"Ready to File", "Ready for CA Review"}),
        "needs": sum(1 for c in clients if c.status in {"Mismatch Found", "Needs Client Clarification"}),
        "pending": sum(1 for c in clients if c.status == "Documents Pending"),
    }
    return template(request, "dashboard.html", {"user": user, "clients": clients, "counts": counts})


@app.post("/app/clients")
def create_client(
    request: Request,
    name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    pan: Annotated[str, Form()] = "",
    assessment_year: Annotated[str, Form()] = "AY 2026-27",
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    client = Client(firm_id=user.id, name=name.strip(), email=email.strip(), pan=pan.strip().upper() or None, assessment_year=assessment_year.strip() or "AY 2026-27")
    db.add(client)
    db.commit()
    db.refresh(client)
    log_event(db, actor_user_id=user.id, client_id=client.id, action="client_created", details=client.email, ip_address=request.client.host if request.client else None)
    return redirect(f"/app/clients/{client.id}")


@app.get("/app/clients/{client_id}", response_class=HTMLResponse)
def client_detail(request: Request, client_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    client = get_client_for_user(db, user, client_id)
    analysis = analyze_documents(list(client.documents), client_pan=client.pan)
    return template(request, "client_detail.html", {"user": user, "client": client, "analysis": analysis, "upload_url": f"/upload/{client.invite_token}"})


@app.post("/app/clients/{client_id}/documents")
async def upload_documents(
    request: Request,
    client_id: int,
    kind: Annotated[str, Form()],
    files: Annotated[list[UploadFile], File()],
    db: Session = Depends(get_db),
    user: User = Depends(require_user),
):
    client = get_client_for_user(db, user, client_id)
    await _handle_uploads(db, client, kind, files, actor_user_id=user.id, ip_address=request.client.host if request.client else None)
    return redirect(f"/app/clients/{client.id}")


@app.post("/app/clients/{client_id}/analyze")
def analyze_client(request: Request, client_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    client = get_client_for_user(db, user, client_id)
    persist_analysis(db, client)
    log_event(db, actor_user_id=user.id, client_id=client.id, action="analysis_run", details=client.status, ip_address=request.client.host if request.client else None)
    return redirect(f"/app/clients/{client.id}")


@app.post("/app/checklist/{item_id}/toggle")
def toggle_checklist(request: Request, item_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    item = db.get(ChecklistItem, item_id)
    if item is None:
        raise HTTPException(status_code=404)
    client = get_client_for_user(db, user, item.client_id)
    item.status = "closed" if item.status == "open" else "open"
    db.commit()
    log_event(db, actor_user_id=user.id, client_id=client.id, action="checklist_toggled", details=item.title, ip_address=request.client.host if request.client else None)
    return redirect(f"/app/clients/{client.id}")


@app.post("/app/documents/{document_id}/delete")
def delete_document(request: Request, document_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404)
    client = get_client_for_user(db, user, document.client_id)
    delete_encrypted_file(document.encrypted_path)
    db.delete(document)
    db.commit()
    log_event(db, actor_user_id=user.id, client_id=client.id, action="document_deleted", details=document.original_filename, ip_address=request.client.host if request.client else None)
    return redirect(f"/app/clients/{client.id}")


@app.get("/app/documents/{document_id}/download")
def download_document(document_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    document = db.get(Document, document_id)
    if document is None:
        raise HTTPException(status_code=404)
    get_client_for_user(db, user, document.client_id)
    raw = read_encrypted_file(document.encrypted_path)
    return Response(content=raw, media_type=document.content_type or "application/octet-stream", headers={"Content-Disposition": f'attachment; filename="{document.original_filename}"'})


@app.get("/app/clients/{client_id}/report.pdf")
def client_report_pdf(request: Request, client_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    client = get_client_for_user(db, user, client_id)
    if not client.findings and client.documents:
        persist_analysis(db, client)
        db.refresh(client)
    pdf = build_client_report_pdf(client)
    log_event(db, actor_user_id=user.id, client_id=client.id, action="report_generated", details="pdf", ip_address=request.client.host if request.client else None)
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'attachment; filename="taxbridge-readiness-{client.id}.pdf"'})


@app.get("/app/settings", response_class=HTMLResponse)
def settings_page(request: Request, db: Session = Depends(get_db), user: User = Depends(require_user)):
    audit_logs = db.scalars(select(AuditLog).where(AuditLog.actor_user_id == user.id).order_by(AuditLog.created_at.desc()).limit(20)).all()
    return template(request, "settings.html", {"user": user, "audit_logs": audit_logs})


@app.get("/upload/{token}", response_class=HTMLResponse)
def client_upload_page(request: Request, token: str, db: Session = Depends(get_db)):
    client = db.scalar(select(Client).where(Client.invite_token == token))
    if not client:
        raise HTTPException(status_code=404, detail="Upload link not found")
    return template(request, "upload_portal.html", {"client": client, "success": False, "error": None})


@app.post("/upload/{token}", response_class=HTMLResponse)
async def client_upload_submit(
    request: Request,
    token: str,
    kind: Annotated[str, Form()],
    files: Annotated[list[UploadFile], File()],
    db: Session = Depends(get_db),
):
    client = db.scalar(select(Client).where(Client.invite_token == token))
    if not client:
        raise HTTPException(status_code=404, detail="Upload link not found")
    try:
        await _handle_uploads(db, client, kind, files, actor_user_id=None, ip_address=request.client.host if request.client else None)
        return template(request, "upload_portal.html", {"client": client, "success": True, "error": None})
    except ValueError as exc:
        return template(request, "upload_portal.html", {"client": client, "success": False, "error": str(exc)})


async def _handle_uploads(db: Session, client: Client, kind: str, files: list[UploadFile], actor_user_id: int | None, ip_address: str | None) -> None:
    if not files:
        raise ValueError("No files were selected.")
    for upload in files:
        if not upload.filename:
            continue
        saved = await save_upload(upload, client.id)
        extracted = {}
        parse_status = "parsed"
        parse_error = None
        try:
            parsed = parse_document(kind, saved["original_filename"], saved["raw_bytes"], saved["content_type"])
            extracted = parsed.data
            extracted["warnings"] = parsed.warnings
            extracted["text_preview"] = parsed.text[:4000]
        except Exception as exc:  # parser must never block intake
            parse_status = "needs_review"
            parse_error = str(exc)
            extracted = {"source_kind": kind, "warnings": [str(exc)]}
        doc = Document(
            client_id=client.id,
            kind=kind.upper(),
            original_filename=saved["original_filename"],
            content_type=saved["content_type"],
            encrypted_path=saved["encrypted_path"],
            sha256=saved["sha256"],
            size_bytes=saved["size_bytes"],
            parse_status=parse_status,
            parse_error=parse_error,
            extracted_json=extracted,
        )
        db.add(doc)
    client.status = "Parsing Complete"
    db.commit()
    log_event(db, actor_user_id=actor_user_id, client_id=client.id, action="documents_uploaded", details=f"{kind}: {len(files)} file(s)", ip_address=ip_address)


@app.get("/api/clients/{client_id}/analysis")
def api_client_analysis(client_id: int, db: Session = Depends(get_db), user: User = Depends(require_user)):
    client = get_client_for_user(db, user, client_id)
    result = analyze_documents(list(client.documents), client_pan=client.pan)
    return JSONResponse({
        "client": {"id": client.id, "name": client.name, "pan": client.pan, "status": client.status, "readiness_score": client.readiness_score},
        "computed_status": result.status,
        "computed_readiness_score": result.readiness_score,
        "summary": result.summary,
        "findings": [f.__dict__ for f in result.findings],
        "checklist": [c.__dict__ for c in result.checklist],
    })


@app.get("/api/clients")
def api_clients(db: Session = Depends(get_db), user: User = Depends(require_user)):
    clients = db.scalars(select(Client).where(Client.firm_id == user.id).order_by(Client.updated_at.desc())).all()
    return [{"id": c.id, "name": c.name, "email": c.email, "pan": c.pan, "status": c.status, "readiness_score": c.readiness_score} for c in clients]
