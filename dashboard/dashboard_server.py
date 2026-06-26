from flask import Flask, send_from_directory, request, jsonify
import os
import json
import time

app = Flask(__name__, static_url_path='', static_folder='.')

COMMANDS_FILE = "commands.json"
CONFIG_FILE = "config.json"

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
    
    if not device_id:
        return jsonify({"error": "No device_id provided"}), 400
        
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
        "timestamp": int(time.time())
    })
    
    with open(COMMANDS_FILE, 'w') as f:
        json.dump(commands, f)
        
    return jsonify({"success": True, "message": f"Add device command sent for {device_id}"})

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
            
    app.run(host='127.0.0.1', port=8000, debug=True)
