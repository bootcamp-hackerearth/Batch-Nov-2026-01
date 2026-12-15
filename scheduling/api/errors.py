from flask import jsonify
from sqlalchemy.exc import SQLAlchemyError


class ApiError(Exception):
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


def _database_error_details(error: SQLAlchemyError):
    original = getattr(error, "orig", None)
    args = getattr(original, "args", ())
    errno = args[0] if args else None
    message = args[1] if len(args) > 1 else str(error)

    status_by_errno = {
        51403: 403,
        51404: 404,
        51409: 409,
        51422: 422,
        1062: 409,
        1452: 422,
    }
    return status_by_errno.get(errno, 500), message


def register_error_handlers(app):
    @app.errorhandler(ApiError)
    def handle_api_error(error):
        return jsonify({"error": error.message}), error.status_code

    @app.errorhandler(SQLAlchemyError)
    def handle_database_error(error):
        status_code, message = _database_error_details(error)
        app.logger.exception("Database operation failed")
        if status_code == 500:
            message = "Database operation failed"
        return jsonify({"error": message}), status_code
