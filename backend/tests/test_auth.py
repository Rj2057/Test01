import pytest
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent.parent))

from app import app
from config import Config
from datetime import datetime, timedelta

@pytest.fixture
def client():
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client
    # Cleanup
    Config.users_col.delete_many({'email': {'$regex': '^test'}})

# ==================== REGISTRATION TESTS ====================
def test_register_success(client):
    """TC-Auth-02: User Registration"""
    res = client.post('/auth/register', json={
        'email': 'test@example.com',
        'password': 'password123'
    })
    assert res.status_code == 201
    assert 'Registration successful' in res.get_json()['message']

def test_register_duplicate_email(client):
    """TC-Auth-02: Duplicate email check"""
    client.post('/auth/register', json={
        'email': 'test2@example.com',
        'password': 'password123'
    })
    res = client.post('/auth/register', json={
        'email': 'test2@example.com',
        'password': 'password456'
    })
    assert res.status_code == 409
    assert 'already registered' in res.get_json()['error']

def test_register_missing_fields(client):
    """TC-Auth-02: Validation test"""
    res = client.post('/auth/register', json={'email': 'test3@example.com'})
    assert res.status_code == 400

def test_register_short_password(client):
    """TC-Auth-02: Password length validation"""
    res = client.post('/auth/register', json={
        'email': 'test4@example.com',
        'password': '123'
    })
    assert res.status_code == 400

# ==================== LOGIN TESTS ====================
def test_login_success(client):
    """TC-Auth-01: Validate user credentials"""
    client.post('/auth/register', json={
        'email': 'test5@example.com',
        'password': 'password123'
    })
    res = client.post('/auth/login', json={
        'email': 'test5@example.com',
        'password': 'password123'
    })
    assert res.status_code == 200
    assert 'Login successful' in res.get_json()['message']

def test_login_invalid_credentials(client):
    """TC-Auth-01: Invalid credentials test"""
    res = client.post('/auth/login', json={
        'email': 'nonexistent@example.com',
        'password': 'wrongpass'
    })
    assert res.status_code == 401
    assert 'Invalid credentials' in res.get_json()['error']

def test_login_missing_fields(client):
    """TC-Auth-01: Missing fields validation"""
    res = client.post('/auth/login', json={'email': 'test@example.com'})
    assert res.status_code == 400

# ==================== PASSWORD RESET TESTS ====================
def test_forgot_password_success(client):
    """TC-Auth-03: Password reset request"""
    client.post('/auth/register', json={
        'email': 'test6@example.com',
        'password': 'password123'
    })
    res = client.post('/auth/forgot-password', json={
        'email': 'test6@example.com'
    })
    assert res.status_code == 200
    assert 'reset link sent' in res.get_json()['message']

def test_forgot_password_nonexistent_email(client):
    """TC-Auth-03: Non-existent email (security)"""
    res = client.post('/auth/forgot-password', json={
        'email': 'nonexistent@example.com'
    })
    assert res.status_code == 200  # Security: don't reveal if email exists

def test_reset_password_success(client):
    """TC-Auth-03: Password reset with valid token"""
    # Register and get reset token
    client.post('/auth/register', json={
        'email': 'test7@example.com',
        'password': 'oldpassword'
    })
    forgot_res = client.post('/auth/forgot-password', json={
        'email': 'test7@example.com'
    })
    
    # Extract token from DB
    user = Config.users_col.find_one({'email': 'test7@example.com'})
    token = user['reset_token']
    
    # Reset password
    res = client.post('/auth/reset-password', json={
        'token': token,
        'password': 'newpassword123'
    })
    assert res.status_code == 200
    assert 'Password reset successful' in res.get_json()['message']
    
    # Verify can login with new password
    login_res = client.post('/auth/login', json={
        'email': 'test7@example.com',
        'password': 'newpassword123'
    })
    assert login_res.status_code == 200

def test_reset_password_invalid_token(client):
    """TC-Auth-03: Invalid token test"""
    res = client.post('/auth/reset-password', json={
        'token': 'invalidtoken123',
        'password': 'newpassword'
    })
    assert res.status_code == 400
    assert 'Invalid or expired' in res.get_json()['error']

def test_reset_password_expired_token(client):
    """TC-Auth-03: Expired token test"""
    # Register user
    client.post('/auth/register', json={
        'email': 'test8@example.com',
        'password': 'password123'
    })
    
    # Manually create expired token
    user = Config.users_col.find_one({'email': 'test8@example.com'})
    expired_time = datetime.utcnow() - timedelta(minutes=31)
    Config.users_col.update_one(
        {'_id': user['_id']},
        {'$set': {'reset_token': 'expiredtoken', 'reset_expiry': expired_time}}
    )
    
    res = client.post('/auth/reset-password', json={
        'token': 'expiredtoken',
        'password': 'newpassword'
    })
    assert res.status_code == 400

# ==================== LOGOUT TESTS ====================
def test_logout_success(client):
    """Test logout functionality"""
    # Login first
    client.post('/auth/register', json={
        'email': 'test9@example.com',
        'password': 'password123'
    })
    client.post('/auth/login', json={
        'email': 'test9@example.com',
        'password': 'password123'
    })
    
    res = client.post('/auth/logout')
    assert res.status_code == 200
    assert 'Logged out' in res.get_json()['message']

# ==================== SECURITY TESTS ====================
def test_password_hashed_in_db(client):
    """NFR-02: Secure password storage"""
    client.post('/auth/register', json={
        'email': 'test10@example.com',
        'password': 'mypassword'
    })
    
    user = Config.users_col.find_one({'email': 'test10@example.com'})
    assert user['password'] != 'mypassword'  # Password should be hashed
    assert 'pbkdf2:sha256' in user['password'] or 'scrypt:' in user['password']

# ==================== UI ROUTE TESTS ====================
def test_login_page_render(client):
    """Test login page loads"""
    res = client.get('/auth/login')
    assert res.status_code == 200
    assert b'Login' in res.data

def test_register_page_render(client):
    """Test register page loads"""
    res = client.get('/auth/register')
    assert res.status_code == 200
    assert b'Register' in res.data

def test_reset_password_page_render(client):
    """Test reset password page loads"""
    res = client.get('/auth/reset-password')
    assert res.status_code == 200
    assert b'Reset Password' in res.data
