from flask import Blueprint, jsonify, request
from scheduling.jobs.tasks.email_tasks import send_email
from scheduling.jobs.tasks.sms_tasks import send_sms_msg
# from services.sms_service import send_sms

dev_bp = Blueprint("dev",__name__)


@dev_bp.route("/test-email", methods=["POST"])
def test_email():

    data = request.get_json()

    recipient = data.get("email")

    if not recipient:
        return jsonify({"error": "Email is required"}), 400


    task = send_email.delay(
        recipient = recipient,
        subject = "Test Email",
        body = "This is a Test Email"
    )

    if task:
        return jsonify({
            "message": "Test email triggered"
        }), 200
    else:
        return jsonify({"error": "Something Went Wrong"}), 500

    


@dev_bp.route("/test-sms", methods=["POST"])
def test_sms():

    data = request.get_json()

    recipient = data.get("phone")

    if not recipient:
        return jsonify({"error": "Phone number is required"}), 400

    # send_sms(recipient, "Test SMS")

    task = send_sms_msg.delay(
        recipients = [recipient],
        message = "This is a Test Message!"
    )

    if task:
        return jsonify({"message": "Test SMS triggered"}), 200
    else:
        return jsonify({"error": "Something Went Wrong"}), 500