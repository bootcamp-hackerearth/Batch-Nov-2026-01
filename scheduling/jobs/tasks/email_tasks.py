from celery import shared_task
from googleapiclient.errors import HttpError
from scheduling.domain.reminders import process_due_email_reminders
from scheduling.api.services.gmail_service import send_gmail


@shared_task(
    bind=True,
    max_retries=5,
    name="scheduling.jobs.tasks.email_tasks.send_email"
)
def send_email(self, recipient, subject, body):
    try:
        return send_gmail(
            recipient=recipient,
            subject=subject,
            body=body
        )
    except HttpError as error:
        if error.resp.status in (429, 500, 502, 503, 504):
            raise self.retry(exc=error, countdown=60)
        raise
    


@shared_task(
    name="scheduling.jobs.tasks.email_tasks.process_email_reminders"
)
def process_email_reminders():
    return process_due_email_reminders()