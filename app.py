import eventlet
eventlet.monkey_patch()

import os
import logging
# Import socketio from models - this is the key change
from models import socketio, join_room, emit, disconnect, leave_room
from config import Config
# Remove redundant imports if you are using socketio from models
# from flask_socketio import SocketIO, join_room, emit, disconnect, leave_room
from flask_cors import CORS

from flask_jwt_extended import JWTManager, verify_jwt_in_request, get_jwt_identity
from flask_migrate import Migrate
from models import db
from flask import Flask, request, session
# Import JWTExtendedException
from flask_jwt_extended.exceptions import JWTExtendedException

# Extensions
migrate = Migrate()
jwt = JWTManager()
# Initialize Limiter

logging.basicConfig(level=logging.INFO)

def create_app():
    app = Flask(__name__)
    app.config.from_object(Config)

    # Initialise extensions
    db.init_app(app)
    migrate.init_app(app, db)
    jwt.init_app(app)
    # Initialize CORS
    CORS(app)
    # Initialize Limiter with app
    # Initialize socketio with app (using the instance from models)
    socketio.init_app(app)


    @socketio.on('connect')
    def handle_connect():
        try:
            verify_jwt_in_request()
            current_user_id = get_jwt_identity()
            # Store user_id in session for use in disconnect
            session['user_id'] = current_user_id
            room_name = f'user_{current_user_id}'
            join_room(room_name)
            logging.info("User %s connected to room %s", current_user_id, room_name)

            # Emit confirmation back to the specific client
            socketio.emit('connection_confirmed', {
                'msg': 'Successfully connected',
                'user_id': current_user_id,
                'room': room_name
            }, to=request.sid)
        except JWTExtendedException as e:
            logging.warning("JWT authentication failed: %s", str(e))
            disconnect()
        except Exception as e:
            # Use logging instead of print
            logging.error("Unexpected connection error: %s", str(e))
            disconnect()

    @socketio.on('disconnect')
    def handle_disconnect():
        # Get user_id from session (more reliable here)
        user_id = session.get('user_id')
        if user_id:
            room_name = f'user_{user_id}'
            # leave_room is optional if rooms are automatically cleaned up, but good practice
            leave_room(room_name)
            logging.info("User %s disconnected from room %s", user_id, room_name)
        else:
             logging.info("Unknown user disconnected")


    # Register blueprints
    from routes.auth import auth_bp
    from routes.tasks import tasks_bp

    app.register_blueprint(auth_bp, url_prefix='/api/auth')
    app.register_blueprint(tasks_bp, url_prefix='/api/tasks')

    return app

# Ensure db.create_all runs only once, typically during development
# For production, use migrations (flask db upgrade)
if __name__ == '__main__':
    flask_app = create_app()

    port = int(os.environ.get('PORT', 8000))

    # Uncomment for development only to auto-create tables
    # with flask_app.app_context():
    #     db.create_all()

    socketio.run(flask_app, debug=True, host='0.0.0.0', port=port)
