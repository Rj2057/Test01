import os
from dotenv import load_dotenv
from pymongo import MongoClient

# -----------------------------
# Load environment variables
# -----------------------------
load_dotenv()

class Config:
    """
    Central configuration class for the Flask app.
    Handles MongoDB connection, secret keys, email config, and collection references.
    """

    # -----------------------------
    # Core Configuration
    # -----------------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "fallback_secret_key")

    # -----------------------------
    # Email Configuration
    # -----------------------------
    MAIL_SERVER = os.getenv('MAIL_SERVER', 'smtp.gmail.com')
    MAIL_PORT = int(os.getenv('MAIL_PORT', 587))
    MAIL_USE_TLS = os.getenv('MAIL_USE_TLS', 'True') == 'True'
    MAIL_USERNAME = os.getenv('MAIL_USERNAME')
    MAIL_PASSWORD = os.getenv('MAIL_PASSWORD')
    MAIL_DEFAULT_SENDER = os.getenv('MAIL_DEFAULT_SENDER')

    # -----------------------------
    # MongoDB Setup
    # -----------------------------
    MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
    MONGO_DB = os.getenv("MONGO_DB", "Web_Scraper_DB")

    try:
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        db = client[MONGO_DB]

        # Collections
        users_col = db["users"]
        scraper_col = db["scraper_data"]
        logs_col = db["logs"]

        # Test connection
        client.admin.command("ping")
        connection_status = "MongoDB connected successfully ✅"
    except Exception as e:
        client = None
        db = None
        users_col = None
        scraper_col = None
        logs_col = None
        connection_status = f"MongoDB connection failed ❌: {str(e)}"

    # -----------------------------
    # Print connection status
    # -----------------------------
    print(connection_status)