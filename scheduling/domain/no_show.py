from datetime import datetime, timedelta


NO_SHOW_GRACE_MINUTES = 15
NOSHOW_CONFIRM_THRESHOLD = 3
NO_SHOW_LOOKBACK_DAYS = 365


class NoShowHandler:
    def __init__(self, state, scheduler=None):
        self.patients = state["patients"]
        self.slots = state["slots"]
        self.appointments = state["appointments"]
        self.scheduler = scheduler

    def _get_slot(self, slot_id):
        for slot in self.slots:
            if slot.slot_id == slot_id:
                return slot
        raise ValueError("Associated slot not found.")

    def _cancel_pending_reminders(self, appt_id):
        queue = getattr(self.scheduler, "reminder_queue", None)
        if queue is None:
            return

        queue[:] = [
            reminder for reminder in queue
            if not (reminder.appt_id == appt_id and reminder.status == "queued")
        ]

    def mark_no_shows(self, now=None):
        now = now or datetime.now()
        marked = []

        for appointment in self.appointments.values():
            slot = self._get_slot(appointment["slot_id"])
            if (
                appointment["status"] == "booked"
                and now >= slot.end_at + timedelta(minutes=NO_SHOW_GRACE_MINUTES)
            ):
                appointment["status"] = "no_show"
                self._cancel_pending_reminders(appointment["appt_id"])
                marked.append(appointment)

        for patient_id, patient in self.patients.items():
            patient.no_show_count_12m = self.count_no_shows(patient_id, now)

        return marked

    def count_no_shows(self, patient_id, now=None):
        now = now or datetime.now()
        one_year_ago = now - timedelta(days=NO_SHOW_LOOKBACK_DAYS)
        count = 0

        for appointment in self.appointments.values():
            if appointment["patient_id"] != patient_id or appointment["status"] != "no_show":
                continue
            slot = self._get_slot(appointment["slot_id"])
            if one_year_ago <= slot.start_at <= now:
                count += 1

        return count

    def needs_staff_confirmation(self, patient_id, now=None):
        return self.count_no_shows(patient_id, now) >= NOSHOW_CONFIRM_THRESHOLD

    def is_no_show(self, appt_id):
        appointment = self.appointments.get(appt_id)
        if appointment is None:
            raise ValueError("Appointment not found.")
        return appointment["status"] == "no_show"



def needs_staff_confirmation(patient_id, patients):
    """Return True when the patient has at least three no-shows in 12 months."""
    patient = patients.get(patient_id)
    if patient is None:
        raise ValueError("Patient not found.")
    return patient.no_show_count_12m >= NOSHOW_CONFIRM_THRESHOLD
