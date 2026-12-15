from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import uuid4
import json
from pathlib import Path

from domain.booking import validate_slot_for_booking
from domain.reminders import schedule_reminder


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

    def __init__(self, slots=None, appointments=None, waitlist=None, scheduler=None):
        self.slots = slots if slots is not None else {}
        self.appointments = appointments if appointments is not None else {}
        self.audit_logs = []
        self.audit_file = Path("audit_logs.json")
        self.waitlist = waitlist
        self.scheduler = scheduler

    @staticmethod
    def _record_value(record, key):
        if isinstance(record, dict):
            return record.get(key)
        return getattr(record, key, None)

    @staticmethod
    def _set_record_value(record, key, value):
        if isinstance(record, dict):
            record[key] = value
        else:
            setattr(record, key, value)

    def _find_slot(self, slot_id):
        if isinstance(self.slots, dict):
            return self.slots.get(slot_id)
        return next(
            (slot for slot in self.slots if slot.slot_id == slot_id),
            None,
        )

    def _get_slot(self, slot_id, message="Appointment slot not found"):
        slot = self._find_slot(slot_id)
        if slot is None:
            raise AppointmentError(message)
        return slot

    def add_slot(self, slot):
        if isinstance(self.slots, dict):
            self.slots[slot.slot_id] = slot
            return
        if self._find_slot(slot.slot_id) is not None:
            raise AppointmentError("Slot already exists")
        self.slots.append(slot)

    def add_appointment(self, appointment):
        appointment_id = self._record_value(appointment, "appt_id")
        slot_id = self._record_value(appointment, "slot_id")
        slot = self._get_slot(slot_id)
        self.appointments[appointment_id] = appointment
        slot.status = "booked"

    def get_appointment(self, appt_id):
        appointment = self.appointments.get(appt_id)

        if appointment is None:
            raise AppointmentError("Appointment not found")

        return appointment

    def validate_patient_time(self, appointment, current_time=None):
        slot = self._get_slot(
            self._record_value(appointment, "slot_id")
        )
        current_time = current_time if current_time is not None else datetime.now()
        cutoff_time = slot.start_at - timedelta(hours=2)

        if current_time > cutoff_time:
            raise AppointmentError(
                "Patient changes are allowed only at least 2 hours before appointment"
            )

    def validate_patient(
        self,
        appointment,
        patient_id,
        channel,
        current_time=None,
    ):
        if self._record_value(appointment, "patient_id") != patient_id:
            raise AppointmentError("You cannot change another patient's appointment")

        if channel not in self.PATIENT_CHANNELS:
            raise AppointmentError("Use portal or app")

        if self._record_value(appointment, "status") != "booked":
            raise AppointmentError("Only booked appointments can be changed")

        self.validate_patient_time(appointment, current_time)

    def add_audit_log(self, appt_id, action, actor_type, reason):
        log = AuditLog(
            log_id=str(uuid4()),
            appt_id=appt_id,
            action=action,
            actor_type=actor_type,
            reason=reason,
            timestamp=datetime.now().isoformat()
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
        channel=None,
        current_time=None,
    ):
        appointment = self.get_appointment(appt_id)
        current_time = current_time if current_time is not None else datetime.now()
        slot = self._get_slot(
            self._record_value(appointment, "slot_id")
        )

        if self._record_value(appointment, "status") == "completed":
            raise AppointmentError("Completed appointment cannot be cancelled")

        if self._record_value(appointment, "status") != "booked":
            raise AppointmentError("Appointment is not active")

        if actor_type == "patient":
            self.validate_patient(
                appointment,
                patient_id,
                channel,
                current_time,
            )

        elif actor_type == "staff":
            if reason not in self.STAFF_REASONS:
                raise AppointmentError("Invalid staff cancellation reason")

        else:
            raise AppointmentError("Invalid actor type")

        self._set_record_value(appointment, "status", "cancelled")
        self._set_record_value(appointment, "cancelled_reason", reason)
        slot.status = "open"

        if self.scheduler is not None:
            self.scheduler.cancel_reminders_for_appointment(appt_id)
        if self.waitlist is not None:
            self.waitlist.offer_reopened_slot(slot, current_time)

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
        channel,
        current_time=None,
    ):
        appointment = self.get_appointment(appt_id)
        current_time = current_time if current_time is not None else datetime.now()

        self.validate_patient(
            appointment,
            patient_id,
            channel,
            current_time,
        )

        new_slot = self._find_slot(new_slot_id)
        if new_slot is None:
            raise AppointmentError("New slot not found")

        validate_slot_for_booking(new_slot, current_time)
        old_slot_id = self._record_value(appointment, "slot_id")
        current_slot = self._get_slot(old_slot_id, "Current slot not found")

        current_slot.status = "open"
        new_slot.status = "booked"
        self._set_record_value(appointment, "slot_id", new_slot_id)

        if self.scheduler is not None:
            self.scheduler.cancel_reminders_for_appointment(appt_id)
            schedule_reminder(
                appt_id,
                new_slot.start_at.date(),
                new_slot.start_at.time(),
                self.scheduler.reminder_queue,
                self.scheduler.reminders,
            )
        if self.waitlist is not None:
            self.waitlist.offer_reopened_slot(current_slot, current_time)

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
        slots = self.slots.values() if isinstance(self.slots, dict) else self.slots
        for slot in slots:
            print(slot)

    # -------------------------------------
    # DISPLAY AUDIT LOGS
    # -------------------------------------

    def display_audit_logs(self):

        for log in self.audit_logs:
            print(log)


def main():

    service = AppointmentChangeService()

    now = datetime.now()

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
