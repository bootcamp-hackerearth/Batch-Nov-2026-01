from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, String, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.appointment import Appointment
    from scheduling.api.models.provider import Provider
    from scheduling.api.models.schedule_template import ScheduleTemplate
    from scheduling.api.models.waitlist_entry import WaitlistEntry


class Slot(Base):
    __tablename__ = "slots"

    slot_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    provider_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("providers.provider_id"),
        nullable=False,
    )
    template_id: Mapped[Optional[str]] = mapped_column(
        mysql.CHAR(36),
        ForeignKey(
            "schedule_templates.template_id",
            ondelete="SET NULL",
        ),
        nullable=True,
    )
    start_at: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
    )
    end_at: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
    )
    status: Mapped[str] = mapped_column(
        String(12),
        nullable=False,
        server_default="open",
    )

    provider: Mapped["Provider"] = relationship(back_populates="slots")
    template: Mapped[Optional["ScheduleTemplate"]] = relationship(
        back_populates="slots"
    )
    appointments: Mapped[list["Appointment"]] = relationship(
        back_populates="slot"
    )
    offered_waitlist_entries: Mapped[list["WaitlistEntry"]] = relationship(
        back_populates="offered_slot"
    )

    __table_args__ = (
        UniqueConstraint(
            "provider_id",
            "start_at",
            name="uq_slots_provider_start",
        ),
        CheckConstraint(
            "status IN ('open', 'booked', 'blocked', 'leave')",
            name="ck_slots_status",
        ),
        CheckConstraint("end_at > start_at", name="ck_slots_time_range"),
        Index(
            "ix_slots_search",
            "provider_id",
            "status",
            "start_at",
        ),
    )
