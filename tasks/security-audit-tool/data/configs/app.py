#!/usr/bin/env python3
"""
Sample application with security vulnerabilities
"""

import hashlib
import requests

# Hard-coded credentials - CRITICAL vulnerability
PASSWORD = "admin123"
API_KEY = "sk-1234567890abcdefghij"
SECRET_TOKEN = "my_secret_token_12345"

# Weak encryption - HIGH vulnerability
def hash_password(password):
    """Hash password using MD5 - INSECURE!"""
    return hashlib.md5(password.encode()).hexdigest()

# SSL verification disabled - HIGH vulnerability
def make_api_call(url):
    """Make API call with SSL verification disabled"""
    response = requests.get(url, verify=False)
    return response.json()

# Debug mode - MEDIUM vulnerability
DEBUG = True

# Hardcoded IP - MEDIUM vulnerability
DATABASE_HOST = "192.168.1.100"

def connect_to_database():
    """Connect to database"""
    connection_string = f"postgresql://user:pass@{DATABASE_HOST}:5432/mydb"
    return connection_string

if __name__ == "__main__":
    print("Application started")
