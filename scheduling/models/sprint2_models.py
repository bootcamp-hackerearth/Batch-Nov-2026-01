
from sqlalchemy import (
    Column, String, Date, DateTime, Time, Integer,
    Boolean, BigInteger, ForeignKey
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.sql import func

Base = declarative_base()


# 1. Patients
class Patient(Base):
    __tablename__ = "patients"

    patient_id = Column(String(36), primary_key=True)
    full_name = Column(String(100), nullable=False)
    dob = Column(Date)
    mobile = Column(String(20))
    email = Column(String(120))


# 2. Providers
class Provider(Base):
    __tablename__ = "providers"

    provider_id = Column(String(36), primary_key=True)
    name = Column(String(100), nullable=False)
    speciality = Column(String(100))
    clinic_id = Column(String(36))
    active = Column(Boolean, default=True)


# 3. Schedule Templates
class ScheduleTemplate(Base):
    __tablename__ = "schedule_templates"

    template_id = Column(String(36), primary_key=True)

    provider_id = Column(
        String(36),
        ForeignKey("providers.provider_id"),
        nullable=False
    )

    weekday = Column(Integer, nullable=False)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    slot_minutes = Column(Integer, default=30)


# 4. Slots
class Slot(Base):
    __tablename__ = "slots"

    slot_id = Column(String(36), primary_key=True)

    provider_id = Column(
        String(36),
        ForeignKey("providers.provider_id"),
        nullable=False
    )

    start_at = Column(DateTime, nullable=False)
    end_at = Column(DateTime, nullable=False)
    status = Column(String(20), default="open", nullable=False)


# 5. Appointments
class Appointment(Base):
    __tablename__ = "appointments"

    appt_id = Column(String(36), primary_key=True)

    patient_id = Column(
        String(36),
        ForeignKey("patients.patient_id"),
        nullable=False
    )

    slot_id = Column(
        String(36),
        ForeignKey("slots.slot_id"),
        nullable=False
    )

    type = Column(String(30), nullable=False)
    status = Column(String(20), default="booked")
    channel = Column(String(20), nullable=False)

    # Latest action information
    actor_type = Column(String(20))
    action_reason = Column(String(255))

    created_at = Column(
        DateTime,
        server_default=func.now()
    )

    cancelled_reason = Column(String(255))
    cancelled_at = Column(DateTime)

    updated_at = Column(
        DateTime,
        server_default=func.now(),
        onupdate=func.now()
    )


# 6. Waitlist Entries
class WaitlistEntry(Base):
    __tablename__ = "waitlist_entries"

    entry_id = Column(String(36), primary_key=True)

    patient_id = Column(
        String(36),
        ForeignKey("patients.patient_id"),
        nullable=False
    )

    provider_id = Column(
        String(36),
        ForeignKey("providers.provider_id"),
        nullable=False
    )

    preferred_date = Column(Date)
    status = Column(String(20), default="waiting")


# 7. Reminders
class Reminder(Base):
    __tablename__ = "reminders"

    reminder_id = Column(String(36), primary_key=True)

    appt_id = Column(
        String(36),
        ForeignKey("appointments.appt_id"),
        nullable=False
    )

    channel = Column(String(20), nullable=False)
    scheduled_at = Column(DateTime, nullable=False)
    status = Column(String(20), default="queued")


# 8. Audit Logs
class AuditLog(Base):
    __tablename__ = "audit_logs"

    audit_id = Column(
        BigInteger,
        primary_key=True,
        autoincrement=True
    )

    appt_id = Column(
        String(36),
        ForeignKey("appointments.appt_id"),
        nullable=False
    )

    action = Column(String(30), nullable=False)
    old_slot_id = Column(String(36))
    new_slot_id = Column(String(36))

    # Who performed the action
    actor_type = Column(String(20))

    # Why the action was performed
    reason = Column(String(255))

    created_at = Column(
        DateTime,
        server_default=func.now()
    )
