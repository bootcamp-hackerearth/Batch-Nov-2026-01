import os
from textbee import Textbee

BASE_URL = os.environ.get("TEXTBEE_BASE_URL", "https://api.textbee.dev/api/v1")
API_KEY = os.environ["TEXTBEE_API_KEY"]

textbee = Textbee(
    api_key=API_KEY
)

def send_sms(recipients, message):
    textbee.send_sms(
        recipients=recipients,
        message=message
    )


if __name__ == "__main__":
    result = send_sms(["+123456789"], "Test Message")
    print(result["smsBatchId"], result["recipientCount"])