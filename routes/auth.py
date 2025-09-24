from flask import Blueprint, request, jsonify, current_app
from werkzeug.security import generate_password_hash, check_password_hash
from models import User, db
from flask_jwt_extended import create_access_token, jwt_required, get_jwt_identity
import re
import logging

logger = logging.getLogger(__name__)

auth_bp = Blueprint('auth', __name__)

def is_valid_email(email):
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return re.match(pattern, email) is not None

@auth_bp.route('/register', methods=['POST'])
def register():
    """Register a new user."""
    data = request.get_json()
    username = data.get('username', '').strip()
    email = data.get('email', '').strip()
    password = data.get('password')

    if not username or not email or not password:
        return jsonify({'msg': 'Username, email, and password required'}), 400

    if len(username) < 3 or len(username) > 80:
        return jsonify({'msg': 'Username must be between 3 and 80 characters'}), 400

    if len(password) < 8:
        return jsonify({'msg': 'Password must be at least 8 characters long'}), 400

    if not is_valid_email(email):
        return jsonify({'msg': 'Invalid email format'}), 400

    if User.query.filter_by(username=username).first():
        return jsonify({'msg': 'Username already exists.'}), 400

    if User.query.filter_by(email=email).first():
        return jsonify({'msg': 'Email already in use.'}), 400

    user = User()
    user.username = username
    user.email = email
    user.password_hash = generate_password_hash(password)
    db.session.add(user)
    db.session.commit()

    return jsonify({'msg': 'User created successfully'}), 201


@auth_bp.route('/login', methods=['POST'])
def login():
    """Authenticate user and return JWT access token."""
    data = request.get_json()
    username = data.get('username', '').strip()
    password = data.get('password')

    user = User.query.filter_by(username=username).first()

    if not user or not check_password_hash(user.password_hash, password):
        logger.warning("Failed login attempt for username: %s", username)
        return jsonify({'msg': 'Invalid credentials'}), 401
    
    if user.id is None:
        logger.error("User has no ID! This should never happen.")
        return jsonify({'msg': 'Internal server error'}), 500

    access_token = create_access_token(identity=str(user.id))
    return jsonify(access_token=access_token), 200

@auth_bp.route('/profile', methods=['GET'])
@jwt_required()
def profile():
    """Get the profile of the current user."""
    current_user_id = get_jwt_identity()
    from models import db
    user = db.session.get(User, current_user_id)
    if not user:
        return jsonify({'msg': 'User not found'}), 404
    return jsonify({
        'id': user.id,
        'username': user.username,
        'email': user.email,
    }), 200