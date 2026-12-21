import unittest
from datetime import datetime, timedelta
from unittest.mock import MagicMock

from scheduling.jobs.reminder_store import mark_reminder_failed


class TestReminderRetry(unittest.TestCase):

    def setUp(self):
        self.engine = MagicMock()
        self.connection = MagicMock()

        self.engine.begin.return_value.__enter__.return_value = (
            self.connection
        )

    def test_retry_updates_reminder_status(self):

        before = datetime.now()

        mark_reminder_failed(
            self.engine,
            "reminder-1"
        )

        after = datetime.now()

        self.connection.execute.assert_called_once()

        query = self.connection.execute.call_args[0][0]
        params = self.connection.execute.call_args[0][1]

        sql = str(query)

        self.assertIn("attempts + 1 < 3", sql)
        self.assertIn("'queued'", sql)
        self.assertIn("'failed'", sql)

        expected_earliest = before + timedelta(minutes=5)
        expected_latest = after + timedelta(minutes=5)

        self.assertGreaterEqual(
            params["retry_at"],
            expected_earliest
        )

        self.assertLessEqual(
            params["retry_at"],
            expected_latest
        )

        self.assertIn("reminder_id", params)


if __name__ == "__main__":
    unittest.main()