# tests/test_sockets.py
import pytest
from flask_socketio import SocketIOTestClient
# Import models if needed for direct DB checks
from models import User, Task, TaskStatus, db as _db, socketio

def test_socketio_connect_success(client, sample_user, auth_token):
    """Test successful Socket.IO connection with valid JWT."""
    # Use Flask-SocketIO's built-in test client
    # It automatically handles the connection handshake
    socketio_test_client = socketio.test_client(app=client.application, headers={'Authorization': f'Bearer {auth_token}'})

    # The client should connect successfully
    assert socketio_test_client.is_connected() == True

    # Check for the confirmation event (if your handle_connect emits one)
    # Example: if your @socketio.on('connect') handler emits 'connection_confirmed':
    # received_events = socketio_test_client.get_received()
    # assert len(received_events) >= 1
    # connection_confirmed_event = None
    # for event in received_events:
    #     if event['name'] == 'connection_confirmed':
    #         connection_confirmed_event = event
    #         break
    # assert connection_confirmed_event is not None
    # assert connection_confirmed_event['args'][0]['msg'] == 'Successfully connected'
    # assert connection_confirmed_event['args'][0]['user_id'] == str(sample_user.id) # Check user ID if sent

    socketio_test_client.disconnect()
    assert socketio_test_client.is_connected() == False


def test_socketio_connect_fail_invalid_token(client):
    """Test Socket.IO connection fails with invalid JWT."""
    socketio_test_client = socketio.test_client(app=client.application, headers={'Authorization': 'Bearer invalid.token.here'})

    # Depending on how your handle_connect handles auth failure, it might disconnect immediately
    # or not connect at all. Check the client's state.
    # Often, the test client will show as not connected if authentication fails during connect.
    # If it disconnects quickly, is_connected might be False.
    # You might also check for specific disconnect reasons if your server emits them.
    # For simplicity, we'll assert it's not connected.
    # assert socketio_test_client.is_connected() == False # This might work
    # Or, check if it got disconnected shortly after attempting
    # A more robust way is to check the connect_error event if one is emitted.
    # Let's assume the connection fails and the client reflects that.
    # If your server explicitly emits an error or disconnects, you can check for those events too.

    # Example check for disconnect event (if your server logic emits one on auth fail)
    # received_events = socketio_test_client.get_received()
    # disconnect_event_found = any(event['name'] == 'disconnect' for event in received_events)
    # assert disconnect_event_found or not socketio_test_client.is_connected()

    # A common outcome of auth failure is the client not being connected.
    assert socketio_test_client.is_connected() == False

    # No need to call disconnect() explicitly if it failed to connect


def test_socketio_task_created_event(client, auth_token, sample_user, app):
    """Test that 'task_updated' event is emitted on task creation."""
    socketio_test_client = socketio.test_client(app=client.application, headers={'Authorization': f'Bearer {auth_token}'})
    assert socketio_test_client.is_connected() == True

    # Clear any events received during connect
    socketio_test_client.get_received()

    # --- Perform action that triggers the event ---
    # Create a task via the API (authenticated)
    task_data = {'title': 'SocketIO Test Task', 'description': 'For testing events'}
    response = client.post('/api/tasks/', json=task_data, headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 201
    created_task_data = response.get_json()
    task_id = created_task_data['id']
    # --- End Action ---

    # --- Check for the emitted event ---
    received_events = socketio_test_client.get_received()
    # Filter for the specific event we are interested in
    task_updated_events = [e for e in received_events if e['name'] == 'task_updated']

    assert len(task_updated_events) == 1
    event_data = task_updated_events[0]['args'][0] # Get the data payload

    assert event_data['action'] == 'created'
    assert event_data['task']['id'] == task_id
    assert event_data['task']['title'] == task_data['title']
    assert event_data['task']['description'] == task_data['description']
    assert event_data['task']['user_id'] == sample_user.id
    # --- End Check ---

    socketio_test_client.disconnect()


def test_socketio_task_updated_event(client, auth_token, sample_user, app):
    """Test that 'task_updated' event is emitted on task update."""
    # 1. Create a task first (via DB or API)
    with app.app_context():
        task = Task(title='Task to Update via SocketIO', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    socketio_test_client = socketio.test_client(app=client.application, headers={'Authorization': f'Bearer {auth_token}'})
    assert socketio_test_client.is_connected() == True
    socketio_test_client.get_received() # Clear events from connect

    # 2. Update the task via the API
    update_data = {'status': 'completed'}
    response = client.put(f'/api/tasks/{task_id}', json=update_data, headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200

    # 3. Check for the event
    received_events = socketio_test_client.get_received()
    task_updated_events = [e for e in received_events if e['name'] == 'task_updated']
    assert len(task_updated_events) == 1
    event_data = task_updated_events[0]['args'][0]

    assert event_data['action'] == 'updated'
    assert event_data['task']['id'] == task_id
    assert event_data['task']['status'] == update_data['status']
    assert 'old_status' in event_data
    assert 'new_status' in event_data
    assert event_data['new_status'] == update_data['status']

    socketio_test_client.disconnect()


def test_socketio_task_deleted_event(client, auth_token, sample_user, app):
    """Test that 'task_updated' event is emitted on task deletion."""
    # 1. Create a task first
    with app.app_context():
        task = Task(title='Task to Delete via SocketIO', user_id=sample_user.id, status=TaskStatus.PENDING)
        _db.session.add(task)
        _db.session.commit()
        task_id = task.id

    socketio_test_client = socketio.test_client(app=client.application, headers={'Authorization': f'Bearer {auth_token}'})
    assert socketio_test_client.is_connected() == True
    socketio_test_client.get_received() # Clear events

    # 2. Delete the task via the API
    response = client.delete(f'/api/tasks/{task_id}', headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200

    # 3. Check for the event
    received_events = socketio_test_client.get_received()
    task_updated_events = [e for e in received_events if e['name'] == 'task_updated']
    assert len(task_updated_events) == 1
    event_data = task_updated_events[0]['args'][0]

    assert event_data['action'] == 'deleted'
    assert event_data['task_id'] == task_id

    socketio_test_client.disconnect()

# Add more tests for different scenarios (e.g., unauthorized user actions triggering no events
# if your logic ensures that) or edge cases in event data.
