from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for, current_app
from flask_mail import Message
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config
import secrets
from datetime import datetime, timedelta

auth_bp = Blueprint('auth', __name__)

# ==================== REGISTER ====================
@auth_bp.route('/register', methods=['GET'])
def register_page():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))
    return render_template('register.html')

@auth_bp.route('/register', methods=['POST'])
def register():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    if len(password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    
    if Config.users_col.find_one({'email': email}):
        return jsonify({'error': 'Email already registered'}), 409
    
    user = {
        'email': email,
        'password': generate_password_hash(password),
        'created_at': datetime.utcnow(),
        'wishlist': [],
        'search_history': []
    }
    
    result = Config.users_col.insert_one(user)
    
    return jsonify({
        'message': 'Registration successful',
        'user_id': str(result.inserted_id)
    }), 201

# ==================== LOGIN ====================
@auth_bp.route('/login', methods=['GET'])
def login_page():
    if 'user_id' in session:
        return redirect(url_for('auth.dashboard'))
    return render_template('login.html')

@auth_bp.route('/login', methods=['POST'])
def login():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    password = data.get('password', '')
    
    if not email or not password:
        return jsonify({'error': 'Email and password required'}), 400
    
    user = Config.users_col.find_one({'email': email})
    
    if not user or not check_password_hash(user['password'], password):
        return jsonify({'error': 'Invalid credentials'}), 401
    
    session.permanent = True
    session['user_id'] = str(user['_id'])
    session['email'] = user['email']
    
    return jsonify({
        'message': 'Login successful',
        'user_id': str(user['_id'])
    }), 200

# ==================== PASSWORD RESET ====================
@auth_bp.route('/reset-password', methods=['GET'])
def reset_password_page():
    token = request.args.get('token')
    return render_template('reset_password.html', token=token)

@auth_bp.route('/forgot-password', methods=['POST'])
def forgot_password():
    data = request.get_json()
    email = data.get('email', '').strip().lower()
    
    if not email:
        return jsonify({'error': 'Email required'}), 400
    
    user = Config.users_col.find_one({'email': email})
    
    if not user:
        return jsonify({'message': 'If email exists, reset link sent'}), 200
    
    token = secrets.token_urlsafe(32)
    expiry = datetime.utcnow() + timedelta(minutes=30)
    
    Config.users_col.update_one(
        {'_id': user['_id']},
        {'$set': {'reset_token': token, 'reset_expiry': expiry}}
    )
    
    reset_link = f"{request.host_url}auth/reset-password?token={token}"
    
    try:
        mail = current_app.extensions['mail']
        msg = Message(
            subject='Password Reset Request',
            recipients=[email],
            html=f'''
            <html>
                <body style="font-family: Arial, sans-serif; line-height: 1.6;">
                    <h2 style="color: #667eea;">Password Reset Request</h2>
                    <p>You requested to reset your password. Click the button below to proceed:</p>
                    <a href="{reset_link}" 
                       style="display: inline-block; padding: 12px 24px; background-color: #667eea; 
                              color: white; text-decoration: none; border-radius: 5px; margin: 20px 0;">
                        Reset Password
                    </a>
                    <p style="color: #666;">Or copy this link: <br><a href="{reset_link}">{reset_link}</a></p>
                    <p style="color: #999; font-size: 0.9em;">This link expires in 30 minutes.</p>
                    <p style="color: #999; font-size: 0.9em;">If you didn't request this, ignore this email.</p>
                </body>
            </html>
            '''
        )
        mail.send(msg)
        
        Config.logs_col.insert_one({
            'type': 'password_reset_email_sent',
            'email': email,
            'timestamp': datetime.utcnow()
        })
        
        return jsonify({'message': 'Password reset link sent to your email'}), 200
        
    except Exception as e:
        Config.logs_col.insert_one({
            'type': 'password_reset_email_failed',
            'email': email,
            'error': str(e),
            'reset_link': reset_link,
            'timestamp': datetime.utcnow()
        })
        
        return jsonify({
            'message': 'Email service unavailable. Contact support.',
            'reset_link': reset_link
        }), 500

@auth_bp.route('/reset-password', methods=['POST'])
def reset_password():
    data = request.get_json()
    token = data.get('token')
    new_password = data.get('password')
    
    if not token or not new_password:
        return jsonify({'error': 'Token and password required'}), 400
    
    if len(new_password) < 6:
        return jsonify({'error': 'Password must be at least 6 characters'}), 400
    
    user = Config.users_col.find_one({
        'reset_token': token,
        'reset_expiry': {'$gt': datetime.utcnow()}
    })
    
    if not user:
        return jsonify({'error': 'Invalid or expired token'}), 400
    
    Config.users_col.update_one(
        {'_id': user['_id']},
        {
            '$set': {'password': generate_password_hash(new_password)},
            '$unset': {'reset_token': '', 'reset_expiry': ''}
        }
    )
    
    Config.logs_col.insert_one({
        'type': 'password_reset_successful',
        'email': user['email'],
        'timestamp': datetime.utcnow()
    })
    
    return jsonify({'message': 'Password reset successful'}), 200

# ==================== LOGOUT ====================
@auth_bp.route('/logout', methods=['POST'])
def logout():
    session.clear()
    return jsonify({'message': 'Logged out successfully'}), 200

# ==================== DASHBOARD ====================
@auth_bp.route('/dashboard')
def dashboard():
    if 'user_id' not in session:
        return redirect(url_for('auth.login_page'))
    return render_template('dashboard.html', email=session.get('email'))