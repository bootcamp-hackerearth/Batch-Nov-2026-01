import json

from flask import Blueprint, Response, request
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from scheduling.database.connection import SessionLocal
from scheduling.database.models import Appointment, Slot

from scheduling.fhir.fhir import (
    get_fhir_appointment,
    get_fhir_slots
)


fhir_bp = Blueprint("fhir", __name__)


# ==========================================
# FHIR RESPONSE HELPER
# ==========================================

def fhir_response(resource, status_code=200):

    return Response(
        json.dumps(resource, ensure_ascii=False),
        status=status_code,
        mimetype="application/fhir+json"
    )


def fhir_error(message, status_code):

    return fhir_response(
        {
            "resourceType": "OperationOutcome",
            "issue": [
                {
                    "severity": "error",
                    "code": "not-found" if status_code == 404 else "processing",
                    "diagnostics": message
                }
            ]
        },
        status_code
    )


# ==========================================
# FHIR R4 APPOINTMENT
# GET /fhir/R4/Appointment/{id}
# ==========================================

@fhir_bp.route(
    "/Appointment/<string:appt_id>",
    methods=["GET"]
)
def get_appointment_fhir(appt_id):

    session = SessionLocal()

    try:

        appointment = session.execute(
            select(Appointment).where(
                Appointment.appt_id == appt_id
            )
        ).scalar_one_or_none()

        if appointment is None:
            return fhir_error(
                "Appointment not found.",
                404
            )

        slot = session.execute(
            select(Slot).where(
                Slot.slot_id == appointment.slot_id
            )
        ).scalar_one_or_none()

        if slot is None:
            return fhir_error(
                "Appointment slot not found.",
                404
            )

        resource = get_fhir_appointment(
            appt_id,
            {appt_id: appointment},
            [slot]
        )

        return fhir_response(resource, 200)

    except ValueError as error:

        return fhir_error(str(error), 422)

    except SQLAlchemyError:

        session.rollback()

        return fhir_error(
            "Database error while retrieving appointment.",
            500
        )

    finally:
        session.close()


# ==========================================
# FHIR R4 SLOT SEARCH
# GET /fhir/R4/Slot?schedule={provider_id}
# ==========================================

@fhir_bp.route(
    "/Slot",
    methods=["GET"]
)
def get_slots_fhir():

    provider_id = request.args.get("schedule")

    if not provider_id:
        return fhir_error(
            "The schedule parameter is required.",
            400
        )

    session = SessionLocal()

    try:

        slots = session.execute(
            select(Slot).where(
                Slot.provider_id == provider_id
            ).order_by(
                Slot.start_at.asc()
            )
        ).scalars().all()

        resource = get_fhir_slots(
            provider_id,
            slots
        )

        return fhir_response(resource, 200)

    except ValueError as error:

        return fhir_error(str(error), 422)

    except SQLAlchemyError:

        session.rollback()

        return fhir_error(
            "Database error while retrieving slots.",
            500
        )

    finally:
        session.close()