from celery import shared_task

from scheduling.api.services.sms_service import send_sms


@shared_task(
    bind = True,
    max_retries = 5,
    name = "scheduling.jobs.tasks.sms_tasks.send_sms_msg"
)
def send_sms_msg(self,recipients: list, message):
    try:
        send_sms(
            recipients = recipients,
            message = message
        )
    except Exception as error:
        raise error