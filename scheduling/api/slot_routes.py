
from datetime import date

from flask import Blueprint, request

from scheduling.domain.slots import search_slots

slot_bp = Blueprint(
    "slots",
    __name__,
    url_prefix="/api/v1/slots"
)


@slot_bp.get("")
def get_slots():
    from_date = request.args.get("from")
    to_date = request.args.get("to")

    if not from_date or not to_date:
        return {"error": "from and to dates are required"}, 400

    try:
        start_date = date.fromisoformat(from_date)
        end_date = date.fromisoformat(to_date)
    except ValueError:
        return {"error": "Invalid date format. Use YYYY-MM-DD"}, 400

    try:
        slots = search_slots(
            specialty=request.args.get("specialty"),
            clinic_id=request.args.get("clinic_id"),
            provider_id=request.args.get("provider_id"),
            date_from=start_date,
            date_to=end_date
        )

        return {
            "total": len(slots),
            "slots": [
                {
                    "slot_id": slot.slot_id,
                    "provider_id": slot.provider_id,
                    "start_at": slot.start_at.isoformat(),
                    "end_at": slot.end_at.isoformat(),
                    "status": slot.status
                }
                for slot in slots
            ]
        }, 200

    except ValueError as e:
        return {"error": str(e)}, 400
