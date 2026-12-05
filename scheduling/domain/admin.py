import os
from domain.provider import manage_providers
from domain.no_show import NoShowHandler
from domain.slots import generate_slots, search_slots, view_available_slots

class Admin:
    _admin_pass = os.getenv("ADMIN_PASSWORD_CLI", "admin@123")

    def __init__(self, patients, providers, slots, appointments, scheduler=None):
        # References to the application's data stores so admin actions see
        # updates made by patient booking and cancellation.
        self.patients = patients
        self.providers = providers
        self.slots = slots
        self.appointments = appointments
        self.no_show_handler = NoShowHandler(
            self.appointments, self.slots, self.patients, scheduler
        )

    def _check_admin_pass(self, given_password: str) -> bool:
        return given_password == self._admin_pass

    def show_admin_menu(self):
        passwd = input("Type your admin password: ")
        if not self._check_admin_pass(passwd):
            print("Admin authentication failed. Password does not match.")
            return

        print("Admin authentication successful.")
        handlers = {
            "1": self._view_schedules,
            "2": self._show_patient_details,
            "3": self._show_appointment_details,
        }

        while True:
            print("\n========== ADMIN MENU ==========")
            print("1 -> View Schedules")
            print("2 -> Show Patient Details")
            print("3 -> Show Appointment Details")
            print("4 -> Manage Providers")
            print("5 -> Manage Slots")
            print("6 -> Exit Admin Menu")
            print("7 -> Mark Eligible No-Shows")

            choice = input("Enter the admin choice: ").strip()
            if choice == "4":
                manage_providers(self.providers)
                continue

            if choice == "5":
                self.manage_slots()
                continue

            if choice == "7":
                self._mark_no_shows()
                continue

            if choice == "6":
                print("Logging out from admin.")
                break

            handler = handlers.get(choice)
            if handler is None:
                print("Please enter a choice from 1 to 7.")
                continue

            handler()

    def _view_schedules(self):
        print("\n--- Schedules ---")
        if not self.slots:
            print("No schedules found.")
            return

        for slot in sorted(self.slots, key=lambda item: item.start_at):
            print(
                f"Slot ID: {slot.slot_id} | Provider ID: {slot.provider_id} | "
                f"Start: {slot.start_at} | End: {slot.end_at} | "
                f"Status: {slot.status}"
            )

    def _mark_no_shows(self):
        marked = self.no_show_handler.mark_no_shows()
        if not marked:
            print("No eligible booked appointments were found.")
            return

        print(f"Marked {len(marked)} appointment(s) as no-show:")
        for appointment in marked:
            patient = self.patients[appointment["patient_id"]]
            print(
                f"Appointment {appointment['appt_id']} | "
                f"Patient {patient.patient_id} | "
                f"No-shows in 12 months: {patient.no_show_count_12m}"
            )

    def manage_slots(self):
        from datetime import date, datetime, time
        from types import SimpleNamespace

        from domain.slots import ALLOWED_SLOT_MINUTES

        while True:
            print("\n--- Slot Management Menu ---")
            print("1 -> List All Slots")
            print("2 -> Generate Slots")
            print("3 -> Search Slots")
            print("4 -> Exit Slot Menu")

            s_ch = input("Enter your choice: ").strip()
            if s_ch == "1":
                view_available_slots(self.slots)
            elif s_ch == "2":
                try:
                    provider_id = input("Provider ID: ").strip()
                    provider = self.providers.get(provider_id)
                    if provider is None:
                        print("Provider not found.")
                        continue
                    if not getattr(provider, "active", True):
                        print("Cannot generate slots for an inactive provider.")
                        continue

                    weekday = int(
                        input("Weekday (1=Monday through 7=Sunday): ").strip()
                    )
                    if weekday not in range(1, 8):
                        raise ValueError("Weekday must be between 1 and 7.")

                    start_time = time.fromisoformat(
                        input("Daily start time (HH:MM): ").strip()
                    )
                    end_time = time.fromisoformat(
                        input("Daily end time (HH:MM): ").strip()
                    )
                    if end_time <= start_time:
                        raise ValueError("End time must be after start time.")

                    slot_minutes = int(input("Slot duration in minutes: ").strip())
                    if slot_minutes not in ALLOWED_SLOT_MINUTES:
                        raise ValueError(
                            "Slot duration must be one of "
                            f"{sorted(ALLOWED_SLOT_MINUTES)}."
                        )

                    effective_from = date.fromisoformat(
                        input("Schedule effective from (YYYY-MM-DD): ").strip()
                    )
                    effective_to = date.fromisoformat(
                        input("Schedule effective to (YYYY-MM-DD): ").strip()
                    )
                    if effective_to < effective_from:
                        raise ValueError(
                            "Effective-to date must not be before effective-from date."
                        )

                    template = SimpleNamespace(
                        provider_id=provider_id,
                        weekday=weekday,
                        start_time=start_time,
                        end_time=end_time,
                        slot_minutes=slot_minutes,
                        effective_from=effective_from,
                        effective_to=effective_to,
                    )
                    generated = generate_slots([template], self.slots)
                except ValueError as error:
                    print(f"Invalid slot details: {error}")
                    continue

                self.slots.extend(generated)
                print(f"Generated {len(generated)} new slot(s).")
                if generated:
                    view_available_slots(generated)
            elif s_ch == "3":
                try:
                    date_from = date.fromisoformat(
                        input("Search from date (YYYY-MM-DD): ").strip()
                    )
                    date_to = date.fromisoformat(
                        input("Search to date (YYYY-MM-DD): ").strip()
                    )
                    if date_to < date_from:
                        raise ValueError("End date must not be before start date.")
                    if (date_to - date_from).days >= 60:
                        raise ValueError(
                            "Search can cover at most 60 calendar days."
                        )
                except ValueError as error:
                    print(f"Invalid search range: {error}")
                    continue

                specialty = input("Speciality (optional): ").strip() or None
                clinic_id = input("Clinic ID (optional): ").strip() or None
                provider_id = input("Provider ID (optional): ").strip() or None

                providers_for_search = [
                    SimpleNamespace(
                        provider_id=provider.provider_id,
                        specialty=getattr(
                            provider,
                            "specialty",
                            getattr(provider, "speciality", None),
                        ),
                        clinic_id=provider.clinic_id,
                    )
                    for provider in self.providers.values()
                    if getattr(provider, "active", True)
                ]
                matching_slots = search_slots(
                    self.slots,
                    providers_for_search,
                    specialty=specialty,
                    clinic_id=clinic_id,
                    provider_id=provider_id,
                    date_from=datetime.combine(date_from, time.min),
                    date_to=datetime.combine(date_to, time.max),
                )
                view_available_slots(matching_slots)
            elif s_ch == "4":
                print("Leaving slot management.")
                break
            else:
                print("Please choose an option from 1 to 4.")

    def _show_patient_details(self):
        patient_id = input(
            "Enter a patient ID (leave blank to list all patients): "
        ).strip()
        patients = list(self.patients.values())
        if patient_id:
            patient = self.patients.get(patient_id)
            if patient is None:
                print("Patient not found.")
                return
            patients = [patient]

        if not patients:
            print("No patients found.")
            return

        for patient in patients:
            print(patient)

    def _show_appointment_details(self):
        appointment_id = input(
            "Enter an appointment ID (leave blank to list all appointments): "
        ).strip()
        appointments = list(self.appointments.values())
        if appointment_id:
            appointment = self.appointments.get(appointment_id)
            if appointment is None:
                print("Appointment not found.")
                return
            appointments = [appointment]

        if not appointments:
            print("No appointments found.")
            return

        slots_by_id = {slot.slot_id: slot for slot in self.slots}
        for appointment in appointments:
            slot = slots_by_id.get(appointment["slot_id"])
            schedule = (
                f"Provider: {slot.provider_id} | Start: {slot.start_at} | "
                f"End: {slot.end_at}"
                if slot is not None
                else f"Slot ID: {appointment['slot_id']} (slot not found)"
            )
            print(
                f"\nAppointment ID: {appointment['appt_id']}\n"
                f"Patient ID: {appointment['patient_id']}\n"
                f"Type: {appointment['type']}\n"
                f"Status: {appointment['status']}\n"
                f"Channel: {appointment['channel']}\n"
                f"Schedule: {schedule}"
            )
