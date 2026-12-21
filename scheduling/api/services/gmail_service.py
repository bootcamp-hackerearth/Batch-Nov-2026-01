import os
import base64

from email.message import EmailMessage

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError


GMAIL_SCOPE = [
    "https://www.googleapis.com/auth/gmail.send"
]


def get_gmail_service():

    refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN")
    client_id = os.getenv("GOOGLE_CLIENT_ID")
    client_secret = os.getenv("GOOGLE_CLIENT_SECRET")

    if not all([refresh_token, client_id, client_secret]):
        raise RuntimeError(
            "Gmail OAuth configuration is incomplete."
        )

    credentials = Credentials(
        token=None,
        refresh_token=refresh_token,
        token_uri="https://oauth2.googleapis.com/token",
        client_id=client_id,
        client_secret=client_secret,
        scopes=GMAIL_SCOPE
    )

    credentials.refresh(Request())

    service = build(
        "gmail",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )

    return service


def send_gmail(recipient, subject, body, html_body=None):

    sender_email = os.getenv("GOOGLE_SENDER_EMAIL")

    if not sender_email:
        raise RuntimeError(
            "GOOGLE_SENDER_EMAIL is not configured."
        )

    service = get_gmail_service()

    message = EmailMessage()

    message["To"] = recipient
    message["From"] = sender_email
    message["Subject"] = subject

    message.set_content(body)

    if html_body:
        message.add_alternative(
            html_body,
            subtype="html"
        )

    message_bytes = message.as_bytes()

    encoded_message = base64.urlsafe_b64encode(
        message_bytes
    ).decode("utf-8")

    request_body = {
        "raw": encoded_message
    }

    try:
        result = (
            service.users()
            .messages()
            .send(
                userId="me",
                body=request_body
            )
            .execute()
        )

        return {
            "success": True,
            "message_id": result["id"],
            "thread_id": result.get("threadId")
        }

    except HttpError:
        raise