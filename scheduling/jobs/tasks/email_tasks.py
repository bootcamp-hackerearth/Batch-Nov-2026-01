import logging

from googleapiclient.errors import HttpError

from scheduling.api.services.gmail_service import send_gmail


logger = logging.getLogger(__name__)


def send_email_smtp(recipient, subject, message):
    logger.info("Sending email to %s", recipient)

    return {
        "status": "success",
        "recipient": recipient
    }


def send_email(recipient, subject, body, html_body=None):
    try:
        result = send_gmail(
            recipient=recipient,
            subject=subject,
            body=body,
            html_body=html_body
        )

        return result

    except HttpError:
        logger.exception("Failed to send email to %s", recipient)
        raise