from flask import Blueprint, jsonify

from scheduling.api.auth import role_required
from scheduling.api.repositories import list_clinics
from scheduling.api.serialization import serialize_row


clinic_bp = Blueprint("clinics", __name__)


@clinic_bp.get("")
@role_required("admin", "patient", "provider")
def get_clinics():
    return jsonify([serialize_row(row) for row in list_clinics()])
