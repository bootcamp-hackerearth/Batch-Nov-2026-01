
from flask import Blueprint, request, jsonify

from api.services.appointment_service import book_appointment


booking_bp = Blueprint("booking", __name__)


# CREATE APPOINTMENT
@booking_bp.route("/", methods=["POST"])
def create_appointment():

    data = request.get_json(silent=True)

    if not data:
        return jsonify({"error": "JSON body is required"}), 400

    required_fields = ["appt_id", "patient_id", "slot_id"]

    for field in required_fields:
        if not data.get(field):
            return jsonify({"error": f"{field} is required"}), 400

    result, status_code = book_appointment(data)

    return jsonify(result), status_code
