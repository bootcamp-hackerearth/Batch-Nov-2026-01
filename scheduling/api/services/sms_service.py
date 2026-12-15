import json
import os
import urllib.request

BASE_URL = os.environ.get("TEXTBEE_BASE_URL", "https://api.textbee.dev/api/v1")
API_KEY = os.environ["TEXTBEE_API_KEY"]

def send_sms(recipients, message):
    body = json.dumps(
        {
            "recipients": recipients,
            "message": message
        }
    ).encode()

    request = urllib.request.Request(
        f"{BASE_URL}/gateway/send-sms",
        data=body,
        headers={"x-api-key":API_KEY, "Content-Type": "application/json"},
        method="POST"
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)["data"]


if __name__ == "__main__":
    result = send_sms(["+123456789"], "Test Message")
    print(result["smsBatchId"], result["recipientCount"])