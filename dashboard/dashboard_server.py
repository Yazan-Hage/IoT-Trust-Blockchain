from flask import Flask, send_from_directory, request, jsonify, session, redirect, url_for
import os
import json
import time
import sqlite3
from werkzeug.security import check_password_hash

app = Flask(__name__, static_url_path='', static_folder='.')
app.secret_key = 'super_secret_key_for_iot_trust'

COMMANDS_FILE = "commands.json"
CONFIG_FILE = "config.json"

SAVED_DEVICES_FILE = "saved_devices.json"
DB_PATH = "system_logs.db"

@app.before_request
def require_login():
    allowed_routes = ['login', 'api_login', 'static']
    
    if request.endpoint in allowed_routes:
        return
        
    if request.path.endswith('.css') or request.path.endswith('.js') or request.path.endswith('.json') or request.path.endswith('.mp3'):
        return

    if 'user_id' not in session:
        if request.path.startswith('/api/'):
            return jsonify({"error": "Unauthorized"}), 401
        return redirect(url_for('login'))

@app.route('/login')
def login():
    if 'user_id' in session:
        return redirect(url_for('index'))
    return send_from_directory('.', 'login.html')

@app.route('/api/login', methods=['POST'])
def api_login():
    data = request.json
    username = data.get('username')
    password = data.get('password')
    
    if not os.path.exists(DB_PATH):
        return jsonify({"error": "Database not initialized"}), 500
        
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    # Check if users table exists first to avoid crash if DB is fresh
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='users'")
    if not cursor.fetchone():
        conn.close()
        return jsonify({"error": "Admin user not configured"}), 500
        
    cursor.execute("SELECT id, password_hash FROM users WHERE username = ?", (username,))
    user = cursor.fetchone()
    conn.close()
    
    if user and check_password_hash(user[1], password):
        session['user_id'] = user[0]
        return jsonify({"success": True, "message": "Login successful"})
    
    return jsonify({"error": "Invalid username or password"}), 401

@app.route('/api/logout', methods=['POST'])
def api_logout():
    session.pop('user_id', None)
    return jsonify({"success": True, "message": "Logged out successfully"})

@app.route('/')
def index():
    return send_from_directory('.', 'index.html')

@app.route('/api/restore', methods=['POST'])
def restore_device():
    data = request.json
    device_id = data.get('device_id')
    
    if not device_id:
        return jsonify({"error": "No device_id provided"}), 400
        
    # Append command to commands.json for the Ubuntu simulator to pick up
    commands = []
    if os.path.exists(COMMANDS_FILE):
        try:
            with open(COMMANDS_FILE, 'r') as f:
                commands = json.load(f)
        except:
            commands = []
            
    commands.append({
        "action": "restore",
        "device_id": device_id,
        "timestamp": int(time.time())
    })
    
    with open(COMMANDS_FILE, 'w') as f:
        json.dump(commands, f)
        
    return jsonify({"success": True, "message": f"Restore command sent for {device_id}"})

@app.route('/api/config', methods=['POST'])
def update_config():
    data = request.json
    max_threshold = data.get('max_threshold')
    
    if max_threshold is None:
        return jsonify({"error": "No max_threshold provided"}), 400
        
    # Write to config.json
    config = {"max_threshold": float(max_threshold)}
    with open(CONFIG_FILE, 'w') as f:
        json.dump(config, f)
        
    return jsonify({"success": True, "message": f"Config updated. Max threshold: {max_threshold}"})

@app.route('/api/add_device', methods=['POST'])
def add_device():
    data = request.json
    device_id = data.get('device_id')
    mac_address = data.get('mac_address', '00:00:00:00:00:00')
    
    if not device_id:
        return jsonify({"error": "No device_id provided"}), 400
        
    # Read saved devices to check for duplicates and Sybil attacks
    saved_devices = []
    if os.path.exists(SAVED_DEVICES_FILE):
        try:
            with open(SAVED_DEVICES_FILE, 'r') as f:
                saved_devices = json.load(f)
        except:
            saved_devices = []
            
        # Check if MAC already exists or Device ID exists
    exists = False
    for i, dev in enumerate(saved_devices):
        if isinstance(dev, str) and dev == device_id:
            return jsonify({"error": f"Device ID {device_id} is already registered!"}), 400
        elif isinstance(dev, dict):
            if dev.get("device_id") == device_id:
                return jsonify({"error": f"Device ID {device_id} is already registered!"}), 400
            # The Sybil Attack Protection: Block if MAC exists on a DIFFERENT device
            if dev.get("mac_address") == mac_address and mac_address != '00:00:00:00:00:00' and dev.get("device_id") != device_id:
                return jsonify({"error": f"Sybil Attack Blocked: MAC Address {mac_address} is already assigned to {dev.get('device_id')}!"}), 400

    # 1. Send command to simulator
    commands = []
    if os.path.exists(COMMANDS_FILE):
        try:
            with open(COMMANDS_FILE, 'r') as f:
                commands = json.load(f)
        except:
            commands = []
            
    commands.append({
        "action": "add_device",
        "device_id": device_id,
        "mac_address": mac_address,
        "timestamp": int(time.time())
    })
    
    with open(COMMANDS_FILE, 'w') as f:
        json.dump(commands, f)
        
    if not exists:
        saved_devices.append({"device_id": device_id, "mac_address": mac_address})
        with open(SAVED_DEVICES_FILE, 'w') as f:
            json.dump(saved_devices, f)
        
    return jsonify({"success": True, "message": f"Add device command sent and saved for {device_id} [{mac_address}]"})

@app.route('/api/device_macs', methods=['GET'])
def get_device_macs():
    macs_file = "device_macs.json"
    if not os.path.exists(macs_file):
        return jsonify({})
    try:
        with open(macs_file, 'r') as f:
            macs = json.load(f)
        return jsonify(macs)
    except:
        return jsonify({})

@app.route('/api/logs', methods=['GET'])
def get_logs():
    if not os.path.exists(DB_PATH):
        return jsonify([])
        
    try:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()
        # Fetch the last 100 logs, descending order
        cursor.execute("SELECT * FROM device_logs ORDER BY id DESC LIMIT 100")
        rows = cursor.fetchall()
        conn.close()
        
        logs = [dict(row) for row in rows]
        return jsonify(logs)
    except Exception as e:
        return jsonify({"error": str(e)}), 500

if __name__ == '__main__':
    print("Starting IoT Trust Dashboard Server (Flask)...")
    print("Serving on http://127.0.0.1:8000")
    # Initialize empty files if they don't exist
    if not os.path.exists(COMMANDS_FILE):
        with open(COMMANDS_FILE, 'w') as f:
            json.dump([], f)
    if not os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, 'w') as f:
            json.dump({"max_threshold": 28.0}, f)
    if not os.path.exists(SAVED_DEVICES_FILE):
        with open(SAVED_DEVICES_FILE, 'w') as f:
            json.dump([], f)
            
    app.run(host='0.0.0.0', port=8000, debug=True)



