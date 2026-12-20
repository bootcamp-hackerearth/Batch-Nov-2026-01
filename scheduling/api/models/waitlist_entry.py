from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, Index, String
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.patient import Patient
    from scheduling.api.models.provider import Provider
    from scheduling.api.models.slot import Slot


class WaitlistEntry(Base):
    __tablename__ = "waitlist_entries"

    entry_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    patient_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("patients.patient_id"),
        nullable=False,
    )
    provider_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("providers.provider_id"),
        nullable=False,
    )
    preferred_from: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
    )
    preferred_to: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
    )
    priority: Mapped[int] = mapped_column(
        mysql.TINYINT(unsigned=True),
        nullable=False,
        server_default="2",
    )
    status: Mapped[str] = mapped_column(
        String(12),
        nullable=False,
        server_default="waiting",
    )
    offer_expires_at: Mapped[Optional[datetime]] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=True,
    )
    offered_slot_id: Mapped[Optional[str]] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("slots.slot_id"),
        nullable=True,
    )

    patient: Mapped["Patient"] = relationship(back_populates="waitlist_entries")
    provider: Mapped["Provider"] = relationship(
        back_populates="waitlist_entries"
    )
    offered_slot: Mapped[Optional["Slot"]] = relationship(
        back_populates="offered_waitlist_entries"
    )

    __table_args__ = (
        CheckConstraint("priority IN (1, 2)", name="ck_waitlist_priority"),
        CheckConstraint(
            "status IN ('waiting', 'offered', 'booked', 'removed')",
            name="ck_waitlist_status",
        ),
        CheckConstraint(
            "preferred_to > preferred_from",
            name="ck_waitlist_window",
        ),
        CheckConstraint(
            "(status = 'offered' AND offer_expires_at IS NOT NULL "
            "AND offered_slot_id IS NOT NULL) "
            "OR (status <> 'offered' AND offer_expires_at IS NULL "
            "AND offered_slot_id IS NULL)",
            name="ck_waitlist_offer_fields",
        ),
        Index(
            "ix_waitlist_matching",
            "provider_id",
            "status",
            "priority",
            "preferred_from",
        ),
        Index(
            "ix_waitlist_patient",
            "patient_id",
            "status",
        ),
    )
