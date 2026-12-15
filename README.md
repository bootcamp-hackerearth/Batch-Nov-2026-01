# Batch-Nov-2026-01: Patient scheduling & appointment management

> HC-CP-01

## MySQL-backed Celery reminders

The CLI reminder scheduler in `scheduling/domain/reminders.py` keeps reminder state
in memory. The Celery path is separate: it reads due rows from MySQL, claims them
so workers do not send the same row concurrently, and sends email using the
existing `Reminder` implementation. A reminder needs `recipient_email` because
the current database work does not yet include patient/appointment tables to join.

### Setup

1. Install the project dependencies from the repository root:

   ```powershell
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. Start MySQL 8.0.16 or later, then create a database and application user:

   ```sql
   CREATE DATABASE scheduling CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'scheduling_app'@'localhost' IDENTIFIED BY 'replace-this-password';
   GRANT SELECT, INSERT, UPDATE ON scheduling.* TO 'scheduling_app'@'localhost';
   ```

3. Initialize the reminders table:

   ```powershell
   mysql -u root -p scheduling < scheduling\scripts\init_reminders.sql
   ```

   The table stores the reminder class fields (`reminder_id`, `appt_id`,
   `channel`, `scheduled_at`, `appointment_at`, `sent_at`, `status`, and
   `attempts`), plus `recipient_email` for delivery and `claimed_at` for safe
   recovery if a worker stops while processing.

4. Copy `.env.example` to `.env` and set `DATABASE_URL`, the email credentials,
   and the Celery broker/backend. The example uses a local RabbitMQ broker and
   Celery's RPC result backend. Use a URL-encoded password if it contains URL
   reserved characters.

5. Start RabbitMQ, then from the repository root run the worker and beat
   scheduler (PowerShell):

   ```powershell
   $env:PYTHONPATH = "$PWD;$PWD\scheduling"
   celery -A run:celery_app worker --beat --pool=solo --loglevel=INFO
   ```

   Beat invokes `process_due_reminders` every 60 seconds. For production, run
   the worker and beat as separate managed processes.

6. When a booking is created, persist a reminder using
   `scheduling.jobs.reminder_store.insert_reminder`. For example:

   ```python
   from datetime import timedelta

   from scheduling.jobs.reminder_store import insert_reminder

   appointment_at = booked_slot.start_at
   insert_reminder(
       appt_id=appointment["appt_id"],
       scheduled_at=appointment_at - timedelta(hours=24),
       appointment_at=appointment_at,
       recipient_email=patient.email,
   )
   ```

   Call `cancel_reminders_for_appointment(appt_id)` when an appointment is
   cancelled or moved, then insert a reminder for its new time after a
   reschedule. The existing in-memory `Scheduler` is not automatically switched
   to MySQL; avoid running both delivery paths for the same booking.

`process_due_reminders` marks expected delivery errors as `failed` and increments
`attempts`, matching the current scheduler's one-attempt behavior. Rows left in
`sending` after a worker crash become eligible for reclaim after 15 minutes. This
is at-least-once delivery: if email is accepted but the worker crashes before
recording `sent`, that reminder can be sent again when reclaimed.

# Problem Statement

Appointment booking is fragmented across phone, walk-in and portal channels, with no single view of
provider availability. Overbooking, double-booking and high no-show rates waste clinician capacity and delay
care.


