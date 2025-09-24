# test_socket_client.py
import socketio
import requests
import json
import time

# --- Configuration ---
# Replace with your actual API base URL
API_BASE_URL = "http://localhost:5000/api"
# Replace with valid test user credentials
TEST_USERNAME = "testuser"
TEST_PASSWORD = "securepass123" # Must be >= 8 chars
# --- End Configuration ---

# --- Helper: Get JWT Token ---
def get_jwt_token(username, password):
    login_url = f"{API_BASE_URL}/auth/login"
    payload = {"username": username, "password": password}
    headers = {"Content-Type": "application/json"}

    try:
        response = requests.post(login_url, data=json.dumps(payload), headers=headers)
        response.raise_for_status() # Raise an exception for bad status codes
        data = response.json()
        return data.get("access_token")
    except requests.exceptions.RequestException as e:
        print(f"Error logging in: {e}")
        print(f"Response Text: {response.text if response else 'No response'}")
        return None
    except json.JSONDecodeError as e:
        print(f"Error decoding login response JSON: {e}")
        print(f"Response Text: {response.text}")
        return None

# --- Socket.IO Client Setup ---
# Use the same JWT token for authentication
token = get_jwt_token(TEST_USERNAME, TEST_PASSWORD)

if not token:
    print("Failed to obtain JWT token. Exiting.")
    exit(1)

print(f"Obtained JWT Token: {token}...") # Print part of token for confirmation

# Create a Socket.IO client instance
# Use the correct transport and pass the token in the header
sio = socketio.Client(logger=True, engineio_logger=True) # Enable logging for debugging

# --- Event Handlers ---

@sio.event
def connect():
    print("✅ Connected to the Socket.IO server!")

@sio.event
def connect_error(data):
    print("❌ Connection failed!", data)

@sio.event
def disconnect():
    print("🔌 Disconnected from the server.")

# Listen for the confirmation event we added
@sio.on('connection_confirmed')
def on_connection_confirmed(data):
    print("📬 Connection Confirmed by Server:", data)

# Listen for task updates
@sio.on('task_updated')
def on_task_updated(data):
    print("🔔 Task Update Received:", json.dumps(data, indent=2))

# --- Main Execution ---
if __name__ == '__main__':
    try:
        # Connect to the server with the JWT token in the Authorization header
        sio.connect(
            'http://localhost:5000', # Match your Flask app's host/port
            headers={'Authorization': f'Bearer {token}'},
            transports=['websocket'], # Prefer WebSocket transport
            wait_timeout=10 # Timeout for initial connection
        )
        print("🔗 Waiting for events... Perform actions in another terminal or script.")
        print("     - Create a task via POST /api/tasks")
        print("     - Update a task via PUT /api/tasks/<id>")
        print("     - Delete a task via DELETE /api/tasks/<id>")
        print("     - You should see '🔔 Task Update Received' messages here.")
        print("Press Ctrl+C to exit.")

        # Keep the script running to listen for events
        sio.wait()

    except Exception as e:
        print(f"💥 Error running Socket.IO client: {e}")
