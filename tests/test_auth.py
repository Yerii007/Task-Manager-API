# tests/test_auth.py
import pytest
# Import models to verify database state
from models import User
from werkzeug.security import check_password_hash

# --- Tests for POST /api/auth/register ---
def test_register_success(client, app, db):
    """Test successful user registration."""
    new_user_data = {
        'username': 'newuser_register',
        'email': 'newuser_register@example.com',
        'password': 'SecurePassword123!'
    }
    response = client.post('/api/auth/register', json=new_user_data)
    assert response.status_code == 201
    data = response.get_json()
    assert data['msg'] == 'User created successfully'

    # Verify user was added to the database
    with app.app_context():
        # Use Session.get for SQLAlchemy 2.0 compatibility
        user = User.query.filter_by(username=new_user_data['username']).first() # Assuming first user gets ID 1 in clean DB
        # Or query by username
        # user = User.query.filter_by(username=new_user_data['username']).first()
        assert user is not None
        assert user.username == new_user_data['username']
        assert user.email == new_user_data['email']
        assert check_password_hash(user.password_hash, new_user_data['password'])


def test_register_missing_fields(client):
    """Test registration with missing required fields."""
    response = client.post('/api/auth/register', json={
        'username': 'newuser',
        # Missing email and password
    })
    assert response.status_code == 400
    data = response.get_json()
    assert 'required' in data['msg'].lower() # Check for 'required' in message


def test_register_duplicate_username(client, sample_user):
    """Test registration with an already existing username."""
    # sample_user already exists from the fixture
    response = client.post('/api/auth/register', json={
        'username': sample_user.username, # Duplicate
        'email': 'another_unique@example.com',
        'password': 'Newpassword123!'
    })
    assert response.status_code == 400
    data = response.get_json()
    assert 'already exists' in data['msg'].lower()


def test_register_duplicate_email(client, sample_user):
    """Test registration with an already existing email."""
    response = client.post('/api/auth/register', json={
        'username': 'different_unique_user',
        'email': sample_user.email, # Duplicate
        'password': 'Newpassword123!'
    })
    assert response.status_code == 400
    data = response.get_json()
    assert 'already in use' in data['msg'].lower()


def test_register_invalid_email_format(client):
    """Test registration with an invalid email format."""
    response = client.post('/api/auth/register', json={
        'username': 'validuser',
        'email': 'not-an-email',
        'password': 'Validpassword123!'
    })
    assert response.status_code == 400
    data = response.get_json()
    assert 'invalid' in data['msg'].lower() # Assumes your validation mentions 'invalid'


def test_register_short_password(client):
    """Test registration with a password that's too short."""
    response = client.post('/api/auth/register', json={
        'username': 'validuser',
        'email': 'valid@example.com',
        'password': 'short' # Less than 8 characters
    })
    assert response.status_code == 400
    data = response.get_json()
    assert 'password must be at least' in data['msg'].lower()

# --- Tests for POST /api/auth/login ---
def test_login_success(client, sample_user):
    """Test successful user login."""
    response = client.post('/api/auth/login', json={
        'username': sample_user.username,
        'password': sample_user.test_password # Correct password from fixture
    })
    assert response.status_code == 200
    data = response.get_json()
    assert 'access_token' in data
    # Optionally verify token structure (e.g., starts with eyJ...), though complex


def test_login_invalid_credentials_username(client, sample_user):
    """Test login with incorrect username."""
    response = client.post('/api/auth/login', json={
        'username': 'wrongusername',
        'password': sample_user.test_password
    })
    assert response.status_code == 401
    data = response.get_json()
    assert 'invalid credentials' in data['msg'].lower()


def test_login_invalid_credentials_password(client, sample_user):
    """Test login with incorrect password."""
    response = client.post('/api/auth/login', json={
        'username': sample_user.username,
        'password': 'wrongpassword'
    })
    assert response.status_code == 401
    data = response.get_json()
    assert 'invalid credentials' in data['msg'].lower()


def test_login_missing_fields(client):
    """Test login with missing username or password."""
    response = client.post('/api/auth/login', json={
        'username': 'someuser'
        # Missing password
    })
    # Depending on your implementation, this might be 400 or 401
    assert response.status_code in [400, 401]

# --- Tests for GET /api/auth/profile ---
def test_profile_success(client, sample_user, auth_token):
    """Test successful retrieval of user profile."""
    response = client.get('/api/auth/profile',
                          headers={'Authorization': f'Bearer {auth_token}'})
    assert response.status_code == 200
    data = response.get_json()
    assert data['id'] == sample_user.id
    assert data['username'] == sample_user.username
    assert data['email'] == sample_user.email


def test_profile_unauthorized_no_token(client):
    """Test profile access without a token."""
    response = client.get('/api/auth/profile') # No Authorization header
    assert response.status_code == 401


def test_profile_unauthorized_invalid_token(client):
    """Test profile access with an invalid token."""
    response = client.get('/api/auth/profile',
                          headers={'Authorization': 'Bearer invalid.token.here'})
    assert response.status_code in [401, 422] # Or 422, depending on your JWT setup

# Add more tests for edge cases as needed (e.g., malformed JSON, SQL injection attempts in inputs)
