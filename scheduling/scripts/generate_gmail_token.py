from pathlib import Path

from dotenv import set_key
from google_auth_oauthlib.flow import InstalledAppFlow


BASE_DIR = Path(__file__).resolve().parents[1]

CLIENT_FILE = BASE_DIR / "credentials" / "google_oauth_client.json"
ENV_FILE = BASE_DIR / ".env"

GMAIL_SCOPE = [
    "https://www.googleapis.com/auth/gmail.send"
]


def generate_token():

    if not CLIENT_FILE.exists():
        raise FileNotFoundError("Google OAuth client JSON not found.")

    if not ENV_FILE.exists():
        raise FileNotFoundError("scheduling/.env not found.")

    flow = InstalledAppFlow.from_client_secrets_file(
        str(CLIENT_FILE),
        scopes=GMAIL_SCOPE
    )

    credentials = flow.run_local_server(
        port=0,
        access_type="offline",
        prompt="consent"
    )

    if not credentials.refresh_token:
        raise RuntimeError("Refresh token was not generated.")

    sender_email = input(
        "Enter the Gmail address authorized to send reminders: "
    ).strip()

    if not sender_email:
        raise ValueError("Sender email cannot be empty.")

    set_key(str(ENV_FILE), "GOOGLE_CLIENT_ID", credentials.client_id)
    set_key(str(ENV_FILE), "GOOGLE_CLIENT_SECRET", credentials.client_secret)
    set_key(str(ENV_FILE), "GOOGLE_REFRESH_TOKEN", credentials.refresh_token)
    set_key(str(ENV_FILE), "GOOGLE_SENDER_EMAIL", sender_email)

    print("\nGmail OAuth credentials saved successfully in scheduling/.env.")
    print("Credentials values were not displayed.")


if __name__ == "__main__":
    generate_token()