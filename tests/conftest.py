# tests/conftest.py
import pytest
# Use uuid to generate unique identifiers for tests
import uuid
from app import create_app
from models import db as _db, User
from werkzeug.security import generate_password_hash
import tempfile
import os

@pytest.fixture(scope='session')
def app():
    """Create a Flask app instance for testing with an in-memory SQLite database."""
    # Create a temporary file for the SQLite database
    db_fd, db_path = tempfile.mkstemp(suffix='.db')

    # Configure the app for testing
    test_config = {
        'TESTING': True,
        'SQLALCHEMY_DATABASE_URI': f'sqlite:///{db_path}', # Use the temp DB
        'SECRET_KEY': 'test-secret-key-for-testing',
        'JWT_SECRET_KEY': 'test-jwt-secret-key-for-testing'
        # Add other test-specific config if needed
    }

    app = create_app()
    app.config.update(test_config)

    # Create tables before running tests
    with app.app_context():
        _db.create_all()

    yield app

    # Teardown: Close DB and remove the temp file after tests
    with app.app_context():
        _db.drop_all()
    os.close(db_fd)
    os.unlink(db_path)


@pytest.fixture(scope='function') # Create a new client for each test function
def client(app):
    """A test client for the app."""
    return app.test_client()


# --- Simplified db fixture ---
# Yields the SQLAlchemy instance. Tests needing DB interaction should use app.app_context().
@pytest.fixture(scope='function')
def db():
    """Provide the SQLAlchemy database instance."""
    yield _db


# --- Fixture for a sample user ---
# Creates a unique user for tests that need one.
@pytest.fixture(scope='function')
def sample_user(app, db):
    """Create and return a sample user for testing."""
    # Generate unique identifiers for each test run
    unique_id = uuid.uuid4()
    username = f'testuser_{unique_id}'
    email = f'test.{unique_id}@example.com'
    password_plaintext = 'aStrongTestPassword123!' # Standard test password
    password_hash = generate_password_hash(password_plaintext)

    user = None
    with app.app_context():
        # Sanity check: Ensure user doesn't already exist (shouldn't with uuid)
        existing_user = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        if existing_user:
            _db.session.delete(existing_user)
            _db.session.commit()

        user = User(
            username=username,
            email=email,
            password_hash=password_hash
        )
        _db.session.add(user)
        _db.session.commit()
        _db.session.refresh(user) # Ensure ID is assigned

    # Attach plaintext password for easy use in login tests
    user.test_password = password_plaintext
    yield user

    # Optional teardown: Remove user after test (belt and suspenders)
    with app.app_context():
        # Use Session.get for SQLAlchemy 2.0 compatibility
        user_to_delete = _db.session.get(User, user.id)
        if user_to_delete:
            _db.session.delete(user_to_delete)
            _db.session.commit()


# --- Fixture to get a JWT for the sample user ---
# Depends on 'client' (handles app context) and 'sample_user'
@pytest.fixture(scope='function')
def auth_token(client, sample_user):
    """Get a valid JWT token for the sample user."""
    response = client.post('/api/auth/login', json={
        'username': sample_user.username,
        'password': sample_user.test_password # Use the stored plaintext password
    })
    # Critical: Assert the login was successful
    assert response.status_code == 200, f"Login failed during test setup: {response.get_json()}"
    data = response.get_json()
    return data['access_token'] # Return the token string
