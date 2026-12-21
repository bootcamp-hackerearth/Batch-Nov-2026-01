import os
from datetime import datetime, timedelta
from functools import lru_cache
from uuid import uuid4

from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    database_url = os.getenv("DATABASE_URL")
    if not database_url:
        raise RuntimeError("DATABASE_URL must be set to use MySQL reminders.")
    return create_engine(database_url, pool_pre_ping=True)


def insert_reminder(
    appt_id: str,
    scheduled_at: datetime,
    appointment_at: datetime,
    recipient_email: str | None,
    channel: str = "email",
) -> str:
    """Persist a reminder for background processing and return its generated ID."""
    reminder_id = str(uuid4())
    with get_engine().begin() as connection:
        connection.execute(
            text(
                """
                INSERT INTO reminders (
                    reminder_id, appt_id, channel, recipient_email,
                    scheduled_at, appointment_at, status, attempts
                )
                VALUES (
                    :reminder_id, :appt_id, :channel, :recipient_email,
                    :scheduled_at, :appointment_at, 'queued', 0
                )
                """
            ),
            {
                "reminder_id": reminder_id,
                "appt_id": str(appt_id),
                "channel": channel,
                "recipient_email": recipient_email,
                "scheduled_at": scheduled_at,
                "appointment_at": appointment_at,
            },
        )
    return reminder_id


def claim_due_reminders(engine: Engine, now: datetime, batch_size: int):
    if batch_size < 1:
        raise ValueError("batch_size must be greater than zero.")

    stale_before = now - timedelta(minutes=15)

    with engine.begin() as connection:
        rows = connection.execute(
            text(
                """
                SELECT
                    r.reminder_id,
                    r.appt_id,
                    r.channel,
                    r.recipient_email,
                    r.scheduled_at,
                    s.start_at AS current_appointment_at,
                    r.appointment_at,
                    p.mobile_e164 AS recipient_phone,
                    p.email AS patient_email,
                    p.consent_email,
                    p.consent_sms,
                    a.status AS appointment_status
                FROM reminders r
               JOIN appointment a
    ON r.appt_id = a.appt_id
JOIN slot s
    ON a.slot_id = s.slot_id
JOIN patient p
    ON a.patient_id = p.patient_id
                WHERE r.scheduled_at <= :now
                  AND (
                    r.status = 'queued'
                    OR (
                        r.status = 'sending'
                        AND r.claimed_at <= :stale_before
                    )
                  )
                ORDER BY r.scheduled_at, r.reminder_id
                LIMIT :batch_size
                FOR UPDATE SKIP LOCKED
                """
            ),
            {
                "now": now,
                "stale_before": stale_before,
                "batch_size": batch_size,
            },
        ).mappings().all()

        for row in rows:
            connection.execute(
                text(
                    """
                    UPDATE reminders
                    SET status = 'sending', claimed_at = :claimed_at
                    WHERE reminder_id = :reminder_id
                    """
                ),
                {
                    "claimed_at": now,
                    "reminder_id": row["reminder_id"],
                },
            )

    return [dict(row) for row in rows]


def mark_reminder_sent(engine: Engine, reminder_id: str, sent_at: datetime):
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE reminders
                SET status = 'sent', sent_at = :sent_at, claimed_at = NULL
                WHERE reminder_id = :reminder_id AND status = 'sending'
                """
            ),
            {"reminder_id": reminder_id, "sent_at": sent_at},
        )


def mark_reminder_failed(engine: Engine, reminder_id: str):
    """Retry failed reminders up to three total delivery attempts."""

    now = datetime.now()
    retry_at = now + timedelta(minutes=5)

    with engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE reminders
                SET
                    status = CASE
                        WHEN attempts + 1 < 3 THEN 'queued'
                        ELSE 'failed'
                    END,

                    scheduled_at = CASE
                        WHEN attempts + 1 < 3 THEN :retry_at
                        ELSE scheduled_at
                    END,

                    attempts = attempts + 1,
                    claimed_at = NULL

                WHERE reminder_id = :reminder_id
                  AND status = 'sending'
                """
            ),
            {
                "reminder_id": reminder_id,
                "retry_at": retry_at,
            },
        )


def cancel_reminders_for_appointment(appt_id: str) -> int:
    """Cancel queued reminders for an appointment, leaving in-flight work alone."""
    with get_engine().begin() as connection:
        result = connection.execute(
            text(
                """
                UPDATE reminders
                SET status = 'cancelled'
                WHERE appt_id = :appt_id AND status = 'queued'
                """
            ),
            {"appt_id": str(appt_id)},
        )
    return result.rowcount
def mark_reminder_cancelled(engine: Engine, reminder_id: str):
    with engine.begin() as connection:
        connection.execute(
            text(
                """
                UPDATE reminders
                SET status = 'cancelled', claimed_at = NULL
                WHERE reminder_id = :reminder_id
                  AND status = 'sending'
                """
            ),
            {"reminder_id": reminder_id},
        )