from __future__ import annotations

from sqlalchemy.orm import Session

from app.models.audit import AuditLog


def log_event(db: Session, *, actor_user_id: int | None, client_id: int | None, action: str, details: str | None = None, ip_address: str | None = None) -> None:
    db.add(AuditLog(actor_user_id=actor_user_id, client_id=client_id, action=action, details=details, ip_address=ip_address))
    db.commit()
