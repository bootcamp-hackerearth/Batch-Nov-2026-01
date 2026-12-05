
import uuid
from datetime import datetime, timedelta
from uuid import uuid4
from domain.slots import view_available_slots
from domain.booking import (
    APPOINTMENT_TYPES,
    APPOINTMENT_CHANNELS,
    SlotUnavailableError,
    book_appointment,
    view_patient_appointments,
)
from domain.changes import AppointmentError
from domain.reminders import schedule_reminder

# Patient Class
class Patient:
    def __init__(self, full_name, dob, mobile=None, email=None, consent_sms=False, consent_email=False, no_show_count_12m=0):
          self._patient_id = str(uuid4())
          self.full_name: str = full_name
          self.dob = dob
          self.mobile_e164 = mobile
          self.email = email
          self.consent_sms: bool = consent_sms
          self.consent_email: bool = consent_email
          self.no_show_count_12m: int = no_show_count_12m

    def __str__(self):
        return f"\nPatient ID: {self._patient_id}\nName: {self.full_name}\nDate of birth: {self.dob}\nMobile: {self.mobile_e164}\nEmail: {self.email}"

    @property
    def patient_id(self):
        return self._patient_id

    @patient_id.setter
    def patient_id(self, value):
        if self._patient_id is not None:
            raise ValueError("Patient Id already defined, cannot change the value.")
        self._patient_id = value


    def update_details(self, new_name, new_dob, new_mob, new_email, new_consent_sms, new_consent_email):
         self.full_name = new_name
         self.dob = new_dob
         self.mobile_e164 = new_mob
         self.email = new_email
         self.consent_sms = new_consent_sms
         self.consent_email = new_consent_email


def register_patient(patients: dict):
    print("\n--- Patient Registration ---")

    full_name = input("Enter full name: ").strip()
    dob = input("Enter date of birth (YYYY-MM-DD): ").strip()
    mobile = input("Enter mobile number: ").strip()
    email = input("Enter email (optional): ").strip()

    if not full_name or not dob or not mobile:
        raise ValueError("Name, date of birth and mobile number are required.")

    try:
        datetime.strptime(dob, "%Y-%m-%d")
    except ValueError:
        raise ValueError("Invalid date format. Use YYYY-MM-DD.")

    new_patient = Patient(full_name, dob, mobile, email)

    patients[new_patient.patient_id] = new_patient

    print("\nRegistration successful!")
    print("Your Patient ID:", new_patient.patient_id)

    return new_patient.patient_id

