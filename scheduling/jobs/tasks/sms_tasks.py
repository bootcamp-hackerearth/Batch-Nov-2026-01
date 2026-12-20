from celery import shared_task

from scheduling.domain.reminders import process_due_sms_reminders


@shared_task(
    name="scheduling.jobs.tasks.sms_tasks.process_sms_reminders"
)
def process_sms_reminders():
    return process_due_sms_reminders()