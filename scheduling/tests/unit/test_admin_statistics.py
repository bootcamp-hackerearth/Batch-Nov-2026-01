import unittest
from unittest.mock import patch, MagicMock

from scheduling.api import create_app


class TestAppointmentStatistics(unittest.TestCase):

    def setUp(self):
        self.app = create_app("dev")
        self.client = self.app.test_client()

    @patch("scheduling.api.routes.admin.SessionLocal")
    def test_statistics_success(self, mock_session_local):

        mock_db = MagicMock()
        mock_session_local.return_value = mock_db

        mock_db.query.return_value.scalar.return_value = 10

        mock_db.query.return_value.group_by.return_value.all.side_effect = [
            [("booked", 10)],
            [("new", 4), ("follow_up", 3), ("procedure", 3)],
            [("portal", 3), ("app", 3), ("phone", 2), ("walk_in", 2)]
        ]

        mock_db.query.return_value.join.return_value.join.return_value.group_by.return_value.all.return_value = [
            ("PR2001", "Dr. James Anderson", 2),
            ("PR2002", "Dr. Sarah Williams", 2),
            ("PR2003", "Dr. Robert Thomas", 2),
            ("PR2004", "Dr. Emily Johnson", 2),
            ("PR2005", "Dr. David Kumar", 2)
        ]

        response = self.client.get(
            "/api/v1/admin/appointment-statistics"
        )

        self.assertEqual(response.status_code, 200)

        data = response.get_json()

        self.assertEqual(data["status"], "success")
        self.assertEqual(
            data["statistics"]["total_appointments"], 10
        )
        self.assertEqual(
            data["statistics"]["by_status"]["booked"], 10
        )
        self.assertEqual(
            data["statistics"]["by_type"]["new"], 4
        )
        self.assertEqual(
            len(data["statistics"]["by_provider"]), 5
        )

        mock_db.close.assert_called_once()

    @patch("scheduling.api.routes.admin.SessionLocal")
    def test_statistics_database_error(self, mock_session_local):

        mock_db = MagicMock()
        mock_session_local.return_value = mock_db

        mock_db.query.side_effect = Exception(
            "Database connection error"
        )

        response = self.client.get(
            "/api/v1/admin/appointment-statistics"
        )

        self.assertEqual(response.status_code, 500)

        data = response.get_json()

        self.assertEqual(data["status"], "error")

        mock_db.rollback.assert_called_once()
        mock_db.close.assert_called_once()


if __name__ == "__main__":
    unittest.main()