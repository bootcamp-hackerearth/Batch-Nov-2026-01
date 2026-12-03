from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from uuid import uuid4
import json
from pathlib import Path


class AppointmentError(Exception):
    pass

@dataclass
class Slot:
    slot_id: str
    start_at: datetime
    status: str = "open"


@dataclass
class Appointment:
    appt_id: str
    patient_id: str
    slot_id: str
    status: str = "booked"


@dataclass
class AuditLog:
    log_id: str
    appt_id: str
    action: str
    actor_type: str
    reason: str
    timestamp: str


class AppointmentChangeService:

    PATIENT_CHANNELS = ("portal", "app")

    STAFF_REASONS = (
        "patient_request",
        "provider_unavailable",
        "clinical_change",
        "other"
    )

    def __init__(self):
        self.slots = {}
        self.appointments = {}
        self.audit_logs = []

        self.audit_file = Path("audit_logs.json")

  

    def add_slot(self, slot):
        self.slots[slot.slot_id] = slot

    def add_appointment(self, appointment):
        self.appointments[appointment.appt_id] = appointment

        if appointment.slot_id in self.slots:
            self.slots[appointment.slot_id].status = "booked"


    def get_appointment(self, appt_id):
        appointment = self.appointments.get(appt_id)

        if appointment is None:
            raise AppointmentError("Appointment not found")

        return appointment

  

    def validate_patient_time(self, appointment):
        slot = self.slots.get(appointment.slot_id)

        if slot is None:
            raise AppointmentError("Appointment slot not found")

        current_time = datetime.now(timezone.utc)
        cutoff_time = slot.start_at - timedelta(hours=2)

        if current_time > cutoff_time:
            raise AppointmentError(
                "Patient changes are allowed only at least 2 hours before appointment"
            )


    def validate_patient(self, appointment, patient_id, channel):

        if appointment.patient_id != patient_id:
            raise AppointmentError("You cannot change another patient's appointment")

        if channel not in self.PATIENT_CHANNELS:
            raise AppointmentError("Use portal or app")

        if appointment.status != "booked":
            raise AppointmentError("Only booked appointments can be changed")

        self.validate_patient_time(appointment)

 

    def add_audit_log(self, appt_id, action, actor_type, reason):

        log = AuditLog(
            log_id=str(uuid4()),
            appt_id=appt_id,
            action=action,
            actor_type=actor_type,
            reason=reason,
            timestamp=datetime.now(timezone.utc).isoformat()
        )

        self.audit_logs.append(log)
        self.save_audit_logs()

    def save_audit_logs(self):

        data = [
            {
                "log_id": log.log_id,
                "appt_id": log.appt_id,
                "action": log.action,
                "actor_type": log.actor_type,
                "reason": log.reason,
                "timestamp": log.timestamp
            }
            for log in self.audit_logs
        ]

        self.audit_file.write_text(
            json.dumps(data, indent=4),
            encoding="utf-8"
        )

  

    def cancel_appointment(
        self,
        appt_id,
        actor_type,
        reason,
        patient_id=None,
        channel=None
    ):

        appointment = self.get_appointment(appt_id)

        if appointment.status == "completed":
            raise AppointmentError("Completed appointment cannot be cancelled")

        if appointment.status != "booked":
            raise AppointmentError("Appointment is not active")

        if actor_type == "patient":

            self.validate_patient(
                appointment,
                patient_id,
                channel
            )

        elif actor_type == "staff":

            if reason not in self.STAFF_REASONS:
                raise AppointmentError("Invalid staff cancellation reason")

        else:
            raise AppointmentError("Invalid actor type")

        # Cancel appointment
        appointment.status = "cancelled"

        # Reopen the cancelled slot immediately
        self.slots[appointment.slot_id].status = "open"

        self.add_audit_log(
            appt_id,
            "cancelled",
            actor_type,
            reason
        )

        return "Appointment cancelled successfully"

   

    def reschedule_appointment(
        self,
        appt_id,
        patient_id,
        new_slot_id,
        channel
    ):

        appointment = self.get_appointment(appt_id)

        self.validate_patient(
            appointment,
            patient_id,
            channel
        )

        new_slot = self.slots.get(new_slot_id)

        if new_slot is None:
            raise AppointmentError("New slot not found")

        if new_slot.status != "open":
            raise AppointmentError("New slot is not available")

        current_slot = self.slots.get(appointment.slot_id)

        if current_slot is None:
            raise AppointmentError("Current slot not found")

        old_slot_id = appointment.slot_id

        # Reopen old slot
        current_slot.status = "open"

        # Book new slot
        new_slot.status = "booked"

        # Update the existing appointment
        appointment.slot_id = new_slot_id

        self.add_audit_log(
            appt_id,
            "rescheduled",
            "patient",
            f"Moved from {old_slot_id} to {new_slot_id}"
        )

        return "Appointment rescheduled successfully"

    # -------------------------------------
    # DISPLAY APPOINTMENTS
    # -------------------------------------

    def display_appointments(self):

        for appointment in self.appointments.values():
            print(appointment)

    # -------------------------------------
    # DISPLAY SLOTS
    # -------------------------------------

    def display_slots(self):

        for slot in self.slots.values():
            print(slot)

    # -------------------------------------
    # DISPLAY AUDIT LOGS
    # -------------------------------------

    def display_audit_logs(self):

        for log in self.audit_logs:
            print(log)


def main():

    service = AppointmentChangeService()

    now = datetime.now(timezone.utc)

    # Sample slots
    service.add_slot(
        Slot("S101", now + timedelta(days=2))
    )

    service.add_slot(
        Slot("S102", now + timedelta(days=3))
    )

    # Sample appointment
    service.add_appointment(
        Appointment("A101", "P101", "S101")
    )

    while True:

        print("\n===== F-04 RESCHEDULE AND CANCEL =====")
        print("1. View appointments")
        print("2. View slots")
        print("3. Cancel appointment")
        print("4. Reschedule appointment")
        print("5. View audit logs")
        print("6. Exit")

        choice = input("Enter your choice: ")

        try:

            if choice == "1":
                service.display_appointments()

            elif choice == "2":
                service.display_slots()

            elif choice == "3":

                appt_id = input("Appointment ID: ")
                actor_type = input("Actor (patient/staff): ").lower()
                reason = input("Reason: ")

                if actor_type == "patient":
                    patient_id = input("Patient ID: ")
                    channel = input("Channel (portal/app): ").lower()

                    result = service.cancel_appointment(
                        appt_id,
                        actor_type,
                        reason,
                        patient_id,
                        channel
                    )

                else:
                    result = service.cancel_appointment(
                        appt_id,
                        actor_type,
                        reason
                    )

                print(result)

            elif choice == "4":

                appt_id = input("Appointment ID: ")
                patient_id = input("Patient ID: ")
                new_slot_id = input("New slot ID: ")
                channel = input("Channel (portal/app): ").lower()

                result = service.reschedule_appointment(
                    appt_id,
                    patient_id,
                    new_slot_id,
                    channel
                )

                print(result)

            elif choice == "5":
                service.display_audit_logs()

            elif choice == "6":
                print("Exiting F-04 module")
                break

            else:
                print("Invalid choice")

        except AppointmentError as error:
            print("Error:", error)


if __name__ == "__main__":
    main()
