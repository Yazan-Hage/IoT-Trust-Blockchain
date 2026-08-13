from flask import Flask, send_from_directory, request, jsonify
import os
import json
import time

app = Flask(__name__, static_url_path='', static_folder='.')

COMMANDS_FILE = "commands.json"
CONFIG_FILE = "config.json"

SAVED_DEVICES_FILE = "saved_devices.json"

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
        
    # 2. Persist device for future restarts
    saved_devices = []
    if os.path.exists(SAVED_DEVICES_FILE):
        try:
            with open(SAVED_DEVICES_FILE, 'r') as f:
                saved_devices = json.load(f)
        except:
            saved_devices = []
            
    # Check if already exists (handle both old string format and new dict format)
    exists = False
    for i, dev in enumerate(saved_devices):
        if isinstance(dev, str) and dev == device_id:
            saved_devices[i] = {"device_id": device_id, "mac_address": mac_address}
            exists = True
        elif isinstance(dev, dict) and dev.get("device_id") == device_id:
            exists = True
            
    if not exists:
        saved_devices.append({"device_id": device_id, "mac_address": mac_address})
        with open(SAVED_DEVICES_FILE, 'w') as f:
            json.dump(saved_devices, f)
        
    return jsonify({"success": True, "message": f"Add device command sent and saved for {device_id} [{mac_address}]"})

@app.route('/api/logs', methods=['GET'])
def get_logs():
    import sqlite3
    db_path = "system_logs.db"
    if not os.path.exists(db_path):
        return jsonify([])
        
    try:
        conn = sqlite3.connect(db_path)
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
