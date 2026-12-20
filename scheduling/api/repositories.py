from sqlalchemy import text
from uuid import uuid4

from scheduling.api.database import get_engine


def authenticate_user(email):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT user_id, email, password_hash, role
                FROM app_user
                WHERE email = :email
                """
            ),
            {"email": email},
        ).mappings().one_or_none()
    return dict(row) if row else None


def get_patient_for_user(user_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT patient_id, user_id, mrn, full_name, dob,
                       mobile_e164, email, consent_sms, consent_email,
                       no_show_count_12m
                FROM patients
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        ).mappings().one_or_none()
    return dict(row) if row else None


def get_provider_for_user(user_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT provider_id, user_id, clinic_id, name, specialty, active
                FROM providers
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        ).mappings().one_or_none()
    return dict(row) if row else None


def list_providers():
    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT pr.provider_id, pr.clinic_id,
                       pr.name, pr.specialty, pr.active
                FROM providers pr
                WHERE pr.active = 1
                ORDER BY pr.name
                """
            )
        ).mappings().all()
    return [dict(row) for row in rows]


def list_slots(provider_id=None, start_from=None, end_to=None):
    predicates = ["s.status = 'open'", "pr.active = 1"]
    parameters = {}

    if provider_id:
        predicates.append("s.provider_id = :provider_id")
        parameters["provider_id"] = provider_id
    if start_from:
        predicates.append("s.start_at >= :start_from")
        parameters["start_from"] = start_from
    if end_to:
        predicates.append("s.start_at < :end_to")
        parameters["end_to"] = end_to

    query = text(
        f"""
        SELECT s.slot_id, s.provider_id, pr.name AS provider_name,
               pr.specialty, pr.clinic_id,
               s.start_at, s.end_at, s.status
        FROM slots s
        JOIN providers pr ON pr.provider_id = s.provider_id
        WHERE {' AND '.join(predicates)}
        ORDER BY s.start_at, pr.name
        """
    )
    with get_engine().connect() as connection:
        rows = connection.execute(query, parameters).mappings().all()
    return [dict(row) for row in rows]


def get_slot(slot_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT s.slot_id, s.provider_id, pr.name AS provider_name,
                       pr.specialty, pr.clinic_id,
                       s.start_at, s.end_at, s.status
                FROM slots s
                JOIN providers pr ON pr.provider_id = s.provider_id
                WHERE s.slot_id = :slot_id
                """
            ),
            {"slot_id": slot_id},
        ).mappings().one_or_none()
    return dict(row) if row else None


def book_appointment(
    slot_id,
    patient_id,
    appointment_type,
    channel,
    idempotency_key,
    actor_id,
):
    with get_engine().begin() as connection:
        existing = connection.execute(
            text(
                """
                SELECT appt_id
                FROM appointments
                WHERE idempotency_key = :idempotency_key
                """
            ),
            {"idempotency_key": idempotency_key},
        ).scalar_one_or_none()
        if existing is not None:
            appointment_id = existing
        else:
            slot = connection.execute(
                text(
                    """
                    SELECT slot_id, provider_id, start_at, end_at, status
                    FROM slots
                    WHERE slot_id = :slot_id
                    FOR UPDATE
                    """
                ),
                {"slot_id": slot_id},
            ).mappings().one_or_none()
            if slot is None:
                raise ValueError("Slot not found")
            if slot["status"] != "open":
                raise ValueError("Slot is not available")

            appointment_id = str(uuid4())
            connection.execute(
                text(
                    """
                    INSERT INTO appointments (
                        appt_id, slot_id, patient_id, type,
                        status, channel, idempotency_key
                    )
                    VALUES (
                        :appointment_id, :slot_id, :patient_id, :appointment_type,
                        'booked', :channel, :idempotency_key
                    )
                    """
                ),
                {
                    "appointment_id": appointment_id,
                    "slot_id": slot_id,
                    "patient_id": patient_id,
                    "appointment_type": appointment_type,
                    "channel": channel,
                    "idempotency_key": idempotency_key,
                },
            )
            connection.execute(
                text(
                    """
                    UPDATE slots
                    SET status = 'booked'
                    WHERE slot_id = :slot_id
                    """
                ),
                {"slot_id": slot_id},
            )
    return get_appointment(appointment_id)


def cancel_appointment(appointment_id, reason, actor_id):
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                UPDATE appointments
                SET status = 'cancelled', cancelled_reason = :reason
                WHERE appt_id = :appointment_id
                  AND status = 'booked'
                """
            ),
            {
                "appointment_id": appointment_id,
                "reason": reason,
            },
        )
        connection.execute(
            text(
                """
                UPDATE slots s
                JOIN appointments a ON a.slot_id = s.slot_id
                SET s.status = 'open'
                WHERE a.appt_id = :appointment_id
                  AND a.status = 'cancelled'
                """
            ),
            {"appointment_id": appointment_id},
        )
    return get_appointment(appointment_id)


