from flask import Blueprint, redirect, request, session, abort

from scheduling.api.services.google_oauth_service import get_authorization_url, exchange_authorization_code, save_refresh_token

google_oauth_bp = Blueprint(
    "google_oauth",
    __name__,
    url_prefix="/oauth/google"
)

@google_oauth_bp.route("/login")
def login():

    authorization_url, state, verifier = (get_authorization_url())

    session["google_oauth_state"] = state
    session["google_code_verifier"] = verifier

    return redirect(authorization_url)

@google_oauth_bp.route("/callback")
def callback():

    if request.args.get("error"):
        return "Google authorization failed", 400

    code = request.args.get("code")
    returned_state = request.args.get("state")

    stored_state = session.pop(
        "google_oauth_state", None
    )

    verifier = session.pop(
        "google_code_verifier", None
    )

    if not stored_state or returned_state != stored_state:
        abort(400, "Invalid OAuth state")

    if not code or not verifier:
        abort(400, "Missing authorization code or verifier")

    credentials = exchange_authorization_code(
        code=code, 
        state=stored_state, 
        code_verifier=verifier
    )

    if credentials.refresh_token:
        save_refresh_token(credentials.refresh_token)

    return {"status": "Google account connected successfully. Save this refresh token.", "refresh_token": None if not credentials.refresh_token else credentials.refresh_token}