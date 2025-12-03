#!/usr/bin/env python3
"""
Secure configuration using environment variables
This file should NOT trigger any hardcoded credential warnings
"""

import os

# These are SECURE - using environment variables
PASSWORD = os.getenv("DATABASE_PASSWORD")
API_KEY = os.environ.get("API_KEY")
SECRET = os.getenv("SECRET_KEY", "default")

# These are also SECURE - referencing env vars
database_config = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "user": os.getenv("DB_USER"),
    "password": os.getenv("DB_PASSWORD")
}

# Localhost IPs are okay
LOCAL_HOST = "127.0.0.1"

# Strong encryption is okay
HASH_ALGORITHM = "SHA256"
ENCRYPTION_ALGORITHM = "AES-256-GCM"

# Secure TLS version
TLS_VERSION = "TLS 1.3"

# SSL verification enabled
SSL_VERIFY = True

# Debug disabled
DEBUG = False

def get_api_token():
    """Get API token from environment"""
    return os.environ["API_TOKEN"]
