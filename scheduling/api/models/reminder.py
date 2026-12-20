from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.appointment import Appointment


class Reminder(Base):
    __tablename__ = "reminders"

    reminder_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    appt_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("appointments.appt_id"),
        nullable=False,
    )
    channel: Mapped[str] = mapped_column(String(10), nullable=False)
    scheduled_at: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
    )
    sent_at: Mapped[Optional[datetime]] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=True,
    )
    status: Mapped[str] = mapped_column(
        String(12),
        nullable=False,
        server_default="queued",
    )
    attempts: Mapped[int] = mapped_column(
        mysql.TINYINT(unsigned=True),
        nullable=False,
        server_default="0",
    )

    appointment: Mapped["Appointment"] = relationship(
        back_populates="reminders"
    )

    __table_args__ = (
        UniqueConstraint(
            "appt_id",
            "channel",
            "scheduled_at",
            name="uq_reminders_schedule",
        ),
        CheckConstraint(
            "channel IN ('sms', 'email')",
            name="ck_reminders_channel",
        ),
        CheckConstraint(
            "status IN ('queued', 'sent', 'delivered', 'failed')",
            name="ck_reminders_status",
        ),
        CheckConstraint("attempts <= 3", name="ck_reminders_attempts"),
        Index(
            "ix_reminders_due",
            "status",
            "scheduled_at",
        ),
    )
