from sqlalchemy import text

from scheduling.api.database import get_engine


def authenticate_user(email):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT user_id, email, password_hash, role
                FROM app_user
                WHERE email = :email AND is_active = 1
                """
            ),
            {"email": email},
        ).mappings().one_or_none()
    return dict(row) if row else None


def record_login(user_id):
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                UPDATE app_user
                SET last_login_at = UTC_TIMESTAMP(3)
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        )


def get_patient_for_user(user_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT patient_id, user_id, mrn, full_name, dob,
                       mobile_e164, email, is_active
                FROM patient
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
                FROM provider
                WHERE user_id = :user_id
                """
            ),
            {"user_id": user_id},
        ).mappings().one_or_none()
    return dict(row) if row else None


def list_clinics():
    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT clinic_id, code, name, timezone, active
                FROM clinic
                WHERE active = 1
                ORDER BY name
                """
            )
        ).mappings().all()
    return [dict(row) for row in rows]


def list_providers():
    with get_engine().connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT pr.provider_id, pr.clinic_id, c.name AS clinic_name,
                       pr.name, pr.specialty, pr.active
                FROM provider pr
                JOIN clinic c ON c.clinic_id = pr.clinic_id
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
               pr.specialty, c.clinic_id, c.name AS clinic_name,
               s.start_at, s.end_at, s.status
        FROM slot s
        JOIN provider pr ON pr.provider_id = s.provider_id
        JOIN clinic c ON c.clinic_id = pr.clinic_id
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
                       pr.specialty, c.clinic_id, c.name AS clinic_name,
                       s.start_at, s.end_at, s.status
                FROM slot s
                JOIN provider pr ON pr.provider_id = s.provider_id
                JOIN clinic c ON c.clinic_id = pr.clinic_id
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
        connection.execute(
            text(
                """
                CALL book_appointment(
                    :slot_id, :patient_id, :appointment_type, :channel,
                    :idempotency_key, :actor_id, @appointment_id
                )
                """
            ),
            {
                "slot_id": slot_id,
                "patient_id": patient_id,
                "appointment_type": appointment_type,
                "channel": channel,
                "idempotency_key": idempotency_key,
                "actor_id": actor_id,
            },
        )
        appointment_id = connection.execute(
            text("SELECT @appointment_id AS appointment_id")
        ).scalar_one()
    return get_appointment(appointment_id)


def cancel_appointment(appointment_id, reason, actor_id):
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                CALL cancel_appointment(
                    :appointment_id, :reason, :actor_id
                )
                """
            ),
            {
                "appointment_id": appointment_id,
                "reason": reason,
                "actor_id": actor_id,
            },
        )
    return get_appointment(appointment_id)


def reschedule_appointment(
    appointment_id,
    new_slot_id,
    idempotency_key,
    actor_id,
):
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                CALL reschedule_appointment(
                    :appointment_id, :new_slot_id, :idempotency_key,
                    :actor_id, @new_appointment_id
                )
                """
            ),
            {
                "appointment_id": appointment_id,
                "new_slot_id": new_slot_id,
                "idempotency_key": idempotency_key,
                "actor_id": actor_id,
            },
        )
        new_appointment_id = connection.execute(
            text("SELECT @new_appointment_id AS appointment_id")
        ).scalar_one()
    return get_appointment(new_appointment_id)


def get_appointment(appointment_id):
    with get_engine().connect() as connection:
        row = connection.execute(
            text(
                """
                SELECT a.appt_id, a.slot_id, a.patient_id, p.full_name AS patient_name,
                       a.provider_id, pr.name AS provider_name,
                       a.start_at, a.end_at, a.type, a.status, a.channel,
                       a.idempotency_key, a.rescheduled_from_appt_id,
                       a.cancelled_reason, a.cancelled_at, a.created_at, a.updated_at
                FROM appointment a
                JOIN patient p ON p.patient_id = a.patient_id
                JOIN provider pr ON pr.provider_id = a.provider_id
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
        predicates.append("a.provider_id = :provider_id")
        parameters["provider_id"] = provider_id

    where_clause = f"WHERE {' AND '.join(predicates)}" if predicates else ""
    query = text(
        f"""
        SELECT a.appt_id, a.slot_id, a.patient_id, p.full_name AS patient_name,
               a.provider_id, pr.name AS provider_name,
               a.start_at, a.end_at, a.type, a.status, a.channel,
               a.cancelled_reason, a.cancelled_at, a.created_at
        FROM appointment a
        JOIN patient p ON p.patient_id = a.patient_id
        JOIN provider pr ON pr.provider_id = a.provider_id
        {where_clause}
        ORDER BY a.start_at DESC
        """
    )
    with get_engine().connect() as connection:
        rows = connection.execute(query, parameters).mappings().all()
    return [dict(row) for row in rows]
