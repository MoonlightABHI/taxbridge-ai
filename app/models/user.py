from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import DateTime, Integer, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    firm_name: Mapped[str] = mapped_column(String(255), nullable=False, default="Solo CA Firm")
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="firm_admin")
    plan: Mapped[str] = mapped_column(String(50), nullable=False, default="starter")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    clients = relationship("Client", back_populates="firm", cascade="all, delete-orphan")
