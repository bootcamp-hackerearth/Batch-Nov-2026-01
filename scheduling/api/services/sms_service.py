import json
import os
import urllib.request


def send_sms(recipients: list, message: str):
    base_url = os.getenv(
        "TEXTBEE_BASE_URL",
        "https://api.textbee.dev/api/v1"
    )

    api_key = os.getenv("TEXTBEE_API_KEY")

    if not api_key:
        raise RuntimeError(
            "TEXTBEE_API_KEY is not configured."
        )

    body = json.dumps({
        "recipients": recipients,
        "message": message
    }).encode("utf-8")

    request = urllib.request.Request(
        f"{base_url}/gateway/send-sms",
        data=body,
        headers={
            "x-api-key": api_key,
            "Content-Type": "application/json"
        },
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["data"]