from functools import wraps

from flask_jwt_extended import (
    JWTManager,
    create_access_token,
    get_jwt,
    get_jwt_identity,
    verify_jwt_in_request,
)

from scheduling.api.errors import ApiError


jwt = JWTManager()


def init_auth(app):
    jwt.init_app(app)


def role_required(*roles):
    def decorator(function):
        @wraps(function)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get("role") not in roles:
                raise ApiError("You do not have permission to perform this action", 403)
            return function(*args, **kwargs)

        return wrapper

    return decorator


def create_user_token(user):
    if isinstance(user, dict):
        user_id = user["user_id"]
        role = user["role"]
        email = user["email"]
    else:
        user_id = user.user_id
        role = user.role
        email = user.email
    return create_access_token(
        identity=str(user_id),
        additional_claims={
            "role": role,
            "email": email,
        },
    )


def current_user_id():
    return get_jwt_identity()


def current_user_role():
    return get_jwt()["role"]
