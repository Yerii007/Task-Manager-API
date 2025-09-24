# tests/test_tasks.py
import pytest
# Import models to interact with the database and test model methods
from models import Task, TaskStatus, db as _db

# --- Tests for POST /api/tasks/ (Create) ---
def test_create_task_success(client, auth_token, sample_user):
    """Test successful creation of a task."""
    task_data = {
        'title': 'Test Task Title',
        'description': 'A detailed description for the test task.',
        'status': 'pending' # String input, should be converted to Enum
    }
    response = client.post('/api/tasks/',
                           json=task_data,
                           headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 201
    data = response.get_json()
    assert data['title'] == task_data['title']
    assert data['description'] == task_data['description']
    assert data['status'] == task_data['status']
    assert data['user_id'] == sample_user.id # Ensure ownership


def test_create_task_unauthorized_no_token(client):
    """Test task creation without a token."""
    task_data = {'title': 'Unauthorized Task'}
    response = client.post('/api/tasks/', json=task_data) # No token
    assert response.status_code == 401


def test_create_task_missing_title(client, auth_token):
    """Test task creation without a required title."""
    task_data = {'description': 'No title provided'}
    response = client.post('/api/tasks/',
                           json=task_data,
                           headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'title is required' in data['msg'].lower()


def test_create_task_invalid_status(client, auth_token):
    """Test task creation with an invalid status."""
    task_data = {'title': 'Bad Status Task', 'status': 'unknown_status'}
    response = client.post('/api/tasks/',
                           json=task_data,
                           headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'invalid status' in data['msg'].lower()

# --- Tests for GET /api/tasks/ (Read List) ---
def test_get_tasks_success(client, auth_token, sample_user, app):
    """Test successful retrieval of user's tasks."""
    # Pre-populate DB with tasks for the user
    with app.app_context():
        task1 = Task(title='Task 1', user_id=sample_user.id, status=TaskStatus.PENDING)
        task2 = Task(title='Task 2', user_id=sample_user.id, status=TaskStatus.COMPLETED)
        _db.session.add_all([task1, task2])
        _db.session.commit()

    response = client.get('/api/tasks/',
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert isinstance(data, list)
    assert len(data) == 2 # Should only get the 2 tasks for this user
    titles = [task['title'] for task in data]
    assert 'Task 1' in titles
    assert 'Task 2' in titles


def test_get_tasks_unauthorized_no_token(client):
    """Test getting tasks without a token."""
    response = client.get('/api/tasks/') # No token
    assert response.status_code == 401

# --- Tests for PUT /api/tasks/<id> (Update) ---
def test_update_task_success_status(client, auth_token, sample_user, app):
    """Test successful update of a task's status."""
    # Create a task first
    with app.app_context():
        task = Task(title='Task to Update', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    update_data = {'status': 'completed'}
    response = client.put(f'/api/tasks/{task_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['status'] == update_data['status']
    # Verify in DB
    with app.app_context():
        # Use Session.get for SQLAlchemy 2.0 compatibility
        updated_task = _db.session.get(Task, task_id)
        assert updated_task is not None
        assert updated_task.status == TaskStatus.COMPLETED


def test_update_task_unauthorized_wrong_user(client, auth_token, sample_user, app):
    """Test updating a task owned by another user."""
    # Create a task for a different user (simulate)
    other_user_id = sample_user.id + 999 # Simple way to get a different ID
    with app.app_context():
        task = Task(title='Someone Else\'s Task', user_id=other_user_id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    update_data = {'status': 'in-progress'}
    response = client.put(f'/api/tasks/{task_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    # Should fail because the task doesn't belong to sample_user
    assert response.status_code == 404 # Or 403, depending on your implementation


def test_update_task_not_found(client, auth_token):
    """Test updating a non-existent task."""
    non_existent_id = 999999
    update_data = {'status': 'completed'}
    response = client.put(f'/api/tasks/{non_existent_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 404


def test_update_task_invalid_status(client, auth_token, sample_user, app):
    """Test updating a task with an invalid status."""
     # Create a task first
    with app.app_context():
        task = Task(title='Task with Bad Status Update', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    update_data = {'status': 'definitely_not_a_status'}
    response = client.put(f'/api/tasks/{task_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 400
    data = response.get_json()
    assert 'invalid status' in data['msg'].lower()


def test_update_task_unauthorized_no_token(client, sample_user, app):
    """Test updating a task without a token."""
    # Create a task first
    with app.app_context():
        task = Task(title='Task No Auth Update', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    update_data = {'status': 'completed'}
    response = client.put(f'/api/tasks/{task_id}', json=update_data) # No token
    assert response.status_code == 401

# --- Tests for DELETE /api/tasks/<id> (Delete) ---
def test_delete_task_success(client, auth_token, sample_user, app):
    """Test successful deletion of a task."""
     # Create a task first
    with app.app_context():
        task = Task(title='Task to Delete', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    response = client.delete(f'/api/tasks/{task_id}',
                             headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['msg'] == 'Task deleted'

    # Verify deletion in DB
    with app.app_context():
        # Use Session.get for SQLAlchemy 2.0 compatibility
        deleted_task = _db.session.get(Task, task_id)
        assert deleted_task is None


def test_delete_task_unauthorized_wrong_user(client, auth_token, sample_user, app):
    """Test deleting a task owned by another user."""
    # Create a task for a different user (simulate)
    other_user_id = sample_user.id + 888
    with app.app_context():
        task = Task(title='Someone Else\'s Task to Delete', user_id=other_user_id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    response = client.delete(f'/api/tasks/{task_id}',
                             headers={'Authorization': f'Bearer {auth_token}'})
    # Should fail because the task doesn't belong to sample_user
    assert response.status_code == 404 # Or 403


def test_delete_task_not_found(client, auth_token):
    """Test deleting a non-existent task."""
    non_existent_id = 888888
    response = client.delete(f'/api/tasks/{non_existent_id}',
                             headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 404


def test_delete_task_unauthorized_no_token(client, sample_user, app):
    """Test deleting a task without a token."""
    # Create a task first
    with app.app_context():
        task = Task(title='Task No Auth Delete', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    response = client.delete(f'/api/tasks/{task_id}') # No token
    assert response.status_code == 401

# Add more tests for edge cases (e.g., updating title/description if your API allows it)
def test_update_task_success_title_and_description(client, auth_token, sample_user, app):

    new_title = "New Title Only"
    update_data = {'title': new_title} # Only title
    response = client.put(f'/api/tasks/{task_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['title'] == new_title
    # Description and status should remain unchanged
    assert data['description'] == 'Description remains'
    assert data['status'] == TaskStatus.IN_PROGRESS.value

    with app.app_context():
        updated_task = _db.session.get(Task, task_id)
        assert updated_task.title == new_title
        assert updated_task.description == 'Description remains'
        assert updated_task.status == TaskStatus.IN_PROGRESS


def test_update_task_success_partial_update_description_only(client, auth_token, sample_user, app):
    """Test successful partial update of a task (only description)."""
    with app.app_context():
        task = Task(
            title='Title stays',
            description='Old description',
            user_id=sample_user.id,
            status=TaskStatus.COMPLETED
        )
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    new_description = "Brand new description!"
    update_data = {'description': new_description} # Only description
    response = client.put(f'/api/tasks/{task_id}',
                          json=update_data,
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    # Title and status should remain unchanged
    assert data['title'] == 'Title stays'
    assert data['description'] == new_description
    assert data['status'] == TaskStatus.COMPLETED.value

    with app.app_context():
        updated_task = _db.session.get(Task, task_id)
        assert updated_task.title == 'Title stays'
        assert updated_task.description == new_description
        assert updated_task.status == TaskStatus.COMPLETED
