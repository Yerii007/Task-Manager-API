# Task Manager API with Real-Time Notifications

A Flask-based REST API that allows authenticated users to create, update, delete and list tasks with **real-time notifications** via WebSockets.

## Features

- User registration and login with JWT authentication
- Create, read, update, delete tasks
- Real-time notifications on task creation, updates, and deletion using Flask-SocketIO
- Users isolated in their own WebSocket rooms
- Password hashing and login rate limiting
- Cross-Origin Resource Sharing (CORS) enabled

## Technology Stack

- Flask
- Flask-SocketIO (WebSockets)
- Flask-JWT-Extended
- Flask-SQLAlchemy & Flask-Migrate
- Eventlet (async worker)
- Flask-Limiter (rate limiting)

## Installation

1. Clone the repository:
```bash
git clone https://github.com/yourusername/task-manager-api.git
cd task-manager-api
```

2. Create and activate a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

4. Set environment variables (example):
```bash
export SECRET_KEY=your_secret_key
export JWT_SECRET_KEY=your_jwt_secret
export DATABASE_URL=sqlite:///app.db
```

5. Initialize the database:
```bash
flask db upgrade
```

6. Run the server with SocketIO support:
```bash
python app.py
# or with gunicorn:
gunicorn -k eventlet -w 1 app:app
```

## API Endpoints

### Auth

- `POST /api/auth/register` – Create a new user (JSON: username, email, password)
- `POST /api/auth/login` – Obtain JWT token (JSON: username, password)
- `GET /api/auth/profile` – Get user profile (JWT required)

### Tasks

- `GET /api/tasks/` – List tasks (JWT required)
- `POST /api/tasks/` – Create task (title, description, status)
- `PUT /api/tasks/<id>` – Update task status (status: pending, in-progress, completed)
- `DELETE /api/tasks/<id>` – Delete task

### WebSockets

Connect to the SocketIO server at `ws://<host>:<port>/socket.io/` with a valid JWT token in the `Authorization` header or query string.  
Upon connect, you’ll join your own room and receive `task_updated` events when tasks are created, updated, or deleted.

Example payload:
```json
{
  "action": "updated",
  "task": {
    "id": 12,
    "title": "Example Task",
    "status": "completed",
    "user_id": 1
  },
  "old_status": "in-progress",
  "new_status": "completed"
}
```

## Running Tests

```bash
pytest
```

## Notes

- This project uses Eventlet as the async mode for Flask-SocketIO.
- For production, run with `gunicorn -k eventlet -w 1 app:app` or deploy with Docker/Compose.
- Rate limiting is enabled for login attempts.
