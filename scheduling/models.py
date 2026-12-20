
from datetime import datetime
from uuid import uuid4

from scheduling.extensions import db


# 1. PATIENT

class PatientModel(db.Model):
    __tablename__ = "patients"

    patient_id = db.Column(db.String(36), primary_key=True)
    mrn = db.Column(db.String(100), unique=True, nullable=True)
    full_name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    dob = db.Column(db.Date, nullable=False)
    mobile_e164 = db.Column(db.String(30))
    consent_sms = db.Column(db.Boolean, default=False, nullable=False)
    consent_email = db.Column(db.Boolean, default=False, nullable=False)
    no_show_count_12m = db.Column(db.Integer, default=0, nullable=False)
    password_hash = db.Column(db.String(255), nullable=True)


# 2. PROVIDER

class ProviderModel(db.Model):
    __tablename__ = "providers"

    provider_id = db.Column(db.String(64), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=True)
    password_hash = db.Column(db.String(255), nullable=True)
    specialty = db.Column(db.String(255), nullable=False)
    clinic_id = db.Column(db.String(64), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)


# 3. SCHEDULE TEMPLATE

class ScheduleTemplateModel(db.Model):
    __tablename__ = "schedule_templates"

    template_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    provider_id = db.Column(
        db.String(64),
        db.ForeignKey("providers.provider_id"),
        nullable=False
    )

    weekday = db.Column(db.Integer, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    slot_minutes = db.Column(db.Integer, default=15, nullable=False)
    clinic_id = db.Column(db.String(64), nullable=False)
    effective_from = db.Column(db.Date, nullable=False)
    effective_to = db.Column(db.Date, nullable=False)
    is_urgent = db.Column(db.Boolean, default=False, nullable=False)



# 4. SLOT

class SlotModel(db.Model):
    __tablename__ = "slots"

    slot_id = db.Column(
        db.String(64),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    provider_id = db.Column(
        db.String(64),
        db.ForeignKey("providers.provider_id"),
        nullable=False
    )

    template_id = db.Column(
        db.String(36),
        db.ForeignKey("schedule_templates.template_id", ondelete="SET NULL"),
        nullable=True
    )

    start_at = db.Column(db.DateTime, nullable=False)
    end_at = db.Column(db.DateTime, nullable=False)
    status = db.Column(db.String(32), default="open", nullable=False)

    __table_args__ = (
        db.UniqueConstraint(
            "provider_id",
            "start_at",
            name="uq_provider_slot_start"
        ),
    )




# 5. APPOINTMENT

class AppointmentModel(db.Model):
    __tablename__ = "appointments"

    appt_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    slot_id = db.Column(
    db.String(64),
    db.ForeignKey("slots.slot_id"),
    nullable=False
    )
    patient_id = db.Column(
        db.String(36),
        db.ForeignKey("patients.patient_id"),
        nullable=False
    )

    type = db.Column(db.String(30), nullable=False)
    status = db.Column(db.String(30), default="booked", nullable=False)
    channel = db.Column(db.String(30), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    cancelled_reason = db.Column(db.String(100))
    idempotency_key = db.Column(db.String(255), unique=True)


# 6. WAITLIST ENTRY

class WaitlistEntryModel(db.Model):
    __tablename__ = "waitlist_entries"

    entry_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    patient_id = db.Column(
        db.String(36),
        db.ForeignKey("patients.patient_id"),
        nullable=False
    )

    provider_id = db.Column(
        db.String(64),
        db.ForeignKey("providers.provider_id"),
        nullable=False
    )

    offered_slot_id = db.Column(
    db.String(64),
    db.ForeignKey("slots.slot_id"),
    nullable=True
)

    appointment_type = db.Column(db.String(30), nullable=False)
    channel = db.Column(db.String(30), nullable=False)
    preferred_from = db.Column(db.DateTime, nullable=False)
    preferred_to = db.Column(db.DateTime, nullable=False)
    priority = db.Column(db.Integer, nullable=False)
    status = db.Column(db.String(30), default="waiting", nullable=False)
    offer_expires_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


# 7. REMINDER

class ReminderModel(db.Model):
    __tablename__ = "reminders"

    reminder_id = db.Column(
        db.String(36),
        primary_key=True,
        default=lambda: str(uuid4())
    )

    appt_id = db.Column(
        db.String(36),
        db.ForeignKey("appointments.appt_id"),
        nullable=False
    )

    channel = db.Column(db.String(20), nullable=False)
    scheduled_at = db.Column(db.DateTime, nullable=False)
    sent_at = db.Column(db.DateTime)
    status = db.Column(db.String(30), default="queued", nullable=False)
    attempts = db.Column(db.Integer, default=0, nullable=False)


# 8. AUDIT LOG

class AuditLogModel(db.Model):
    __tablename__ = "audit_logs"

    id = db.Column(db.BigInteger, primary_key=True, autoincrement=True)
    actor = db.Column(db.String(100), nullable=False)
    action = db.Column(db.String(50), nullable=False)
    entity = db.Column(db.String(50), nullable=False)
    entity_id = db.Column(db.String(36), nullable=False)
    at = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    detail = db.Column(db.JSON)

# 9. ADMIN MODEL
class AdminModel(db.Model):
    __tablename__ = "admins"

    admin_id = db.Column(db.String(36), primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)