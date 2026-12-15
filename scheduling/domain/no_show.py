import logging
from datetime import datetime, timedelta


NO_SHOW_GRACE_MINUTES = 15
NO_SHOW_CONFIRM_THRESHOLD = 3

logger = logging.getLogger(__name__)


class NoShowHandler:
    def __init__(self, appointments, slots, patients, scheduler=None):
        self.appointments = appointments
        self.slots = slots
        self.patients = patients
        self.scheduler = scheduler

    def _get_slot(self, slot_id):
        slot = next((item for item in self.slots if item.slot_id == slot_id), None)
        if slot is None:
            raise ValueError(f"Slot {slot_id} was not found.")
        return slot

    def _cancel_pending_reminders(self, appt_id):
        if self.scheduler is not None:
            return self.scheduler.cancel_reminders_for_appointment(appt_id)
        return 0

    def mark_no_shows(self, now=None):
        now = now if now is not None else datetime.now()
        marked = []

        for appt_id, appointment in self.appointments.items():
            if appointment["status"] != "booked":
                continue

            slot = self._get_slot(appointment["slot_id"])
            if now < slot.end_at + timedelta(minutes=NO_SHOW_GRACE_MINUTES):
                continue

            patient_id = appointment["patient_id"]
            if patient_id not in self.patients:
                raise ValueError(f"Patient {patient_id} was not found.")

            appointment["status"] = "no_show"
            slot.status = "open"
            self._cancel_pending_reminders(appt_id)
            marked.append(appointment)
            logger.info("Appointment %s marked as a no-show.", appt_id)

        for patient_id in {appointment["patient_id"] for appointment in marked}:
            self.count_no_shows(patient_id, now)

        return marked

    def count_no_shows(self, patient_id, now=None):
        patient = self.patients.get(patient_id)
        if patient is None:
            raise ValueError(f"Patient {patient_id} was not found.")

        now = now if now is not None else datetime.now()
        one_year_ago = now - timedelta(days=365)
        count = 0

        for appointment in self.appointments.values():
            if (
                appointment["patient_id"] != patient_id
                or appointment["status"] != "no_show"
            ):
                continue

            slot = self._get_slot(appointment["slot_id"])
            if one_year_ago <= slot.start_at <= now:
                count += 1

        patient.no_show_count_12m = count
        return count

    def needs_staff_confirmation(self, patient_id, now=None):
        return self.count_no_shows(patient_id, now) >= NO_SHOW_CONFIRM_THRESHOLD

    def is_no_show(self, appt_id):
        appointment = self.appointments.get(appt_id)
        if appointment is None:
            raise ValueError(f"Appointment {appt_id} was not found.")
        return appointment["status"] == "no_show"
