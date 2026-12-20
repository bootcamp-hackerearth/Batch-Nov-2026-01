
from flask import Blueprint, jsonify

from database.connection import SessionLocal
from models.sprint2_models import Appointment, Slot

from fhir.fhir import (
    appointment_to_fhir,
    get_fhir_slots
)

fhir_bp = Blueprint("fhir", __name__)


# ==========================================
# GET FHIR APPOINTMENT
# ==========================================

@fhir_bp.route("/appointments/<string:appt_id>", methods=["GET"])
def get_appointment_fhir(appt_id):

    try:
        with SessionLocal() as db:

            appointment = db.get(Appointment, appt_id)

            if appointment is None:
                return jsonify({"error": "Appointment not found"}), 404

            slot = db.get(Slot, appointment.slot_id)

            if slot is None:
                return jsonify({"error": "Appointment slot not found"}), 404

            resource = appointment_to_fhir(appointment, slot)

            return jsonify(resource), 200

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    except Exception as e:
        import traceback
        print("FHIR APPOINTMENT ERROR:", repr(e))
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


# ==========================================
# GET FHIR SLOTS FOR PROVIDER
# ==========================================

@fhir_bp.route("/providers/<string:provider_id>/slots", methods=["GET"])
def get_provider_fhir_slots(provider_id):

    try:
        with SessionLocal() as db:

            slots = db.query(Slot).filter(
                Slot.provider_id == provider_id
            ).all()

            if not slots:
                return jsonify({"error": "No slots found for provider"}), 404

            resource = get_fhir_slots(provider_id, slots)

            return jsonify(resource), 200

    except ValueError as e:
        return jsonify({"error": str(e)}), 400

    except Exception as e:
        import traceback
        print("FHIR SLOTS ERROR:", repr(e))
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500
