import os
import base64

from google.auth.transport.requests import Request
from google.oauth2.credentials import Credentials
from googleapiclient.discovery import build

from email.message import EmailMessage
from googleapiclient.errors import HttpError


GMAIL_SCOPE = [
    "https://www.googleapis.com/auth/gmail.send"
]

def get_gmail_service():

    credentials = Credentials(
        token = None,
        refresh_token = os.getenv("GOOGLE_REFRESH_TOKEN"),
        token_uri = "https://oauth2.googleapis.com/token",
        client_id = os.getenv("GOOGLE_CLIENT_ID"),
        client_secret= os.getenv("GOOGLE_CLIENT_SECRET"),
        scopes = GMAIL_SCOPE
    )

    credentials.refresh(Request())

    service = build(
        "gmail",
        "v1",
        credentials = credentials,
        cache_discovery = False
    )

    return service

def send_gmail(recipient, subject, body, html_body=None):
    service = get_gmail_service()

    message = EmailMessage()

    message["To"] = recipient
    message["From"] = os.getenv("GOOGLE_SENDER_EMAIL")
    message["Subject"] = subject

    message.set_content(body)

    if html_body:
        message.add_alternative(
            html_body,
            subtype = "html"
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
            service.users().messages().send(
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

    except HttpError as error:
        raise error