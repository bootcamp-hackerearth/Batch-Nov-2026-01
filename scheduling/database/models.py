from sqlalchemy import (
    String,
    Integer,
    BigInteger,
    Boolean,
    Date,
    DateTime,
    Time,
    JSON,
    ForeignKey,
    text
)
from sqlalchemy.orm import Mapped, mapped_column

from scheduling.database.base import Base


# 1. Patient Model
class Patient(Base):

    __tablename__ = "patient"

    patient_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    mrn: Mapped[str | None] = mapped_column(String(50), unique=True)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    dob: Mapped[Date | None] = mapped_column(Date)
    mobile_e164: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(150))

    consent_sms: Mapped[bool | None] = mapped_column(
        Boolean, server_default=text("0")
    )

    consent_email: Mapped[bool | None] = mapped_column(
        Boolean, server_default=text("0")
    )

    no_show_count_12m: Mapped[int | None] = mapped_column(
        Integer, server_default=text("0")
    )


# 2. Provider Model
class Provider(Base):

    __tablename__ = "provider"

    provider_id: Mapped[str] = mapped_column(String(64), primary_key=True)
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    specialty: Mapped[str | None] = mapped_column(String(100))
    clinic_id: Mapped[str | None] = mapped_column(String(64))

    active: Mapped[bool | None] = mapped_column(
        Boolean, server_default=text("1")
    )


# 3. Schedule Template Model
class ScheduleTemplate(Base):

    __tablename__ = "schedule_template"

    template_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    provider_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("provider.provider_id")
    )

    weekday: Mapped[int | None] = mapped_column(Integer)
    start_time: Mapped[Time | None] = mapped_column(Time)
    end_time: Mapped[Time | None] = mapped_column(Time)
    slot_minutes: Mapped[int | None] = mapped_column(Integer)
    effective_from: Mapped[Date | None] = mapped_column(Date)
    effective_to: Mapped[Date | None] = mapped_column(Date)


# 4. Slot Model
class Slot(Base):

    __tablename__ = "slot"

    slot_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    provider_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("provider.provider_id")
    )

    start_at: Mapped[DateTime | None] = mapped_column(DateTime)
    end_at: Mapped[DateTime | None] = mapped_column(DateTime)

    status: Mapped[str | None] = mapped_column(
        String(30), server_default=text("'open'")
    )


# 5. Appointment Model
class Appointment(Base):

    __tablename__ = "appointment"

    appt_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    slot_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("slot.slot_id"), unique=True
    )

    patient_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("patient.patient_id")
    )

    type: Mapped[str | None] = mapped_column(String(30))
    status: Mapped[str | None] = mapped_column(String(30))
    channel: Mapped[str | None] = mapped_column(String(30))
    created_at: Mapped[DateTime | None] = mapped_column(DateTime)
    cancelled_reason: Mapped[str | None] = mapped_column(String(100))

    idempotency_key: Mapped[str | None] = mapped_column(
        String(255), unique=True
    )


# 6. Waitlist Entry Model
class WaitlistEntry(Base):

    __tablename__ = "waitlist_entry"

    entry_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    patient_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("patient.patient_id")
    )

    provider_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("provider.provider_id")
    )

    preferred_from: Mapped[DateTime | None] = mapped_column(DateTime)
    preferred_to: Mapped[DateTime | None] = mapped_column(DateTime)
    priority: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str | None] = mapped_column(String(30))
    offer_expires_at: Mapped[DateTime | None] = mapped_column(DateTime)

    created_at: Mapped[DateTime | None] = mapped_column(
        DateTime, server_default=text("CURRENT_TIMESTAMP(6)")
    )

    offered_slot_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("slot.slot_id")
    )


# 7. Reminder Model
class Reminder(Base):

    __tablename__ = "reminders"

    reminder_id: Mapped[str] = mapped_column(String(64), primary_key=True)

    appt_id: Mapped[str | None] = mapped_column(
        String(64), ForeignKey("appointment.appt_id")
    )

    channel: Mapped[str | None] = mapped_column(String(30))
    recipient_email: Mapped[str | None] = mapped_column(String(150))
    scheduled_at: Mapped[DateTime | None] = mapped_column(DateTime)
    appointment_at: Mapped[DateTime | None] = mapped_column(DateTime)
    sent_at: Mapped[DateTime | None] = mapped_column(DateTime)

    status: Mapped[str | None] = mapped_column(
        String(30), server_default=text("'queued'")
    )

    attempts: Mapped[int | None] = mapped_column(
        Integer, server_default=text("0")
    )

    claimed_at: Mapped[DateTime | None] = mapped_column(DateTime)


# 8. Audit Log Model
class AuditLog(Base):

    __tablename__ = "audit_log"

    id: Mapped[int] = mapped_column(
        BigInteger, primary_key=True, autoincrement=True
    )

    actor: Mapped[str | None] = mapped_column(String(100))
    action: Mapped[str | None] = mapped_column(String(100))
    entity: Mapped[str | None] = mapped_column(String(100))
    entity_id: Mapped[str | None] = mapped_column(String(64))
    at: Mapped[DateTime | None] = mapped_column(DateTime)
    detail: Mapped[dict | None] = mapped_column(JSON)