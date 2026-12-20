from celery import Celery, Task

def celery_init_app(flask_app):

    class FlaskTask(Task):
        def __call__(self, *args, **kwargs):
            with flask_app.app_context():
                return self.run(*args, **kwargs)

    celery_app = Celery(
        flask_app.import_name,
        task_cls=FlaskTask,
        include=[
            "scheduling.jobs.tasks.reminder_tasks",
            "scheduling.jobs.tasks.sms_tasks",
            "scheduling.jobs.tasks.email_tasks"
        ],
    )

    celery_app.config_from_object(flask_app.config["CELERY"])

    celery_app.set_default()

    flask_app.extensions["celery"] = celery_app


    return celery_app