def reschedule_appointment(
    appointment_id,
    new_slot_id,
    idempotency_key,
    actor_id,
):
    with get_engine().begin() as connection:
        old = connection.execute(
            text(
                """
                SELECT appt_id, slot_id, patient_id, type, channel, status
                FROM appointments
                WHERE appt_id = :appointment_id
                FOR UPDATE
                """
            ),
            {"appointment_id": appointment_id},
        ).mappings().one_or_none()
        if old is None or old["status"] != "booked":
            raise ValueError("Only booked appointments can be rescheduled")

        connection.execute(
            text(
                """
                UPDATE appointments
                SET status = 'cancelled',
                    cancelled_reason = 'provider_unavailable'
                WHERE appt_id = :appointment_id
                """
            ),
            {"appointment_id": appointment_id},
        )
        connection.execute(
            text(
                """
                UPDATE slots
                SET status = 'open'
                WHERE slot_id = :slot_id
                """
            ),
            {"slot_id": old["slot_id"]},
        )

        existing = connection.execute(
            text(
                """
                SELECT appt_id
                FROM appointments
                WHERE idempotency_key = :idempotency_key
                """
            ),
            {"idempotency_key": idempotency_key},
        ).scalar_one_or_none()
        if existing is not None:
            new_appointment_id = existing
        else:
            new_slot = connection.execute(
                text(
                    """
                    SELECT slot_id, status
                    FROM slots
                    WHERE slot_id = :slot_id
                    FOR UPDATE
                    """
                ),
                {"slot_id": new_slot_id},
            ).mappings().one_or_none()
            if new_slot is None:
                raise ValueError("New slot not found")
            if new_slot["status"] != "open":
                raise ValueError("Slot is not available")

            new_appointment_id = str(uuid4())
            connection.execute(
                text(
                    """
                    INSERT INTO appointments (
                        appt_id, slot_id, patient_id, type,
                        status, channel, idempotency_key
                    )
                    VALUES (
                        :appointment_id, :slot_id, :patient_id, :appointment_type,
                        'booked', :channel, :idempotency_key
                    )
                    """
                ),
                {
                    "appointment_id": new_appointment_id,
                    "slot_id": new_slot_id,
                    "patient_id": old["patient_id"],
                    "appointment_type": old["type"],
                    "channel": old["channel"],
                    "idempotency_key": idempotency_key,
                },
            )
            connection.execute(
                text(
                    """
                    UPDATE slots
                    SET status = 'booked'
                    WHERE slot_id = :slot_id
                    """
                ),
                {"slot_id": new_slot_id},
            )
    return get_appointment(new_appointment_id)


def get_appointment(appointment_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT a.appt_id, a.slot_id, a.patient_id,
                       p.full_name AS patient_name,
                       s.provider_id, pr.name AS provider_name,
                       s.start_at, s.end_at,
                       a.type, a.status, a.channel,
                       a.idempotency_key,
                       a.cancelled_reason, a.created_at
                FROM appointments a
                JOIN patients p ON p.patient_id = a.patient_id
                JOIN slots s ON s.slot_id = a.slot_id
                JOIN providers pr ON pr.provider_id = s.provider_id
                WHERE a.appt_id = :appointment_id
                """
            ),
            {"appointment_id": appointment_id},
        ).mappings().one_or_none()
    return dict(row) if row else None


def list_appointments(patient_id=None, provider_id=None):
    predicates = []
    parameters = {}

    if patient_id:
        predicates.append("a.patient_id = :patient_id")
        parameters["patient_id"] = patient_id
    if provider_id:
        predicates.append("s.provider_id = :provider_id")
        parameters["provider_id"] = provider_id

    where_clause = f"WHERE {' AND '.join(predicates)}" if predicates else ""
    query = text(
        f"""
        SELECT a.appt_id, a.slot_id, a.patient_id,
               p.full_name AS patient_name,
               s.provider_id, pr.name AS provider_name,
               s.start_at, s.end_at,
               a.type, a.status, a.channel,
               a.cancelled_reason, a.created_at
        FROM appointments a
        JOIN patients p ON p.patient_id = a.patient_id
        JOIN slots s ON s.slot_id = a.slot_id
        JOIN providers pr ON pr.provider_id = s.provider_id
        {where_clause}
        ORDER BY s.start_at DESC
        """
    )
    with get_engine().connect() as connection:
        rows = connection.execute(query, parameters).mappings().all()
    return [dict(row) for row in rows]
