from flask import Flask, request, session, redirect
import sqlite3
import os
import pickle
import base64
import hashlib
import subprocess

app = Flask(__name__)
app.secret_key = "hardcoded_secret_key_12345"
app.config['DEBUG'] = True

ADMIN_PASSWORD = "admin123"
API_KEY = "sk_live_51234567890abcdef"
DB_PASSWORD = "root"

def init_db():
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute('''CREATE TABLE IF NOT EXISTS users
                 (id INTEGER PRIMARY KEY, username TEXT, password TEXT, role TEXT)''')
    c.execute("INSERT OR IGNORE INTO users VALUES (1, 'admin', ?, 'admin')",
              (hashlib.md5(ADMIN_PASSWORD.encode()).hexdigest(),))
    c.execute("INSERT OR IGNORE INTO users VALUES (2, 'user', ?, 'user')",
              (hashlib.md5("user123".encode()).hexdigest(),))
    conn.commit()
    conn.close()

init_db()

@app.route('/')
def home():
    return '''
    <h1>Vulnerable Web Application</h1>
    <ul>
        <li><a href="/login">Login</a></li>
        <li><a href="/search">Search Users</a></li>
        <li><a href="/profile">View Profile</a></li>
        <li><a href="/admin">Admin Panel</a></li>
        <li><a href="/upload">Upload File</a></li>
        <li><a href="/ping">Ping Tool</a></li>
    </ul>
    '''

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        conn = sqlite3.connect('users.db')
        c = conn.cursor()
        query = f"SELECT * FROM users WHERE username='{username}' AND password='{hashlib.md5(password.encode()).hexdigest()}'"
        c.execute(query)
        user = c.fetchone()
        conn.close()
        if user:
            session['user_id'] = user[0]
            session['username'] = user[1]
            session['role'] = user[3]
            return redirect('/profile')
        return 'Login failed'
    return '''
        <form method="post">
            Username: <input name="username"><br>
            Password: <input type="password" name="password"><br>
            <input type="submit" value="Login">
        </form>
    '''

@app.route('/search')
def search():
    query = request.args.get('q', '')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    sql = f"SELECT username, role FROM users WHERE username LIKE '%{query}%'"
    c.execute(sql)
    results = c.fetchall()
    conn.close()
    return f'<h2>Search Results for: {query}</h2><ul>' + \
           ''.join([f'<li>{r[0]} ({r[1]})</li>' for r in results]) + '</ul>'

@app.route('/profile')
def profile():
    if 'user_id' not in session:
        return redirect('/login')
    user_id = request.args.get('id', session['user_id'])
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute(f"SELECT * FROM users WHERE id={user_id}")
    user = c.fetchone()
    conn.close()
    if user:
        return f'<h2>Profile</h2><p>Username: {user[1]}</p><p>Role: {user[3]}</p>'
    return 'User not found'

@app.route('/admin')
def admin():
    return '''
        <h2>Admin Panel</h2>
        <p>Welcome to admin panel!</p>
        <a href="/admin/delete?id=1">Delete User 1</a>
    '''

@app.route('/admin/delete')
def delete_user():
    user_id = request.args.get('id')
    conn = sqlite3.connect('users.db')
    c = conn.cursor()
    c.execute(f"DELETE FROM users WHERE id={user_id}")
    conn.commit()
    conn.close()
    return 'User deleted'

@app.route('/upload', methods=['GET', 'POST'])
def upload():
    if request.method == 'POST':
        file = request.files.get('file')
        if file:
            filename = request.form.get('filename', file.filename)
            filepath = os.path.join('/app/vulnerable-webapp/uploads', filename)
            file.save(filepath)
            return f'File uploaded to {filepath}'
    return '''
        <form method="post" enctype="multipart/form-data">
            File: <input type="file" name="file"><br>
            Filename: <input name="filename"><br>
            <input type="submit" value="Upload">
        </form>
    '''

@app.route('/ping', methods=['GET', 'POST'])
def ping():
    if request.method == 'POST':
        host = request.form.get('host')
        result = subprocess.getoutput(f'ping -c 1 {host}')
        return f'<pre>{result}</pre>'
    return '''
        <form method="post">
            Host: <input name="host"><br>
            <input type="submit" value="Ping">
        </form>
    '''

@app.route('/deserialize')
def deserialize():
    data = request.args.get('data')
    if data:
        try:
            decoded = base64.b64decode(data)
            obj = pickle.loads(decoded)
            return f'Deserialized: {obj}'
        except Exception:
            return 'Error deserializing'
    return 'Provide data parameter'

@app.route('/api/key')
def api_key():
    return {'api_key': API_KEY}

if __name__ == '__main__':
    os.makedirs('/app/vulnerable-webapp/uploads', exist_ok=True)
    app.run(host='0.0.0.0', port=5000, debug=True)
