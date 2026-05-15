"""
Analytics IAM Manager - Main Flask Application
Manages user credentials and permissions for ClickHouse and Superset
"""

import os
import json
import sqlite3
from functools import wraps
from flask import Flask, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import generate_password_hash, check_password_hash
import clickhouse_connect
import requests

app = Flask(__name__, template_folder='../templates', static_folder='../static')
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')

DATABASE_PATH = os.environ.get('DATABASE_PATH', '/data/analytics_iam.db')

# Superset API helper class (since superset_sdk may not be available)
class SupersetClient:
    def __init__(self, base_url, username, password):
        self.base_url = base_url.rstrip('/')
        self.session = requests.Session()
        self._login(username, password)
    
    def _login(self, username, password):
        login_data = {'username': username, 'password': password, 'provider': 'db'}
        response = self.session.post(f'{self.base_url}/api/v1/security/login', json=login_data)
        response.raise_for_status()
        self.access_token = response.json().get('access_token')
        self.session.headers.update({'Authorization': f'Bearer {self.access_token}'})
    
    def get_users(self):
        response = self.session.get(f'{self.base_url}/api/v1/user/')
        return response
    
    def create_user(self, user_data):
        response = self.session.post(f'{self.base_url}/api/v1/user/', json=user_data)
        return response
    
    def delete_user(self, user_id):
        response = self.session.delete(f'{self.base_url}/api/v1/user/{user_id}')
        return response
    
    def get_roles(self):
        response = self.session.get(f'{self.base_url}/api/v1/roles_list/')
        return response
    
    def get_user(self, user_id):
        response = self.session.get(f'{self.base_url}/api/v1/user/{user_id}')
        return response
    
    def update_user_roles(self, user_id, roles):
        response = self.session.put(f'{self.base_url}/api/v1/user/{user_id}', json={'roles': roles})
        return response
    
    def create_rls_rule(self, dataset_id, role_name, filter_sql, description=None):
        rls_data = {
            'dataset_id': dataset_id,
            'role_name': role_name,
            'filter_sql': filter_sql,
            'description': description or ''
        }
        response = self.session.post(f'{self.base_url}/api/v1/rowlevelsecurity/', json=rls_data)
        return response

# Database initialization
def get_db_connection():
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    """Initialize SQLite database with required tables"""
    conn = get_db_connection()
    cursor = conn.cursor()
    
    # Users table for web application
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            is_admin BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # ClickHouse connections configuration
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS clickhouse_connections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            host TEXT NOT NULL,
            port INTEGER DEFAULT 8443,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            secure BOOLEAN DEFAULT TRUE,
            use_docker_socket BOOLEAN DEFAULT FALSE,
            docker_socket_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Superset connections configuration
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS superset_connections (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT UNIQUE NOT NULL,
            base_url TEXT NOT NULL,
            username TEXT NOT NULL,
            password TEXT NOT NULL,
            use_docker_socket BOOLEAN DEFAULT FALSE,
            docker_socket_path TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # IAM Configuration
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS iam_config (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            provider_type TEXT NOT NULL,
            config_json TEXT NOT NULL,
            enabled BOOLEAN DEFAULT FALSE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Create default admin user if not exists
    cursor.execute('SELECT * FROM users WHERE username = ?', ('admin',))
    if not cursor.fetchone():
        admin_hash = generate_password_hash('admin')
        cursor.execute(
            'INSERT INTO users (username, password_hash, is_admin) VALUES (?, ?, ?)',
            ('admin', admin_hash, True)
        )
    
    conn.commit()
    conn.close()

# Authentication decorator
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            if request.is_json:
                return jsonify({'error': 'Authentication required'}), 401
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return redirect(url_for('login'))
        conn = get_db_connection()
        user = conn.execute('SELECT is_admin FROM users WHERE id = ?', (session['user_id'],)).fetchone()
        conn.close()
        if not user or not user['is_admin']:
            return jsonify({'error': 'Admin privileges required'}), 403
        return f(*args, **kwargs)
    return decorated_function

# Auth routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        data = request.form if request.form else request.json
        username = data.get('username')
        password = data.get('password')
        
        conn = get_db_connection()
        user = conn.execute('SELECT * FROM users WHERE username = ?', (username,)).fetchone()
        conn.close()
        
        if user and check_password_hash(user['password_hash'], password):
            session['user_id'] = user['id']
            session['username'] = user['username']
            session['is_admin'] = user['is_admin']
            
            if request.is_json:
                return jsonify({'message': 'Login successful', 'username': user['username']})
            return redirect(url_for('dashboard'))
        
        if request.is_json:
            return jsonify({'error': 'Invalid credentials'}), 401
        return render_template('login.html', error='Invalid credentials')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    return redirect(url_for('login'))

@app.route('/')
@login_required
def dashboard():
    return render_template('dashboard.html', username=session.get('username'))

# ClickHouse Management Routes
@app.route('/api/clickhouse/connections', methods=['GET'])
@login_required
def get_clickhouse_connections():
    conn = get_db_connection()
    connections = conn.execute('SELECT * FROM clickhouse_connections').fetchall()
    conn.close()
    return jsonify([dict(row) for row in connections])

@app.route('/api/clickhouse/connections', methods=['POST'])
@admin_required
def create_clickhouse_connection():
    data = request.json
    try:
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO clickhouse_connections 
            (name, host, port, username, password, secure, use_docker_socket, docker_socket_path)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            data['name'], data['host'], data.get('port', 8443),
            data['username'], data['password'],
            data.get('secure', True), data.get('use_docker_socket', False),
            data.get('docker_socket_path')
        ))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Connection created successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/clickhouse/connections/<int:conn_id>', methods=['DELETE'])
