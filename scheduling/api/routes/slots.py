from datetime import datetime, timedelta

from flask import Blueprint, jsonify, request

from scheduling.api.auth import role_required
from scheduling.api.errors import ApiError
from scheduling.api.repositories import get_slot, list_slots
from scheduling.api.serialization import serialize_row


slot_bp = Blueprint("slots", __name__)


def _parse_datetime(value, field_name):
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise ApiError(f"{field_name} must be an ISO-8601 date or datetime") from error


@slot_bp.get("")
@role_required("admin", "patient", "provider")
def get_slots():
    start_from = _parse_datetime(request.args.get("from"), "from")
    end_to = _parse_datetime(request.args.get("to"), "to")

    if start_from and end_to and end_to <= start_from:
        raise ApiError("to must be later than from")
    if start_from and end_to and end_to - start_from > timedelta(days=60):
        raise ApiError("Slot search range cannot exceed 60 days")

    slots = list_slots(
        provider_id=request.args.get("provider_id"),
        start_from=start_from,
        end_to=end_to,
    )
    return jsonify([serialize_row(row) for row in slots])


@slot_bp.get("/<slot_id>")
@role_required("admin", "patient", "provider")
def get_slot_details(slot_id):
    slot = get_slot(slot_id)
    if slot is None:
        raise ApiError("Slot not found", 404)
    return jsonify(serialize_row(slot))
