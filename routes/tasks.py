from flask import Blueprint, request, jsonify
"""
Task routes for Task Manager API
-------------------------------
Provides endpoints for CRUD operations on tasks with real-time notifications.
"""
from flask_jwt_extended import jwt_required, get_jwt_identity
from models import Task, TaskStatus, db, socketio
from datetime import datetime, timezone

tasks_bp = Blueprint('tasks', __name__)


@tasks_bp.route('/', methods=['GET'])
@jwt_required()
def get_tasks():
    """Get all tasks for the current user."""
    current_user_id = get_jwt_identity()
    tasks = Task.query.filter_by(user_id=current_user_id).all()
    return jsonify([task.to_dict() for task in tasks]), 200


@tasks_bp.route('/', methods=['POST'])
@jwt_required()
def create_task():
    """Create a new task for the current user."""
    current_user_id = get_jwt_identity()
    data = request.get_json()

    title = data.get('title')
    description = data.get('description', '')
    status_str = data.get('status', 'pending').lower()

    try:
        status = TaskStatus(status_str)
    except ValueError:
        return jsonify({'msg': f'Invalid status: {status_str}. Valid options: pending, in-progress, completed'}), 400

    if not title:
        return jsonify({'msg': 'Title is required'}), 400

    # Create the task instance
    task = Task()
    task.title = title
    task.description = description
    task.status = status
    task.user_id = current_user_id
    db.session.add(task)
    db.session.commit()

    # Emit real time notifications
    socketio.emit('task_updated', {
        'action': 'created',
        'task': task.to_dict()
    }, to=f'user_{current_user_id}')

    return jsonify(task.to_dict()), 201

@tasks_bp.route('/<int:task_id>', methods=['PUT'])
@jwt_required()
def update_task(task_id):
    """Update a task's status for the current user."""
    current_user_id = get_jwt_identity()
    task = Task.query.filter_by(id=task_id, user_id=current_user_id).first()

    if not task:
        return jsonify({'msg': 'Task not found or unauthorized'}), 404

    data = request.get_json()
    new_status_str = data.get('status')
    if new_status_str:
        try:
            new_status_enum = TaskStatus(new_status_str.lower())
        except ValueError:
            return jsonify({'msg': f'Invalid status: {new_status_str}. Valid options: pending, in-progress, completed'}), 400
        old_status = task.status.value
        task.status = new_status_enum
        task.updated_at = datetime.now(timezone.utc)
        db.session.commit()

        # Emit real time update
        socketio.emit('task_updated', {
            'action': 'updated',
            'task': task.to_dict(),
            'old_status': old_status,
            'new_status': new_status_enum.value
        }, to=f'user_{current_user_id}')

        return jsonify(task.to_dict()), 200

    return jsonify(task.to_dict()), 200

@tasks_bp.route('/<int:task_id>', methods=['DELETE'])
@jwt_required()
def delete_task(task_id):
    """Delete a task for the current user."""
    current_user_id = get_jwt_identity()
    task = Task.query.filter_by(id=task_id, user_id=current_user_id).first()

    if not task:
        return jsonify({'msg': 'Task not found or unauthorized'}), 404

    task_id = task.id
    db.session.delete(task)
    db.session.commit()

    socketio.emit('task_updated', {
        'action': 'deleted',
        'task_id': task_id
    }, to=f'user_{current_user_id}')

    return jsonify({'msg': 'Task deleted'}), 200


