from flask import Blueprint, request

appointment_bp = Blueprint('appointments', __name__)

@appointment_bp.before_request
def log_appointment_request():
    print(f'{request.method} {request.path}')

# api/v1/appointments?patient=<patient_id>?page=?per_page=?
@appointment_bp.route('', methods=['GET'])
def list_appointment():
    patient = request.args.get('patient')
    page = request.args.get('page')
    per_page = request.args.get('per_page')

    
    
    return {'data': []}

@appointment_bp.route('/<int:appointment_id>', methods=['GET'])
def get_appointments(appointment_id: int):
    return {'id': appointment_id}

@appointment_bp.route('', methods=['POST'])
def create_appointment():
    return {'status': 'Trainee created Succesfully', 'status_code': 201}

@appointment_bp.route('/<int:appointment_id>', methods=['PUT'])
def replace_appointment(trainee_id: int):
    return {'id_updated': trainee_id, 'status_code': 200}

@appointment_bp.route('/<int:appointment_id>', methods=['DELETE'])
def delete_appointment(trainee_id: int):
    return {'id_updated': trainee_id, 'status_code': 204}