import os
import atexit

from apscheduler.schedulers.background import BackgroundScheduler

from scheduling.api import create_app
from scheduling.jobs.tasks.reminder_tasks import process_due_reminders
from scheduling.jobs.tasks.waitlist_tasks import process_expired_offers


environment = "dev"

app = create_app(environment)

PORT = 5000
DEBUG = True


def start_scheduler():

    scheduler = BackgroundScheduler()

    # Process appointment reminders every 60 seconds
    scheduler.add_job(
        func=process_due_reminders,
        trigger="interval",
        seconds=60,
        id="appointment_reminders",
        max_instances=1,
        coalesce=True,
        replace_existing=True
    )

    # Process expired waitlist offers every 60 seconds
    scheduler.add_job(
        func=process_expired_offers,
        trigger="interval",
        seconds=60,
        id="waitlist_expiry",
        max_instances=1,
        coalesce=True,
        replace_existing=True
    )

    scheduler.start()

    print("Background scheduler started successfully!")

    return scheduler


if __name__ == "__main__":

    # Prevent duplicate schedulers when Flask debug reloader is enabled
    if (
        not DEBUG
        or os.environ.get("WERKZEUG_RUN_MAIN") == "true"
    ):
        scheduler = start_scheduler()
        atexit.register(lambda: scheduler.shutdown(wait=False))

    app.run(debug=DEBUG, port=PORT)