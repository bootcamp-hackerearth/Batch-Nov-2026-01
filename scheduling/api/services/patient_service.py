from sqlalchemy import select
from sqlalchemy.orm import Session

from scheduling.api.models.patient import Patient


class PatientService:
    def __init__(self, session: Session):
        self.session = session

    def create(self, patient: Patient) -> Patient:
        self.session.add(patient)
        self.session.commit()
        self.session.refresh(patient)
        return patient

    def get(self, patient_id: str) -> Patient | None:
        return self.session.get(Patient, patient_id)

    def get_by_user_id(self, user_id: int) -> Patient | None:
        return self.session.scalar(
            select(Patient).where(Patient.user_id == user_id)
        )

    def list(self) -> list[Patient]:
        return list(self.session.scalars(select(Patient).order_by(Patient.full_name)))

    def update(self, patient_id: str, **values) -> Patient | None:
        patient = self.get(patient_id)
        if patient is None:
            return None
        for key, value in values.items():
            if hasattr(patient, key):
                setattr(patient, key, value)
        self.session.commit()
        self.session.refresh(patient)
        return patient

    def delete(self, patient_id: str) -> bool:
        patient = self.get(patient_id)
        if patient is None:
            return False
        self.session.delete(patient)
        self.session.commit()
        return True
