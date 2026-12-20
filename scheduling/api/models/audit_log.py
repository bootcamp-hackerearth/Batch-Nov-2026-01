from datetime import datetime
from typing import Any

from sqlalchemy import CheckConstraint, Index, String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column
from sqlalchemy.sql import text

from scheduling.api.models.base import Base


class AuditLog(Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(
        mysql.BIGINT(unsigned=True),
        primary_key=True,
        autoincrement=True,
    )
    actor: Mapped[str] = mapped_column(String(255), nullable=False)
    action: Mapped[str] = mapped_column(String(20), nullable=False)
    entity: Mapped[str] = mapped_column(String(20), nullable=False)
    entity_id: Mapped[str] = mapped_column(mysql.CHAR(36), nullable=False)
    at: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(3)"),
    )
    detail: Mapped[dict[str, Any]] = mapped_column(mysql.JSON, nullable=False)

    __table_args__ = (
        CheckConstraint(
            "entity IN ('appointment', 'waitlist')",
            name="ck_audit_entity",
        ),
        CheckConstraint(
            "action IN ('book', 'cancel', 'reschedule', 'no_show', 'offer', 'accept')",
            name="ck_audit_action",
        ),
        Index("ix_audit_entity", "entity", "entity_id", "at"),
        Index("ix_audit_actor", "actor", "at"),
    )
