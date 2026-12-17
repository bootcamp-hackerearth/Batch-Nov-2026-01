import unittest
import os

from pathlib import Path
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier
from unittest.mock import patch

from dotenv import load_dotenv
from sqlalchemy import create_engine, text, select, func
from sqlalchemy.orm import sessionmaker

from scheduling.database.base import Base
from scheduling.database.models import Patient, Provider, Slot, Appointment
from scheduling.api import create_app
import scheduling.api.routes.appointments as appointment_routes


# Load test database configuration
PROJECT_ROOT = Path(__file__).resolve().parents[3]
load_dotenv(PROJECT_ROOT / ".env")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured.")

# Create separate test database engine
test_engine = create_engine(
    TEST_DATABASE_URL,
    pool_pre_ping=True
)

TestSessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=test_engine
)


class TestConcurrentBooking(unittest.TestCase):

    @classmethod
    def setUpClass(cls):

        # Safety check: never run against the development database
        with test_engine.connect() as connection:
            database_name = connection.execute(
                text("SELECT DATABASE()")
            ).scalar()

        if database_name != "scheduling_test":
            raise RuntimeError(
                f"Wrong database: {database_name}. "
                "Expected scheduling_test."
            )

        Base.metadata.create_all(bind=test_engine)

        cls.app = create_app("test")
        cls.app.config["TESTING"] = True

    def setUp(self):

        # Clear previous test data
        with TestSessionLocal() as session:
            session.query(Appointment).delete()
            session.query(Slot).delete()
            session.query(Patient).delete()
            session.query(Provider).delete()
            session.commit()

            # Create provider
            provider = Provider(
                provider_id="PROV001",
                name="Test Provider",
                specialty="General Medicine",
                active=True
            )

            # Create patients
            patient1 = Patient(
                patient_id="PAT001",
                full_name="Test Patient One",
                no_show_count_12m=0
            )

            patient2 = Patient(
                patient_id="PAT002",
                full_name="Test Patient Two",
                no_show_count_12m=0
            )

            # Create one available slot
            start_time = datetime.now() + timedelta(days=2)

            slot = Slot(
                slot_id="SLOT001",
                provider_id="PROV001",
                start_at=start_time,
                end_at=start_time + timedelta(minutes=15),
                status="open"
            )

            session.add_all([
                provider,
                patient1,
                patient2,
                slot
            ])

            session.commit()

    def test_two_users_book_same_slot(self):

        start_together = Barrier(2)

        def make_booking(patient_id, idempotency_key):

            start_together.wait()

            with self.app.test_client() as client:

                response = client.post(
                    "/api/v1/appointments",
                    json={
                        "patient_id": patient_id,
                        "slot_id": "SLOT001",
                        "type": "new",
                        "channel": "portal"
                    },
                    headers={
                        "Idempotency-Key": idempotency_key
                    }
                )

                return response.status_code

        # Route uses the separate test database session
        with patch.object(
            appointment_routes,
            "SessionLocal",
            TestSessionLocal
        ):

            with ThreadPoolExecutor(max_workers=2) as executor:

                results = list(executor.map(
                    lambda values: make_booking(
                        values[0],
                        values[1]
                    ),
                    [
                        ("PAT001", "KEY001"),
                        ("PAT002", "KEY002")
                    ]
                ))

        # Exactly one request should succeed
        self.assertEqual(results.count(201), 1)

        # The other request should receive a conflict
        self.assertEqual(results.count(409), 1)

        # Verify database contains only one appointment
        with TestSessionLocal() as session:

            appointment_count = session.scalar(
                select(func.count()).select_from(Appointment)
            )

            slot = session.get(Slot, "SLOT001")

            self.assertEqual(appointment_count, 1)
            self.assertEqual(slot.status, "booked")


if __name__ == "__main__":
    unittest.main()