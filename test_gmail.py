from scheduling.api.services.gmail_service import send_gmail

result = send_gmail(
    recipient="maanasamc@gmail.com",
    subject="Healthcare Scheduling Gmail API Test",
    body="Hello! Gmail API integration is working successfully."
)

print(result)