from celery import shared_task

from googleapiclient.errors import HttpError

from scheduling.api.services.gmail_service import send_gmail

@shared_task
def send_email_smtp(recipient, subject, message):
    print(f"Sending email to {recipient}")

    return {
        "status": "success",
        "receipient": recipient
    }

@shared_task(
        bind = True,
        max_retries = 5,
        name = "scheduling.jobs.tasks.email_tasks.send_email"
)
def send_email(self,recipient,subject,body,html_body = None):
    try:
        result = send_gmail(
            recipient = recipient,
            subject = subject,
            body = body,
            html_body = html_body
        )

        return result
    
    except HttpError as error:
        status = error.resp.status

        if status in (429, 500, 502, 503, 504):

            raise self.retry(
                exc = error,
                countdown = 60
            )
    
