# seed -> fills the memory with demo data
import os
from datetime import datetime, timedelta
from domain.slots import Slot
from domain.provider import Provider
from domain.patient import Patient

def create_sample_providers():

    sample_providers = [
        Provider(
            "P101",
            "Anthony",
            "Physician",
            "C001",
            True
        ),
        Provider(
            "P102",
            "Shine",
            "Dentist",
            "C002",
            True
        ),
        Provider(
            "P103",
            "Jane",
            "Pediatrics",
            "C003",
            True
        )
    ]

    providers_final = { sample_provider.provider_id:sample_provider for sample_provider in sample_providers}

    return providers_final


def create_sample_patients():
    demo_email = os.getenv("DEMO_RECEIPIENT_EMAIL")
    sample_patients = [
        Patient(
            "Asj",
            datetime.strptime("2004-10-11", "%Y-%m-%d"),
            1122333455,
            demo_email  # an existing email
        )
    ]

    patients_final = {sample_patient.patient_id:sample_patient for sample_patient in sample_patients}
    return patients_final

def create_demo_state(want_providers=True, want_patients = True):
    current_time = datetime.now()
    return {
        "patients": create_sample_patients() if want_patients else {},
        "providers": create_sample_providers() if want_providers else {},
        "appointments": {},
        "idempotency_records": {},
        "reminder_queue": [],               # Stores queued reminder ids
        "reminders": {},                    # Stores each reminder reminder_id -> Reminder object
        "slots": [
            Slot(
                provider_id="P101",
                start_at=current_time + timedelta(days=1),
                end_at=current_time + timedelta(days=1, minutes=15),
                status="open"
            ),
            
            Slot(
                provider_id="P102",
                start_at=current_time + timedelta(days=2),
                end_at=current_time + timedelta(days=2, minutes=15),
                status="open"
            ),
            Slot(
                provider_id="P103",
                start_at=current_time + timedelta(days=3),
                end_at=current_time + timedelta(days=3, minutes=15),
                status="open"
            ),
            Slot(
                provider_id="P101",
                start_at=current_time + timedelta(days=4),
                end_at=current_time + timedelta(days=4, minutes=15),
                status="open"
            )

        ]
    }


if __name__ == "__main__":
    print(create_sample_providers())