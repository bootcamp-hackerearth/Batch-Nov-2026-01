from __future__ import annotations

from datetime import datetime
from typing import TYPE_CHECKING, Optional

from sqlalchemy import (
    CheckConstraint,
    Computed,
    ForeignKey,
    Index,
    String,
    UniqueConstraint,
)
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import text

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.patient import Patient
    from scheduling.api.models.reminder import Reminder
    from scheduling.api.models.slot import Slot


class Appointment(Base):
    __tablename__ = "appointments"

    appt_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    slot_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("slots.slot_id"),
        nullable=False,
    )
    patient_id: Mapped[str] = mapped_column(
        mysql.CHAR(36),
        ForeignKey("patients.patient_id"),
        nullable=False,
    )
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        server_default="booked",
    )
    channel: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        mysql.DATETIME(fsp=3),
        nullable=False,
        server_default=text("CURRENT_TIMESTAMP(3)"),
    )
    cancelled_reason: Mapped[Optional[str]] = mapped_column(
        String(40),
        nullable=True,
    )
    idempotency_key: Mapped[Optional[str]] = mapped_column(
        String(128),
        nullable=True,
    )
    active_slot_id: Mapped[Optional[str]] = mapped_column(
        mysql.CHAR(36),
        Computed(
            "CASE WHEN status <> 'cancelled' THEN slot_id ELSE NULL END",
            persisted=True,
        ),
        nullable=True,
    )

    slot: Mapped["Slot"] = relationship(back_populates="appointments")
    patient: Mapped["Patient"] = relationship(back_populates="appointments")
    reminders: Mapped[list["Reminder"]] = relationship(
        back_populates="appointment"
    )

    __table_args__ = (
        UniqueConstraint("active_slot_id", name="uq_appointments_active_slot"),
        UniqueConstraint("idempotency_key", name="uq_appointments_idempotency"),
        CheckConstraint(
            "type IN ('new', 'follow_up', 'procedure')",
            name="ck_appointments_type",
        ),
        CheckConstraint(
            "status IN ('booked', 'checked_in', 'completed', 'no_show', 'cancelled')",
            name="ck_appointments_status",
        ),
        CheckConstraint(
            "channel IN ('portal', 'app', 'phone', 'walk_in')",
            name="ck_appointments_channel",
        ),
        CheckConstraint(
            "cancelled_reason IS NULL OR cancelled_reason IN "
            "('patient_request', 'provider_unavailable', 'clinical_change', 'other')",
            name="ck_appointments_cancel_reason",
        ),
        Index(
            "ix_appointments_patient",
            "patient_id",
            "created_at",
        ),
        Index("ix_appointments_status", "status"),
    )
