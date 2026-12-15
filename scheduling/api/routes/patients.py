from flask import Blueprint, jsonify

from scheduling.api.auth import current_user_id, role_required
from scheduling.api.errors import ApiError
from scheduling.api.repositories import get_patient_for_user
from scheduling.api.serialization import serialize_row


patient_bp = Blueprint("patients", __name__)


@patient_bp.get("/me")
@role_required("patient")
def get_my_patient_profile():
    patient = get_patient_for_user(current_user_id())
    if patient is None:
        raise ApiError("Patient profile not found", 404)
    return jsonify(serialize_row(patient))
