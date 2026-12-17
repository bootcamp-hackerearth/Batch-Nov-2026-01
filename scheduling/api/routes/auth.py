from flask import Blueprint, request, jsonify


def success(token=None, message=None, code: int =200):
    body = {'status': 'success', 'token': token}
    if message:
        body['message'] = message
    return jsonify(body), code

def failure(message: str, code: int = 400):
    return jsonify({
        'status': 'error',
        'message': message
    }), code

auth_bp = Blueprint("auth",__name__)

# api/v1/auth/login?user=admin/patient/provider
@auth_bp.route("/login", methods=["POST"])
def login():
    user_type = request.args.get('user')

    if user_type == "admin":
        return {"Login": "Admin"}
    elif user_type == "patient":
        return {"Login": "Patient"}
    elif user_type == "provider":
        return {"Login":"Provider"}
    else:
        return failure("Invalid User! Use a valid user.\nAllowed Users: admin, patient, provider")