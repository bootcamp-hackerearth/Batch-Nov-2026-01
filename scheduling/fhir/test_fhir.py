
import json
from datetime import datetime, timedelta, timezone

from scheduling.fhir.fhir import  (
    appointment_to_fhir,
    slot_to_fhir,
    get_fhir_appointment,
    get_fhir_slots,
    display_fhir_json
)

# --------------------------------------------------
# SAMPLE DATA
# --------------------------------------------------

now = datetime.now(timezone.utc)

slot = {
    "slot_id": "S101",
    "provider_id": "PR101",
    "start_at": now + timedelta(days=2),
    "end_at": now + timedelta(days=2, minutes=15),
    "status": "booked"
}

appointment = {
    "appt_id": "A101",
    "patient_id": "P101",
    "slot_id": "S101",
    "status": "booked"
}

appointments = {"A101": appointment}
slots = [slot]


def check(condition, message):
    if condition:
        print("PASS:", message)
    else:
        print("FAIL:", message)


# --------------------------------------------------
# TEST 1: APPOINTMENT RESOURCE
# --------------------------------------------------

print("\nTEST 1: FHIR APPOINTMENT")

result = get_fhir_appointment("A101", appointments, slots)

display_fhir_json(result)

check(result["resourceType"] == "Appointment",
      "Appointment resource generated")

check(result["id"] == "A101",
      "Appointment ID mapped correctly")

check(result["status"] == "booked",
      "Appointment status mapped correctly")

check(len(result["participant"]) == 2,
      "Patient and Practitioner participants included")

with open("appointment_fhir.json", "w", encoding="utf-8") as file:
    json.dump(result, file, indent=4)

print("FHIR JSON saved to appointment_fhir.json")


# --------------------------------------------------
# TEST 2: ALL APPOINTMENT STATUS MAPPINGS
# --------------------------------------------------

print("\nTEST 2: APPOINTMENT STATUS MAPPINGS")

appointment_statuses = {
    "booked": "booked",
    "cancelled": "cancelled",
    "no_show": "noshow",
    "completed": "fulfilled"
}

for app_status, expected_status in appointment_statuses.items():
    appointment["status"] = app_status

    output = appointment_to_fhir(appointment, slot)

    check(
        output["status"] == expected_status,
        f"{app_status} -> {expected_status}"
    )


# --------------------------------------------------
# TEST 3: ALL SLOT STATUS MAPPINGS
# --------------------------------------------------

print("\nTEST 3: SLOT STATUS MAPPINGS")

slot_statuses = {
    "open": "free",
    "booked": "busy",
    "blocked": "busy-unavailable",
    "offered": "busy-tentative"
}

for app_status, expected_status in slot_statuses.items():
    slot["status"] = app_status

    output = slot_to_fhir(slot)

    check(
        output["status"] == expected_status,
        f"{app_status} -> {expected_status}"
    )


# Restore original statuses
appointment["status"] = "booked"
slot["status"] = "booked"


# --------------------------------------------------
# TEST 4: FHIR SLOT BUNDLE
# --------------------------------------------------

print("\nTEST 4: FHIR SLOT BUNDLE")

bundle = get_fhir_slots("PR101", slots)

check(bundle["resourceType"] == "Bundle",
      "Bundle resource generated")

check(bundle["type"] == "searchset",
      "Bundle type is searchset")

check(bundle["total"] == 1,
      "Correct number of slots returned")

check(bundle["entry"][0]["resource"]["id"] == "S101",
      "Correct slot included in Bundle")


# --------------------------------------------------
# TEST 5: NO-SHOW STATUS
# --------------------------------------------------

print("\nTEST 5: NO-SHOW STATUS")

appointment["status"] = "no_show"

no_show_result = get_fhir_appointment(
    "A101", appointments, slots
)

print("Application status:", appointment["status"])
print("FHIR status:", no_show_result["status"])

check(no_show_result["status"] == "noshow",
      "no_show -> noshow")

appointment["status"] = "booked"


# --------------------------------------------------
# TEST 6: INVALID APPOINTMENT STATUS
# --------------------------------------------------

print("\nTEST 6: INVALID APPOINTMENT STATUS")

appointment["status"] = "invalid_status"

try:
    appointment_to_fhir(appointment, slot)
    check(False, "Invalid appointment status rejected")
except ValueError:
    check(True, "Invalid appointment status rejected")

appointment["status"] = "booked"


# --------------------------------------------------
# TEST 7: INVALID SLOT STATUS
# --------------------------------------------------

print("\nTEST 7: INVALID SLOT STATUS")

slot["status"] = "invalid_status"

try:
    slot_to_fhir(slot)
    check(False, "Invalid slot status rejected")
except ValueError:
    check(True, "Invalid slot status rejected")

slot["status"] = "booked"


# --------------------------------------------------
# TEST 8: UNKNOWN APPOINTMENT
# --------------------------------------------------

print("\nTEST 8: UNKNOWN APPOINTMENT")

try:
    get_fhir_appointment("A999", appointments, slots)
    check(False, "Unknown appointment rejected")
except ValueError:
    check(True, "Unknown appointment rejected")


# --------------------------------------------------
# TEST 9: MISSING APPOINTMENT SLOT
# --------------------------------------------------

print("\nTEST 9: MISSING APPOINTMENT SLOT")

appointment["slot_id"] = "S999"

try:
    get_fhir_appointment("A101", appointments, slots)
    check(False, "Missing appointment slot rejected")
except ValueError:
    check(True, "Missing appointment slot rejected")

appointment["slot_id"] = "S101"


print("\n====================================")
print("FHIR TESTING COMPLETED")
print("====================================")