"""
Bank Account API - Monolithic Flask Service

A simple banking API that handles accounts, deposits, and withdrawals.
This code intentionally mixes HTTP routing, business logic, and SQL queries.

"""

import sqlite3
from datetime import datetime
from flask import Flask, request, jsonify

app = Flask(__name__)

DATABASE = 'bank.db'


def get_db_connection():
    """Get a database connection."""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with the accounts table."""
    conn = get_db_connection()
    conn.execute('''
        CREATE TABLE IF NOT EXISTS accounts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            owner_name TEXT NOT NULL,
            balance REAL DEFAULT 0.0,
            account_type TEXT DEFAULT 'checking',
            is_active INTEGER DEFAULT 1,
            created_at TEXT NOT NULL,
            updated_at TEXT
        )
    ''')
    conn.commit()
    conn.close()


# Initialize database on startup
init_db()


@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'service': 'bank-account-api',
        'timestamp': datetime.utcnow().isoformat()
    }), 200


@app.route('/accounts', methods=['POST'])
def create_account():
    """Create a new bank account."""
    data = request.get_json()
    
    if not data:
        return jsonify({'error': 'Request body must be JSON'}), 400
    
    # Business rule: owner name is required
    owner_name = data.get('owner_name')
    if not owner_name or not owner_name.strip():
        return jsonify({'error': 'Owner name is required'}), 400
    
    # Business rule: owner name length
    if len(owner_name) > 100:
        return jsonify({'error': 'Owner name cannot exceed 100 characters'}), 400
    
    # Business rule: validate account type
    account_type = data.get('account_type', 'checking').lower()
    valid_types = ['checking', 'savings']
    if account_type not in valid_types:
        return jsonify({
            'error': 'Invalid account type',
            'valid_types': valid_types
        }), 400
    
    # Business rule: initial deposit must be non-negative
    initial_deposit = data.get('initial_deposit', 0.0)
    try:
        initial_deposit = float(initial_deposit)
    except (TypeError, ValueError):
        return jsonify({'error': 'Initial deposit must be a number'}), 400
    
    if initial_deposit < 0:
        return jsonify({'error': 'Initial deposit cannot be negative'}), 400
    
    created_at = datetime.utcnow().isoformat()
    
    conn = get_db_connection()
    cursor = conn.execute(
        '''INSERT INTO accounts (owner_name, balance, account_type, is_active, created_at)
           VALUES (?, ?, ?, 1, ?)''',
        (owner_name.strip(), initial_deposit, account_type, created_at)
    )
    account_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    return jsonify({
        'id': account_id,
        'owner_name': owner_name.strip(),
        'balance': initial_deposit,
        'account_type': account_type,
        'is_active': True,
        'created_at': created_at,
        'message': 'Account created successfully'
    }), 201


@app.route('/accounts', methods=['GET'])
def list_accounts():
    """List all accounts."""
    conn = get_db_connection()
    
    # Optional filter by active status
    active_filter = request.args.get('active')
    
    query = 'SELECT * FROM accounts WHERE 1=1'
    params = []
    
    if active_filter is not None:
        active_val = 1 if active_filter.lower() == 'true' else 0
        query += ' AND is_active = ?'
        params.append(active_val)
    
    query += ' ORDER BY created_at DESC'
    
    accounts = conn.execute(query, params).fetchall()
    conn.close()
    
    result = []
    for acc in accounts:
        result.append({
            'id': acc['id'],
            'owner_name': acc['owner_name'],
            'balance': acc['balance'],
            'account_type': acc['account_type'],
            'is_active': bool(acc['is_active']),
            'created_at': acc['created_at'],
            'updated_at': acc['updated_at']
        })
    
    return jsonify({'accounts': result, 'count': len(result)}), 200


@app.route('/accounts/<int:account_id>', methods=['GET'])
def get_account(account_id):
    """Get account details."""
    conn = get_db_connection()
    account = conn.execute(
        'SELECT * FROM accounts WHERE id = ?', (account_id,)
    ).fetchone()
    conn.close()
    
    if account is None:
        return jsonify({'error': 'Account not found', 'account_id': account_id}), 404
    
    return jsonify({
        'id': account['id'],
        'owner_name': account['owner_name'],
        'balance': account['balance'],
        'account_type': account['account_type'],
        'is_active': bool(account['is_active']),
        'created_at': account['created_at'],
        'updated_at': account['updated_at']
    }), 200


@app.route('/accounts/<int:account_id>/balance', methods=['GET'])
def get_balance(account_id):
    """Get account balance."""
    conn = get_db_connection()
    account = conn.execute(
        'SELECT id, balance, is_active FROM accounts WHERE id = ?', (account_id,)
    ).fetchone()
    conn.close()
    
    if account is None:
        return jsonify({'error': 'Account not found', 'account_id': account_id}), 404
    
    # Business rule: cannot check balance of closed account
    if not account['is_active']:
        return jsonify({'error': 'Account is closed', 'account_id': account_id}), 400
    
    return jsonify({
        'account_id': account['id'],
        'balance': account['balance']
    }), 200


@app.route('/accounts/<int:account_id>/deposit', methods=['POST'])
def deposit(account_id):
    """Deposit money into an account."""
    conn = get_db_connection()
    
    account = conn.execute(
        'SELECT * FROM accounts WHERE id = ?', (account_id,)
    ).fetchone()
    
    if account is None:
        conn.close()
        return jsonify({'error': 'Account not found', 'account_id': account_id}), 404
    
    # Business rule: cannot deposit to closed account
    if not account['is_active']:
        conn.close()
        return jsonify({'error': 'Account is closed', 'account_id': account_id}), 400
    
    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({'error': 'Request body must be JSON'}), 400
    
    # Business rule: amount validation
    amount = data.get('amount')
    if amount is None:
        conn.close()
        return jsonify({'error': 'Amount is required'}), 400
    
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        conn.close()
        return jsonify({'error': 'Amount must be a number'}), 400
    
    # Business rule: deposit must be positive
    if amount <= 0:
        conn.close()
        return jsonify({'error': 'Deposit amount must be positive'}), 400
    
    # Business rule: minimum deposit
    if amount < 0.01:
        conn.close()
        return jsonify({'error': 'Minimum deposit is $0.01'}), 400
    
    # Business rule: maximum single deposit
    if amount > 10000:
        conn.close()
        return jsonify({'error': 'Maximum single deposit is $10,000'}), 400
    
    new_balance = account['balance'] + amount
    updated_at = datetime.utcnow().isoformat()
    
    conn.execute(
        'UPDATE accounts SET balance = ?, updated_at = ? WHERE id = ?',
        (new_balance, updated_at, account_id)
    )
    conn.commit()
    conn.close()
    
    return jsonify({
        'account_id': account_id,
        'deposited': amount,
        'new_balance': new_balance,
        'message': 'Deposit successful'
    }), 200


@app.route('/accounts/<int:account_id>/withdraw', methods=['POST'])
def withdraw(account_id):
    """Withdraw money from an account."""
    conn = get_db_connection()
    
    account = conn.execute(
        'SELECT * FROM accounts WHERE id = ?', (account_id,)
    ).fetchone()
    
    if account is None:
        conn.close()
        return jsonify({'error': 'Account not found', 'account_id': account_id}), 404
    
    # Business rule: cannot withdraw from closed account
    if not account['is_active']:
        conn.close()
        return jsonify({'error': 'Account is closed', 'account_id': account_id}), 400
    
    data = request.get_json()
    if not data:
        conn.close()
        return jsonify({'error': 'Request body must be JSON'}), 400
    
    amount = data.get('amount')
    if amount is None:
        conn.close()
        return jsonify({'error': 'Amount is required'}), 400
    
    try:
        amount = float(amount)
    except (TypeError, ValueError):
        conn.close()
        return jsonify({'error': 'Amount must be a number'}), 400
    
    # Business rule: withdrawal must be positive
    if amount <= 0:
        conn.close()
        return jsonify({'error': 'Withdrawal amount must be positive'}), 400
    
    # Business rule: minimum withdrawal
    if amount < 0.01:
        conn.close()
        return jsonify({'error': 'Minimum withdrawal is $0.01'}), 400
    
    # Business rule: cannot overdraw (CORE BANKING RULE!)
    if amount > account['balance']:
        conn.close()
        return jsonify({
            'error': 'Insufficient funds',
            'requested': amount,
            'available': account['balance']
        }), 400
    
    new_balance = account['balance'] - amount
    updated_at = datetime.utcnow().isoformat()
    
    conn.execute(
        'UPDATE accounts SET balance = ?, updated_at = ? WHERE id = ?',
        (new_balance, updated_at, account_id)
    )
    conn.commit()
    conn.close()
    
    return jsonify({
        'account_id': account_id,
        'withdrawn': amount,
        'new_balance': new_balance,
        'message': 'Withdrawal successful'
    }), 200


@app.route('/accounts/<int:account_id>', methods=['DELETE'])
def close_account(account_id):
    """Close a bank account."""
    conn = get_db_connection()
    
    account = conn.execute(
        'SELECT * FROM accounts WHERE id = ?', (account_id,)
    ).fetchone()
    
    if account is None:
        conn.close()
        return jsonify({'error': 'Account not found', 'account_id': account_id}), 404
    
    # Business rule: account already closed
    if not account['is_active']:
        conn.close()
        return jsonify({'error': 'Account is already closed', 'account_id': account_id}), 400
    
    # Business rule: cannot close account with balance
    if account['balance'] > 0:
        conn.close()
        return jsonify({
            'error': 'Cannot close account with remaining balance',
            'balance': account['balance']
        }), 400
    
    updated_at = datetime.utcnow().isoformat()
    
    conn.execute(
        'UPDATE accounts SET is_active = 0, updated_at = ? WHERE id = ?',
        (updated_at, account_id)
    )
    conn.commit()
    conn.close()
    
    return jsonify({
        'account_id': account_id,
        'message': 'Account closed successfully'
    }), 200


if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000, debug=True)
