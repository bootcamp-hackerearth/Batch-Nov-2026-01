from __future__ import annotations

from datetime import date
from typing import TYPE_CHECKING, Optional

from sqlalchemy import CheckConstraint, ForeignKey, String, UniqueConstraint
from sqlalchemy.dialects import mysql
from sqlalchemy.orm import Mapped, mapped_column, relationship

from scheduling.api.models.base import Base

if TYPE_CHECKING:
    from scheduling.api.models.appointment import Appointment
    from scheduling.api.models.waitlist_entry import WaitlistEntry
    from scheduling.api.models.app_user import AppUser


class Patient(Base):
    __tablename__ = "patients"

    patient_id: Mapped[str] = mapped_column(mysql.CHAR(36), primary_key=True)
    user_id: Mapped[Optional[int]] = mapped_column(
        mysql.INTEGER(unsigned=True),
        ForeignKey("app_user.user_id", ondelete="SET NULL"),
        unique=True,
        nullable=True,
    )
    mrn: Mapped[Optional[str]] = mapped_column(String(64), nullable=True)
    full_name: Mapped[str] = mapped_column(String(200), nullable=False)
    dob: Mapped[date] = mapped_column(mysql.DATE, nullable=False)
    mobile_e164: Mapped[str] = mapped_column(String(16), nullable=False)
    email: Mapped[Optional[str]] = mapped_column(String(254), nullable=True)
    consent_sms: Mapped[bool] = mapped_column(
        mysql.BOOLEAN,
        nullable=False,
        server_default="0",
    )
    consent_email: Mapped[bool] = mapped_column(
        mysql.BOOLEAN,
        nullable=False,
        server_default="0",
    )
    no_show_count_12m: Mapped[int] = mapped_column(
        mysql.INTEGER,
        nullable=False,
        server_default="0",
    )

    appointments: Mapped[list["Appointment"]] = relationship(
        back_populates="patient"
    )
    waitlist_entries: Mapped[list["WaitlistEntry"]] = relationship(
        back_populates="patient"
    )
    user: Mapped[Optional["AppUser"]] = relationship(back_populates="patient")

    __table_args__ = (
        UniqueConstraint("mrn", name="uq_patients_mrn"),
        CheckConstraint(
            "no_show_count_12m >= 0",
            name="ck_patients_no_show_count",
        ),
    )
