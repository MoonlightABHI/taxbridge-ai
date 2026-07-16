from __future__ import annotations

from datetime import datetime, timezone
from uuid import uuid4

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Client(Base):
    __tablename__ = "clients"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    firm_id: Mapped[int] = mapped_column(ForeignKey("users.id"), index=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), nullable=False)
    pan: Mapped[str] = mapped_column(String(20), nullable=True)
    assessment_year: Mapped[str] = mapped_column(String(20), nullable=False, default="AY 2026-27")
    status: Mapped[str] = mapped_column(String(80), nullable=False, default="Documents Pending")
    readiness_score: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    invite_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, default=lambda: uuid4().hex)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    firm = relationship("User", back_populates="clients")
    documents = relationship("Document", back_populates="client", cascade="all, delete-orphan")
    findings = relationship("Finding", back_populates="client", cascade="all, delete-orphan")
    checklist_items = relationship("ChecklistItem", back_populates="client", cascade="all, delete-orphan")
