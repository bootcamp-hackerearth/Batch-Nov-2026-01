import os

# Load environment variables from scheduling/.env
import scheduling.config

from celery import Celery


broker_url = os.getenv("CELERY_BROKER_URL")
result_backend = os.getenv("CELERY_RESULT_BACKEND")

if not broker_url:
    raise RuntimeError("CELERY_BROKER_URL is not configured.")

if not result_backend:
    raise RuntimeError("CELERY_RESULT_BACKEND is not configured.")


celery_app = Celery(
    "scheduling",
    broker=broker_url,
    backend=result_backend,
    include=[
        "scheduling.jobs.tasks.reminder_tasks",
    ],
)


celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="Asia/Kolkata",
    enable_utc=False,
    task_track_started=True,

    beat_schedule={
        "process-appointment-reminders-every-minute": {
            "task": "scheduling.process_due_reminders",
            "schedule": 60.0,
        },
    },
)


if __name__ == "__main__":
    print("Celery application initialized successfully.")