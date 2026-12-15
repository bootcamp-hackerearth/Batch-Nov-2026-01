import os

from scheduling.api import create_app

environment = os.getenv('APP_ENV', "dev")

app = create_app(environment)

celery_app = app.extensions["celery"]

PORT = int(os.getenv('PORT', 5000))


if __name__ == "__main__":
    app.run(debug=True, port=PORT)
    print("Api server running at port:", PORT)