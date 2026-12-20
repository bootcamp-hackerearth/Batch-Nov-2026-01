from flask import Blueprint

from scheduling.domain.no_show import (
    mark_no_shows,
    count_no_shows,
    needs_staff_confirmation,
    is_no_show
)

no_show_bp = Blueprint(
    "no_shows",
    __name__,
    url_prefix="/api/v1"
)


@no_show_bp.post("/no-shows/mark")
def run_no_show_check():
    try:
        marked = mark_no_shows()

        return {
            "message": "No-show check completed",
            "marked_count": len(marked),
            "appointments": marked
        }, 200

    except Exception:
        return {"error": "Unable to process no-shows"}, 500


@no_show_bp.get("/patients/<string:patient_id>/no-shows")
def get_patient_no_shows(patient_id):
    try:
        count = count_no_shows(patient_id)

        return {
            "patient_id": patient_id,
            "no_show_count_12m": count,
            "requires_staff_confirmation": (
                needs_staff_confirmation(patient_id)
            )
        }, 200

    except ValueError as e:
        return {"error": str(e)}, 404