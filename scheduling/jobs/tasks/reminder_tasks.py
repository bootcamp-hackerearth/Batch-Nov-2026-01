import datetime
import logging
import smtplib

from celery import shared_task
from resend.exceptions import ResendError

from scheduling.domain.reminders import Reminder
from scheduling.jobs.reminder_store import (
    claim_due_reminders,
    get_engine,
    mark_reminder_failed,
    mark_reminder_sent,
)


logger = logging.getLogger(__name__)


@shared_task(name="scheduling.jobs.tasks.reminder_tasks.process_due_reminders")
def process_due_reminders(batch_size=100):
    """Claim due MySQL reminders and send them once per successful claim."""
    now = datetime.datetime.now()
    due_reminders = claim_due_reminders(get_engine(), now, batch_size)
    sent_count = 0
    failed_count = 0

    for row in due_reminders:
        try:
            if row["channel"] == "email" and not row["recipient_email"]:
                raise ValueError(
                    f"Reminder {row['reminder_id']} has no recipient email."
                )

            reminder = Reminder(
                row["appt_id"],
                row["scheduled_at"],
                channel=row["channel"],
                status="sending",
                appointment_at=row["appointment_at"],
            )
            reminder.send_reminder(to_email=row["recipient_email"])
        except (
            smtplib.SMTPException,
            OSError,
            ResendError,
            NotImplementedError,
            ValueError,
        ):
            mark_reminder_failed(get_engine(), row["reminder_id"])
            logger.exception("Failed to send reminder %s", row["reminder_id"])
            failed_count += 1
        else:
            mark_reminder_sent(get_engine(), row["reminder_id"], now)
            sent_count += 1

    return {
        "claimed": len(due_reminders),
        "sent": sent_count,
        "failed": failed_count,
    }