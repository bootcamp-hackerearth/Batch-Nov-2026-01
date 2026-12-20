from google_auth_oauthlib.flow import Flow
from flask import current_app
from dotenv import set_key
import os

SCOPES = [
    "https://www.googleapis.com/auth/gmail.send"
]

def create_google_flow(state=None, code_verifier=None):

    return Flow.from_client_config(
        current_app.config["GOOGLE_CLIENT_CONFIG"],
        scopes=SCOPES,
        state=state,
        redirect_uri = current_app.config["GOOGLE_REDIRECT_URI"],
        code_verifier = code_verifier,
        autogenerate_code_verifier=(code_verifier is None) 
    )

def get_authorization_url():
    flow = create_google_flow()

    authorization_url, state = flow.authorization_url(access_type = "offline", prompt="consent")

    return authorization_url, state, flow.code_verifier


def exchange_authorization_code(code, state, code_verifier):

    flow = create_google_flow(
        state= state,
        code_verifier=code_verifier
    )

    flow.fetch_token(code = code)

    return flow.credentials


def save_refresh_token(token):
    envioronment = current_app.config["ENVIRONMENT"]

    # Only store on .env for development, for production, the function dosen't do anything for security purposes
    if envioronment == "dev":
        set_key(".env", "GOOGLE_REFRESH_TOKEN", token)
