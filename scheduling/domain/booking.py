# F-03


from datetime import datetime, timedelta
from uuid import uuid4

from domain.slots import Slot

# Constants
# ALLOWED_TYPES = {"new", "follow_up", "procedure"}
# ALLOWED_CHANNELS = {"portal", "app", "phone", "walk_in"}

APPOINTMENT_TYPES = {"1": "new", "2": "follow_up", "3": "procedure"}
APPOINTMENT_CHANNELS = {"1": "portal", "2": "app", "3": "phone", "4": "walk_in"}

BOOKING_WINDOW_DAYS = 90
SAME_DAY_CUTOFF_MINUTES = 60
CANCELLATION_CUTOFF_HOURS = 2


class SlotUnavailableError(ValueError):
    pass


def validate_slot_for_booking(slot, current_time=None, allow_waitlist_offer=False):
    if current_time is None:
        current_time = datetime.now()

    if slot.status != "open" and not (
        allow_waitlist_offer and slot.status == "offered"
    ):
        raise SlotUnavailableError("This slot is already booked or held.")

    if slot.start_at <= current_time:
        raise ValueError("Cannot book a past or ongoing slot.")

    if slot.start_at > current_time + timedelta(days=BOOKING_WINDOW_DAYS):
        raise ValueError("Booking is allowed only within 90 days.")

    if (
        slot.start_at.date() == current_time.date()
        and slot.start_at < current_time + timedelta(
            minutes=SAME_DAY_CUTOFF_MINUTES
        )
    ):
        raise ValueError("Same-day booking must be at least 60 minutes in advance.")


# Book an appointment

def book_appointment(
    patient_id,
    slot_id,
    appointment_type,
    channel,
    patients,
    slots,
    appointments,
    idempotency_records,
    idempotency_key,
    current_time=None,
    allow_waitlist_offer=False,
):
    if current_time is None:
        current_time = datetime.now()

    if patient_id not in patients:
        raise ValueError("Patient not found.")

    if appointment_type not in APPOINTMENT_TYPES.values():
        raise ValueError("Invalid appointment type.")

    if channel not in APPOINTMENT_CHANNELS.values():
        raise ValueError("Invalid booking channel.")

    # Check duplicate booking request
    if idempotency_key in idempotency_records:
        existing_id = idempotency_records[idempotency_key]
        return appointments[existing_id]

    slot = next(
        (s for s in slots if s.slot_id == slot_id),
        None
    )

    if slot is None:
        raise ValueError("Slot not found.")

    validate_slot_for_booking(
        slot,
        current_time=current_time,
        allow_waitlist_offer=allow_waitlist_offer,
    )

    appointment_id = str(uuid4())

    appointment = {
        "appt_id": appointment_id,
        "patient_id": patient_id,
        "slot_id": slot_id,
        "type": appointment_type,
        "status": "booked",
        "channel": channel,
        "created_at": current_time,
        "cancelled_reason": None,
        "idempotency_key": idempotency_key
    }

    appointments[appointment_id] = appointment
    slot.status = "booked"
    idempotency_records[idempotency_key] = appointment_id

    return appointment


# View the logged-in patient's appointments

def view_patient_appointments(patient_id, appointments):
    print("\n--- My Appointments ---")

    my_appointments = [
        appointment
        for appointment in appointments.values()
        if appointment["patient_id"] == patient_id
    ]

    if not my_appointments:
        print("You have no appointments.")
        return

    for appointment in my_appointments:
        print("\nAppointment ID:", appointment["appt_id"])
        print("Slot ID:", appointment["slot_id"])
        print("Appointment Type:", appointment["type"])
        print("Status:", appointment["status"])
        print("Booking Channel:", appointment["channel"])


# Cancel an appointment

def cancel_patient_appointment(
    patient_id,
    appointment_id,
    appointments,
    slots,
    current_time=None,
    waitlist=None,
):
    if current_time is None:
        current_time = datetime.now()

    appointment = appointments.get(appointment_id)

    if appointment is None:
        raise ValueError("Appointment not found.")

    if appointment["patient_id"] != patient_id:
        raise ValueError("You cannot cancel another patient's appointment.")

    if appointment["status"] != "booked":
        raise ValueError("This appointment cannot be cancelled.")

    slot = next(
        (s for s in slots if s.slot_id == appointment["slot_id"]),
        None
    )

    if slot is None:
        raise ValueError("Associated slot not found.")

    if slot.start_at - current_time < timedelta(
        hours=CANCELLATION_CUTOFF_HOURS
    ):
        raise ValueError("Cancellation is allowed only up to 2 hours before the appointment.")

    appointment["status"] = "cancelled"
    appointment["cancelled_reason"] = "patient_request"

    # Reopen the cancelled slot
    slot.status = "open"

    if waitlist is not None:
        waitlist.offer_reopened_slot(slot, current_time)

    print("Appointment cancelled successfully!")




def create_demo_state():
    current_time = datetime.now()
    return {
        "patients": {},
        "appointments": {},
        "idempotency_records": {},
        "slots": [
            Slot(
                "S001", "P101",
                current_time + timedelta(days=1),
                current_time + timedelta(days=1, minutes=15)
            ),
            Slot(
                "S002", "P102",
                current_time + timedelta(days=2),
                current_time + timedelta(days=2, minutes=15)
            ),
            Slot(
                "S003", "P103",
                current_time + timedelta(days=3),
                current_time + timedelta(days=3, minutes=15)
            ),
            Slot(
                "S004", "P101",
                current_time + timedelta(days=4),
                current_time + timedelta(days=4, minutes=15)
            )
        ]
    }


# Main application

# def main():
#     state = create_demo_state()
#     patients = state["patients"]
#     slots = state["slots"]
#     appointments = state["appointments"]
#     idempotency_records = state["idempotency_records"]

#     while True:
#         print("\n========== PATIENT SCHEDULING SYSTEM ==========")
#         print("1. Register New Patient")
#         print("2. Continue as Existing Patient")
#         print("3. Exit")

#         choice = input("Enter your choice: ").strip()

#         try:
#             if choice == "1":
#                 patient_id = register_patient(patients)

#                 patient_menu(
#                     patient_id,
#                     patients,
#                     slots,
#                     appointments,
#                     idempotency_records
#                 )

#             elif choice == "2":
#                 patient_id = input("Enter your Patient ID: ").strip()

#                 if patient_id not in patients:
#                     print("Patient not found. Please register first.")
#                     continue

#                 patient_menu(
#                     patient_id,
#                     patients,
#                     slots,
#                     appointments,
#                     idempotency_records
#                 )

#             elif choice == "3":
#                 print("Thank you for using the Patient Scheduling System!")
#                 break

#             else:
#                 print("Invalid choice. Please try again.")

#         except ValueError as error:
#             print("Error:", error)


# if __name__ == "__main__":
#     main()