def show_patient_menu(
    patient_id,
    patients,
    slots,
    appointments,
    idempotency_records,
    reminders,
    reminder_queue,
    waitlist=None,
    change_service=None,
):
    while True:
        print("\n========== PATIENT MENU ==========")
        print("1. View Available Slots")
        print("2. Book Appointment")
        print("3. View My Appointments")
        print("4. Cancel My Appointment")
        print("5. Reschedule My Appointment")
        print("6. Logout")
        print("7. Check Waitlist Offers")

        choice = input("Enter your choice: ").strip()

        try:
            if choice == "1":
                view_available_slots(slots)

            elif choice == "2":
                view_available_slots(slots)

                slot_id = input("\nEnter Slot ID: ").strip()

                print("\nAppointment Types:")
                for appointment_type in APPOINTMENT_TYPES:
                    print(f"{appointment_type} -> {APPOINTMENT_TYPES[appointment_type].title()}")

                type_choice = input("Choose appointment type: ").strip()

                if type_choice not in APPOINTMENT_TYPES:
                    raise ValueError("Invalid appointment type.")

                appointment_type = APPOINTMENT_TYPES[type_choice]
                print(appointment_type)

                print("\nBooking Channels:")
                for appoint_channel in APPOINTMENT_CHANNELS:
                    print(f"{appoint_channel} -> {APPOINTMENT_CHANNELS[appoint_channel].title()}")

                channel_choice = input("Choose booking channel: ").strip()

                if channel_choice not in APPOINTMENT_CHANNELS:
                    raise ValueError("Invalid booking channel.")

                channel = APPOINTMENT_CHANNELS[channel_choice]

                # Generate a key for this booking request
                idempotency_key = str(uuid4())

                try:
                    appointment = book_appointment(
                        patient_id,
                        slot_id,
                        appointment_type,
                        channel,
                        patients,
                        slots,
                        appointments,
                        idempotency_records,
                        idempotency_key
                    )
                except SlotUnavailableError:
                    selected_slot = next(
                        (slot for slot in slots if slot.slot_id == slot_id),
                        None,
                    )
                    if (
                        waitlist is None
                        or selected_slot is None
                        or selected_slot.status not in {"booked", "offered"}
                    ):
                        raise

                    answer = input(
                        "This slot was taken. Would you like to join its waitlist? (y/n): "
                    ).strip().lower()
                    if answer in {"y", "yes"}:
                        entry = waitlist.join(
                            patient_id,
                            selected_slot.provider_id,
                            selected_slot.start_at,
                            selected_slot.end_at,
                            appointment_type=appointment_type,
                            channel=channel,
                        )
                        print(
                            "Added to the waitlist. Your entry ID is "
                            f"{entry.entry_id}."
                        )
                    else:
                        print("You were not added to the waitlist.")
                    continue

                booked_slot = next(
                    (s for s in slots if s.slot_id == slot_id),
                    None
                )

                schedule_reminder(
                    appointment["appt_id"], booked_slot.start_at.date(), booked_slot.start_at.time(),reminder_queue,reminders
                )

                print("\nAppointment booked successfully!")
                print("Appointment ID:", appointment["appt_id"])
                print("\nDate:", booked_slot.start_at.date())
                print("\nTime:", booked_slot.start_at.time())

            elif choice == "3":
                view_patient_appointments(patient_id, appointments)

            elif choice == "4":
                if change_service is None:
                    print("Appointment change service is unavailable.")
                    continue

                view_patient_appointments(patient_id, appointments)
                appointment_id = input(
                    "\nEnter Appointment ID to cancel: "
                ).strip()

                result = change_service.cancel_appointment(
                    appointment_id,
                    "patient",
                    "patient_request",
                    patient_id=patient_id,
                    channel="portal",
                )
                print(result)

            elif choice == "5":
                if change_service is None:
                    print("Appointment change service is unavailable.")
                    continue

                view_patient_appointments(patient_id, appointments)
                view_available_slots(slots)
                appointment_id = input(
                    "\nEnter Appointment ID to reschedule: "
                ).strip()
                new_slot_id = input("Enter the new Slot ID: ").strip()
                result = change_service.reschedule_appointment(
                    appointment_id,
                    patient_id,
                    new_slot_id,
                    "portal",
                )
                print(result)

            elif choice == "6":
                print("Logged out successfully.")
                break

            elif choice == "7":
                if waitlist is None:
                    print("Waitlist service is unavailable.")
                    continue

                offers = waitlist.get_offers_for_patient(patient_id)
                if not offers:
                    print("You have no active waitlist offers.")
                    continue

                for offer in offers:
                    offered_slot = next(
                        (
                            slot
                            for slot in slots
                            if slot.slot_id == offer.offered_slot_id
                        ),
                        None,
                    )
                    if offered_slot is None:
                        raise ValueError(
                            f"Offered slot {offer.offered_slot_id} was not found."
                        )

                    print(
                        f"Offer {offer.entry_id}: slot {offered_slot.slot_id} "
                        f"at {offered_slot.start_at}; expires at "
                        f"{offer.offer_expires_at}."
                    )
                    answer = input("Accept this offer? (y/n): ").strip().lower()
                    if answer not in {"y", "yes"}:
                        continue

                    appointment = waitlist.accept_offer(
                        offer.entry_id,
                        offered_slot.slot_id,
                    )
                    schedule_reminder(
                        appointment["appt_id"],
                        offered_slot.start_at.date(),
                        offered_slot.start_at.time(),
                        reminder_queue,
                        reminders,
                    )
                    print(
                        "Waitlist offer accepted. Appointment ID:",
                        appointment["appt_id"],
                    )
                    break

            else:
                print("Invalid choice. Please try again.")

        except AppointmentError as error:
            print("Appointment change error:", error)
        except ValueError as error:
            print("Error:", error)
