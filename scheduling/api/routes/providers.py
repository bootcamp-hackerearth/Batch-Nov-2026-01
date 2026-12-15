from flask import Blueprint, jsonify

from scheduling.api.auth import role_required
from scheduling.api.repositories import list_providers
from scheduling.api.serialization import serialize_row


provider_bp = Blueprint("providers", __name__)


@provider_bp.get("")
@role_required("admin", "patient", "provider")
def get_providers():
    return jsonify([serialize_row(row) for row in list_providers()])
