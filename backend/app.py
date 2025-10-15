from flask import Flask, jsonify, redirect
from flask_mail import Mail
from datetime import timedelta
from config import Config
from routes.auth_routes import auth_bp

# Initialize Flask app
app = Flask(__name__, template_folder='../frontend/templates')


# App Configurations

app.config['SECRET_KEY'] = Config.SECRET_KEY
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=7)
app.config['SESSION_COOKIE_SECURE'] = False
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'

# Email Configuration
app.config['MAIL_SERVER'] = Config.MAIL_SERVER
app.config['MAIL_PORT'] = Config.MAIL_PORT
app.config['MAIL_USE_TLS'] = Config.MAIL_USE_TLS
app.config['MAIL_USERNAME'] = Config.MAIL_USERNAME
app.config['MAIL_PASSWORD'] = Config.MAIL_PASSWORD
app.config['MAIL_DEFAULT_SENDER'] = Config.MAIL_DEFAULT_SENDER

# Initialize Flask-Mail
mail = Mail(app)

# Make mail available to blueprints
app.extensions['mail'] = mail


# Register Blueprints

app.register_blueprint(auth_bp, url_prefix='/auth')


# Root Route (Redirect to Login)
@app.route('/')
def home():
    return redirect('/auth/login')

@app.route('/health')
def health():
    return jsonify({
        "status": "healthy",
        "database": Config.connection_status
    }), 200

 
# Main Entry
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)