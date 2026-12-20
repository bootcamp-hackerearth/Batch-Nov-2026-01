# fhir - yet to implement

import json
from datetime import datetime
from zoneinfo import ZoneInfo


# ==========================================
# FHIR R4 STATUS MAPPINGS
# ==========================================

APPOINTMENT_STATUS_MAP = {
    "booked": "booked",
    "cancelled": "cancelled",
    "no_show": "noshow",
    "completed": "fulfilled"
}

SLOT_STATUS_MAP = {
    "open": "free",
    "booked": "busy",
    "blocked": "busy-unavailable"
}


# ==========================================
# HELPER FUNCTION
# ==========================================

def get_value(obj, key):
    """Get a value from a dictionary or object."""

    if isinstance(obj, dict):
        return obj.get(key)

    return getattr(obj, key, None)


def format_datetime(value):
    """Convert datetime into a FHIR-compatible timestamp."""

    ist = ZoneInfo("Asia/Kolkata")

    if isinstance(value, datetime):

        # If datetime has no timezone, interpret it as IST
        if value.tzinfo is None or value.utcoffset() is None:
            value = value.replace(tzinfo=ist)

        return value.isoformat()

    if isinstance(value, str):
        try:
            parsed_datetime = datetime.fromisoformat(value)

            if parsed_datetime.tzinfo is None:
                parsed_datetime = parsed_datetime.replace(tzinfo=ist)

            return parsed_datetime.isoformat()

        except ValueError:
            raise ValueError("Invalid date/time format.")

    raise ValueError("Invalid or missing date/time value.")
# ==========================================
# FHIR APPOINTMENT RESOURCE
# ==========================================

def appointment_to_fhir(appointment, slot):

    status = get_value(appointment, "status")

    if status not in APPOINTMENT_STATUS_MAP:
        raise ValueError("Invalid appointment status.")

    patient_id = get_value(appointment, "patient_id")
    provider_id = get_value(slot, "provider_id")

    if not patient_id or not provider_id:
        raise ValueError("Patient or provider ID is missing.")

    appointment_resource = {
        "resourceType": "Appointment",
        "id": str(get_value(appointment, "appt_id")),
        "status": APPOINTMENT_STATUS_MAP[status],
        "start": format_datetime(get_value(slot, "start_at")),
        "end": format_datetime(get_value(slot, "end_at")),
        "participant": [
            {
                "actor": {
                    "reference": f"Patient/{patient_id}"
                },
                "status": "accepted"
            },
            {
                "actor": {
                    "reference": f"Practitioner/{provider_id}"
                },
                "status": "accepted"
            }
        ]
    }

    return appointment_resource


# ==========================================
# FHIR SLOT RESOURCE
# ==========================================

def slot_to_fhir(slot):

    status = get_value(slot, "status")

    if status not in SLOT_STATUS_MAP:
        raise ValueError("Invalid slot status.")

    provider_id = get_value(slot, "provider_id")

    if not provider_id:
        raise ValueError("Provider ID is missing.")

    slot_resource = {
        "resourceType": "Slot",
        "id": str(get_value(slot, "slot_id")),
        "schedule": {
            "reference": f"Schedule/{provider_id}"
        },
        "status": SLOT_STATUS_MAP[status],
        "start": format_datetime(get_value(slot, "start_at")),
        "end": format_datetime(get_value(slot, "end_at"))
    }

    return slot_resource


# ==========================================
# GET FHIR APPOINTMENT
# ==========================================

def get_fhir_appointment(appt_id, appointments, slots):

    if isinstance(appointments, dict):
        appointment = appointments.get(appt_id)
    else:
        appointment = next(
            (
                item for item in appointments
                if get_value(item, "appt_id") == appt_id
            ),
            None
        )

    if appointment is None:
        raise ValueError("Appointment not found.")

    slot_id = get_value(appointment, "slot_id")

    if isinstance(slots, dict):
        slot = slots.get(slot_id)
    else:
        slot = next(
            (
                item for item in slots
                if get_value(item, "slot_id") == slot_id
            ),
            None
        )

    if slot is None:
        raise ValueError("Appointment slot not found.")

    return appointment_to_fhir(appointment, slot)


# ==========================================
# GET FHIR SLOTS FOR PROVIDER
# ==========================================

def get_fhir_slots(provider_id, slots):

    if isinstance(slots, dict):
        slot_list = list(slots.values())
    else:
        slot_list = slots

    provider_slots = [
        slot for slot in slot_list
        if str(get_value(slot, "provider_id")) == str(provider_id)
    ]

    entries = [
        {"resource": slot_to_fhir(slot)}
        for slot in provider_slots
    ]

    return {
        "resourceType": "Bundle",
        "type": "searchset",
        "total": len(entries),
        "entry": entries
    }


# ==========================================
# DISPLAY FHIR JSON
# ==========================================

def display_fhir_json(resource):
    print("\n" + "=" * 50)
    print("FHIR R4 RESOURCE")
    print("=" * 50)

    print("Resource Type :", resource.get("resourceType"))
    print("Resource ID   :", resource.get("id", "N/A"))
    print("Status        :", resource.get("status", "N/A"))

    print("\nFULL JSON:")
    print(json.dumps(resource, indent=4, ensure_ascii=False))

    print("=" * 50)