@admin_required
def delete_clickhouse_connection(conn_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM clickhouse_connections WHERE id = ?', (conn_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Connection deleted successfully'})

@app.route('/api/clickhouse/users', methods=['GET'])
@login_required
def get_clickhouse_users():
    conn_id = request.args.get('connection_id')
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        # Connect to ClickHouse
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        # Get all users
        result = client.query("SELECT name FROM system.users")
        users = [row[0] for row in result.result_rows]
        
        return jsonify({'users': users})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/users', methods=['POST'])
@admin_required
def create_clickhouse_user():
    data = request.json
    conn_id = data.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        # Create user with password
        client.command(f"CREATE USER IF NOT EXISTS {data['username']} IDENTIFIED BY '{data['password']}'")
        
        return jsonify({'message': f"User {data['username']} created successfully"})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/users/<username>', methods=['DELETE'])
@admin_required
def delete_clickhouse_user(username):
    conn_id = request.args.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        client.command(f"DROP USER IF EXISTS {username}")
        return jsonify({'message': f"User {username} deleted successfully"})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/permissions', methods=['GET'])
@login_required
def get_clickhouse_permissions():
    """Get detailed permissions for a user including table, column, and row-level policies"""
    conn_id = request.args.get('connection_id')
    username = request.args.get('username')
    
    if not conn_id or not username:
        return jsonify({'error': 'Connection ID and username required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        permissions = {}
        
        # Get grants
        grants_result = client.query(f"SHOW GRANTS FOR {username}")
        permissions['grants'] = [row[0] for row in grants_result.result_rows]
        
        # Get row policies
        policies_result = client.query(f"SHOW ROW POLICIES FOR {username}")
        permissions['row_policies'] = [row[0] for row in policies_result.result_rows]
        
        # Get quotas
        quotas_result = client.query(f"SHOW QUOTAS FOR {username}")
        permissions['quotas'] = [row[0] for row in quotas_result.result_rows]
        
        # Get settings profiles
        settings_result = client.query(f"SHOW SETTINGS PROFILES FOR {username}")
        permissions['settings_profiles'] = [row[0] for row in settings_result.result_rows]
        
        return jsonify(permissions)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/permissions', methods=['POST'])
@admin_required
def set_clickhouse_permissions():
    """Set granular permissions including table, column, and row-level access"""
    data = request.json
    conn_id = data.get('connection_id')
    username = data.get('username')
    
    if not conn_id or not username:
        return jsonify({'error': 'Connection ID and username required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        # Process grants
        for grant in data.get('grants', []):
            privilege = grant.get('privilege', 'SELECT')
            database = grant.get('database', '*')
            table = grant.get('table', '*')
            columns = grant.get('columns')
            
            if columns:
                columns_str = ', '.join(columns)
                query = f"GRANT {privilege}({columns_str}) ON {database}.{table} TO {username}"
            else:
                query = f"GRANT {privilege} ON {database}.{table} TO {username}"
            
            client.command(query)
        
        # Process row policies
        for policy in data.get('row_policies', []):
            policy_name = policy.get('name')
            database = policy.get('database', 'default')
            table = policy.get('table')
            condition = policy.get('condition')
            
            if policy_name and table and condition:
                query = f"CREATE ROW POLICY IF NOT EXISTS {policy_name} ON {database}.{table} FOR {username} USING {condition}"
                client.command(query)
        
        # Process settings
        for setting in data.get('settings', []):
            setting_name = setting.get('name')
            value = setting.get('value')
            if setting_name and value is not None:
                client.command(f"ALTER USER {username} SETTINGS {setting_name} = {value}")
        
        return jsonify({'message': 'Permissions updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/databases', methods=['GET'])
@login_required
def get_clickhouse_databases():
    """Get list of databases for permission configuration"""
    conn_id = request.args.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        result = client.query("SELECT name FROM system.databases")
        databases = [row[0] for row in result.result_rows]
        
        return jsonify({'databases': databases})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/clickhouse/tables', methods=['GET'])
@login_required
def get_clickhouse_tables():
    """Get list of tables in a database for permission configuration"""
    conn_id = request.args.get('connection_id')
    database = request.args.get('database', 'default')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = clickhouse_connect.get_client(
            host=ch_conn['host'],
            port=ch_conn['port'],
            username=ch_conn['username'],
            password=ch_conn['password'],
            secure=ch_conn['secure']
        )
        
        result = client.query(f"SELECT name FROM system.tables WHERE database = '{database}'")
        tables = [row[0] for row in result.result_rows]
        
        return jsonify({'tables': tables})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# Superset Management Routes
@app.route('/api/superset/connections', methods=['GET'])
@login_required
def get_superset_connections():
    conn = get_db_connection()
    connections = conn.execute('SELECT * FROM superset_connections').fetchall()
    conn.close()
    return jsonify([dict(row) for row in connections])

@app.route('/api/superset/connections', methods=['POST'])
@admin_required
def create_superset_connection():
    data = request.json
    try:
        conn = get_db_connection()
        conn.execute('''
            INSERT INTO superset_connections 
            (name, base_url, username, password, use_docker_socket, docker_socket_path)
            VALUES (?, ?, ?, ?, ?, ?)
        ''', (
            data['name'], data['base_url'],
            data['username'], data['password'],
            data.get('use_docker_socket', False),
            data.get('docker_socket_path')
        ))
        conn.commit()
        conn.close()
        return jsonify({'message': 'Connection created successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/superset/connections/<int:conn_id>', methods=['DELETE'])
@admin_required
def delete_superset_connection(conn_id):
    conn = get_db_connection()
    conn.execute('DELETE FROM superset_connections WHERE id = ?', (conn_id,))
    conn.commit()
    conn.close()
    return jsonify({'message': 'Connection deleted successfully'})

@app.route('/api/superset/users', methods=['GET'])
@login_required
def get_superset_users():
    conn_id = request.args.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        users_response = client.get_users()
        users = users_response.json().get('result', [])
        
        return jsonify({'users': users})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/superset/users', methods=['POST'])
@admin_required
def create_superset_user():
    data = request.json
    conn_id = data.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        user_data = {
            'username': data['username'],
            'email': data.get('email', f"{data['username']}@example.com"),
            'first_name': data.get('first_name', data['username']),
            'last_name': data.get('last_name', 'User'),
            'password': data['password'],
            'roles': data.get('roles', ['Public'])
        }
        
        response = client.create_user(user_data)
        return jsonify({'message': f"User {data['username']} created successfully", 'user_id': response.json().get('id')})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/superset/users/<int:user_id>', methods=['DELETE'])
@admin_required
def delete_superset_user(user_id):
    conn_id = request.args.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        client.delete_user(user_id)
        return jsonify({'message': f"User {user_id} deleted successfully"})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/superset/roles', methods=['GET'])
@login_required
def get_superset_roles():
    conn_id = request.args.get('connection_id')
    
    if not conn_id:
        return jsonify({'error': 'Connection ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        roles_response = client.get_roles()
        roles = roles_response.json().get('result', [])
        
        return jsonify({'roles': roles})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/superset/permissions', methods=['GET'])
@login_required
def get_superset_permissions():
    """Get detailed permissions for a user including dataset and dashboard access"""
    conn_id = request.args.get('connection_id')
    user_id = request.args.get('user_id')
    
    if not conn_id or not user_id:
        return jsonify({'error': 'Connection ID and user ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        user_info = client.get_user(int(user_id))
        user_data = user_info.json().get('result', {})
        
        permissions = {
            'roles': user_data.get('roles', []),
            'datasets': user_data.get('datasets', []),
            'dashboards': user_data.get('dashboards', []),
            'charts': user_data.get('charts', [])
        }
        
        return jsonify(permissions)
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@app.route('/api/superset/permissions', methods=['POST'])
@admin_required
def set_superset_permissions():
    """Set granular permissions for datasets, dashboards, and charts"""
    data = request.json
    conn_id = data.get('connection_id')
    user_id = data.get('user_id')
    
    if not conn_id or not user_id:
        return jsonify({'error': 'Connection ID and user ID required'}), 400
    
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (conn_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        return jsonify({'error': 'Connection not found'}), 404
    
    try:
        client = SupersetClient(
            base_url=superset_conn['base_url'],
            username=superset_conn['username'],
            password=superset_conn['password']
        )
        
        # Update roles
        if 'roles' in data:
            client.update_user_roles(int(user_id), data['roles'])
        
        # Set dataset permissions (using Row Level Security)
        if 'datasets' in data:
            for dataset_perm in data['datasets']:
                # Implement RLS filters for datasets
                if 'rls_rules' in dataset_perm:
                    for rule in dataset_perm['rls_rules']:
                        client.create_rls_rule(
                            dataset_id=dataset_perm['dataset_id'],
                            role_name=rule.get('role_name', 'default'),
                            filter_sql=rule['filter_sql'],
                            description=rule.get('description')
                        )
        
        return jsonify({'message': 'Permissions updated successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 500

# IAM Integration Routes
@app.route('/api/iam/config', methods=['GET'])
@admin_required
def get_iam_config():
    conn = get_db_connection()
    config = conn.execute('SELECT * FROM iam_config').fetchone()
    conn.close()
    
    if config:
        config_dict = dict(config)
        config_dict['config_json'] = json.loads(config_dict['config_json'])
        return jsonify(config_dict)
    
    return jsonify({})

@app.route('/api/iam/config', methods=['POST'])
@admin_required
def save_iam_config():
    data = request.json
    try:
        conn = get_db_connection()
        
        # Check if config exists
        existing = conn.execute('SELECT id FROM iam_config').fetchone()
        
        if existing:
            conn.execute('''
                UPDATE iam_config 
                SET provider_type = ?, config_json = ?, enabled = ?
                WHERE id = ?
            ''', (data['provider_type'], json.dumps(data['config_json']), data.get('enabled', False), existing['id']))
        else:
            conn.execute('''
                INSERT INTO iam_config (provider_type, config_json, enabled)
                VALUES (?, ?, ?)
            ''', (data['provider_type'], json.dumps(data['config_json']), data.get('enabled', False)))
        
        conn.commit()
        conn.close()
        
        return jsonify({'message': 'IAM configuration saved successfully'})
    except Exception as e:
        return jsonify({'error': str(e)}), 400

@app.route('/api/iam/sync', methods=['POST'])
@admin_required
def sync_iam_users():
    """Sync users from IAM provider (SAML/SCIM)"""
    data = request.json
    target_tool = data.get('target_tool')  # 'clickhouse' or 'superset'
    connection_id = data.get('connection_id')
    default_password = data.get('default_password')
    
    if not target_tool or not connection_id or not default_password:
        return jsonify({'error': 'Missing required parameters'}), 400
    
    conn = get_db_connection()
    iam_config = conn.execute('SELECT * FROM iam_config WHERE enabled = TRUE').fetchone()
    conn.close()
    
    if not iam_config:
        return jsonify({'error': 'No enabled IAM configuration found'}), 404
    
    config = json.loads(iam_config['config_json'])
    provider_type = iam_config['provider_type']
    
    try:
        # Fetch users from IAM provider
        iam_users = []
        
        if provider_type == 'saml':
            # SAML metadata retrieval (simplified)
            # In production, use proper SAML library like python3-saml
            iam_users = fetch_saml_users(config)
        elif provider_type == 'scim':
            # SCIM user retrieval
            iam_users = fetch_scim_users(config)
        
        # Provision users in target tool
        provisioned = []
        failed = []
        
        for user in iam_users:
            try:
                if target_tool == 'clickhouse':
                    provision_clickhouse_user(connection_id, user['username'], default_password)
                elif target_tool == 'superset':
                    provision_superset_user(connection_id, user, default_password)
                
                provisioned.append(user['username'])
            except Exception as e:
                failed.append({'username': user['username'], 'error': str(e)})
        
        return jsonify({
            'message': 'Sync completed',
            'provisioned': provisioned,
            'failed': failed
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def fetch_saml_users(config):
    """Fetch users from SAML IdP (simplified implementation)"""
    # In production, implement proper SAML metadata parsing
    # This is a placeholder
    return [{'username': 'saml_user', 'email': 'user@example.com'}]

def fetch_scim_users(config):
    """Fetch users from SCIM endpoint"""
    import requests
    
    base_url = config.get('base_url')
    token = config.get('token')
    
    headers = {'Authorization': f'Bearer {token}'}
    response = requests.get(f'{base_url}/Users', headers=headers)
    response.raise_for_status()
    
    users_data = response.json()
    users = []
    
    for user in users_data.get('Resources', []):
        users.append({
            'username': user.get('userName'),
            'email': user.get('emails', [{}])[0].get('value'),
            'first_name': user.get('name', {}).get('givenName'),
            'last_name': user.get('name', {}).get('familyName')
        })
    
    return users

def provision_clickhouse_user(connection_id, username, password):
    """Provision a user in ClickHouse"""
    db_conn = get_db_connection()
    ch_conn = db_conn.execute('SELECT * FROM clickhouse_connections WHERE id = ?', (connection_id,)).fetchone()
    db_conn.close()
    
    if not ch_conn:
        raise Exception('Connection not found')
    
    client = clickhouse_connect.get_client(
        host=ch_conn['host'],
        port=ch_conn['port'],
        username=ch_conn['username'],
        password=ch_conn['password'],
        secure=ch_conn['secure']
    )
    
    client.command(f"CREATE USER IF NOT EXISTS {username} IDENTIFIED BY '{password}'")

def provision_superset_user(connection_id, user_data, password):
    """Provision a user in Superset"""
    db_conn = get_db_connection()
    superset_conn = db_conn.execute('SELECT * FROM superset_connections WHERE id = ?', (connection_id,)).fetchone()
    db_conn.close()
    
    if not superset_conn:
        raise Exception('Connection not found')
    
    client = SupersetClient(
        base_url=superset_conn['base_url'],
        username=superset_conn['username'],
        password=superset_conn['password']
    )
    
    user_payload = {
        'username': user_data['username'],
        'email': user_data.get('email', f"{user_data['username']}@example.com"),
        'first_name': user_data.get('first_name', user_data['username']),
        'last_name': user_data.get('last_name', 'User'),
        'password': password,
        'roles': ['Public']
    }
    
    client.create_user(user_payload)

if __name__ == '__main__':
    # Initialize database
    init_db()
    
    # Run the application
    app.run(host='0.0.0.0', port=5000, debug=os.environ.get('DEBUG', 'false').lower() == 'true')
