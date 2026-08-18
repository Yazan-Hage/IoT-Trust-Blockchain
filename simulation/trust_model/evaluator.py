class TrustEvaluator:
    def __init__(self, bridge):
        self.bridge = bridge
        self.reputation_scores = {}
        self.device_macs = {} # Registry for MAC address authentication
        self.last_battery = {} # Track last known battery levels
        self.rate_limit = {} # {dev_id: {"last_step": 0, "count": 0}}
        self.ddos_strikes = {} # {dev_id: int}
        self.temp_bans = {} # {dev_id: expire_timestamp}
        self.isolation_reasons = {} # {dev_id: reason_string}
        self.history = []
        self.MAX_REP = 100
        self.MIN_REP = 0
        self.INITIAL_REP = 60
        self.PENALTY = 10
        self.REWARD = 2
        self.VALID_RANGE = (10.0, 28.0)
        
        import os
        import sqlite3
        import json
        
        # Dynamic path resolution to find the dashboard folder relative to this file
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_dir = os.path.dirname(os.path.dirname(current_dir))
        self.dashboard_dir = os.path.join(project_dir, "dashboard")
        
        if not os.path.exists(self.dashboard_dir):
            os.makedirs(self.dashboard_dir, exist_ok=True)
            
        # Load persisted isolation reasons if they exist
        reasons_file = os.path.join(self.dashboard_dir, "isolation_reasons.json")
        if os.path.exists(reasons_file):
            try:
                with open(reasons_file, "r") as f:
                    self.isolation_reasons = json.load(f)
            except:
                pass
                    
        self.db_path = os.path.join(self.dashboard_dir, "system_logs.db")
        self.init_db()

    def register_device(self, device_id, mac_address):
        self.device_macs[device_id] = mac_address
        print(f"[Evaluator] Registered Device {device_id} with MAC: {mac_address}")

    def init_db(self):
        import sqlite3
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS device_logs (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp INTEGER,
                real_time TEXT,
                device_id TEXT,
                temperature REAL,
                reputation INTEGER,
                is_isolated BOOLEAN,
                event_type TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def log_to_db(self, timestamp, device_id, temp, reputation, isolated, event_type="Normal"):
        import sqlite3
        import datetime
        real_time_str = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            conn = sqlite3.connect(self.db_path)
            cursor = conn.cursor()
            cursor.execute('''
                INSERT INTO device_logs (timestamp, real_time, device_id, temperature, reputation, is_isolated, event_type)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            ''', (timestamp, real_time_str, device_id, temp, reputation, isolated, event_type))
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"[DB Error] Failed to insert log: {e}")

    def process_external_inputs(self):
        import json
        import os
            
        # Check config
        config_path = os.path.join(self.dashboard_dir, "config.json")
        if os.path.exists(config_path):
            try:
                with open(config_path, 'r') as f:
                    config = json.load(f)
                    if "max_threshold" in config:
                        new_max = float(config["max_threshold"])
                        if self.VALID_RANGE[1] != new_max:
                            self.VALID_RANGE = (self.VALID_RANGE[0], new_max)
                            print(f"[Evaluator] Config updated. New VALID_RANGE: {self.VALID_RANGE}")
            except:
                pass

        # Check commands
        commands_path = os.path.join(self.dashboard_dir, "commands.json")
        if os.path.exists(commands_path):
            try:
                with open(commands_path, 'r') as f:
                    commands = json.load(f)
                
                if commands:
                    for cmd in commands:
                        if cmd.get("action") == "restore":
                            dev_id = cmd.get("device_id")
                            if dev_id in self.reputation_scores:
                                print(f"[Evaluator] Restoring device {dev_id} to {self.INITIAL_REP} (Probation)!")
                                self.reputation_scores[dev_id] = self.INITIAL_REP
                                self.bridge.update_reputation(dev_id, self.INITIAL_REP)
                        elif cmd.get("action") == "add_device":
                            dev_id = cmd.get("device_id")
                            mac_address = cmd.get("mac_address", "UNKNOWN")
                            print(f"[Evaluator] Spawning new device {dev_id} [{mac_address}] on the fly!")
                            if hasattr(self, 'env'):
                                # Local import to avoid circular dependency
                                import sys
                                # Add the parent directory to sys.path just in case
                                import os
                                sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                from devices.sensor import IoTDevice
                                new_dev = IoTDevice(self.env, dev_id, self.bridge, self, is_malicious=False, is_faulty=False, mac_address=mac_address)
                    
                    # Clear commands after processing
                    with open(commands_path, 'w') as f:
                        json.dump([], f)
            except:
                pass

    def log_isolated_status(self, device_id, timestamp, battery=0.0):
        self.process_external_inputs() # Ensure commands are processed even when devices are isolated
        
        # Even if isolated, we log it so it appears on the dashboard!
        if device_id not in self.reputation_scores:
            self.reputation_scores[device_id] = 20 # Show a low score initially if we just discovered it
            
        if battery > 0:
            self.last_battery[device_id] = battery
        else:
            battery = self.last_battery.get(device_id, 0.0)
            
        reason = self.isolation_reasons.get(device_id, "Isolated (Unknown Reason)")
        self.history.append({
            "timestamp": timestamp,
            "device_id": device_id,
            "data": 0.0, # Dummy data
            "reputation": self.reputation_scores[device_id],
            "isolated": True,
            "event_type": reason,
            "battery": battery
        })
        self.log_to_db(timestamp, device_id, 0.0, self.reputation_scores[device_id], True, reason)
        self.save_dashboard_data()

    def receive_payload(self, payload_str):
        self.process_external_inputs() # Ensure commands are processed
        
        import json
        try:
            # 1. JSON Parsing Check
            payload = json.loads(payload_str)
        except json.JSONDecodeError:
            print("🚨 [FIREWALL] Invalid JSON payload dropped!")
            return
            
        current_time = payload.get("timestamp", 0)
        self.check_temp_bans(current_time)
        
        dev_id = payload.get("device_id", "Unknown")
        if dev_id != "Unknown":
            if dev_id not in self.rate_limit:
                self.rate_limit[dev_id] = {"last_step": 0, "count": 0}
                
            if self.rate_limit[dev_id]["last_step"] == current_time:
                self.rate_limit[dev_id]["count"] += 1
            else:
                self.rate_limit[dev_id]["last_step"] = current_time
                self.rate_limit[dev_id]["count"] = 1
                
            if self.rate_limit[dev_id]["count"] > 2:
                # Prevent multiple strikes in the same timestamp
                if self.rate_limit[dev_id].get("handled_ddos_step") != current_time:
                    self.rate_limit[dev_id]["handled_ddos_step"] = current_time
                    self.handle_ddos(dev_id, current_time, payload.get("battery", 0.0))
                return

        # 2. Schema Check
        required_keys = {"device_id", "mac_address", "temperature", "timestamp"}
        if not required_keys.issubset(payload.keys()):
            dev_id = payload.get("device_id", "Unknown")
            print(f"🚨 [FIREWALL] Schema validation failed for {dev_id}. Dropping payload.")
            self.penalize_and_isolate(dev_id, payload.get("timestamp", 0), "Security Breach: Schema Mismatch")
            return
            
        dev_id = payload["device_id"]
        mac_address = payload["mac_address"]
        
        # 3. MAC Address Authentication (Identity Verification)
        if dev_id in self.device_macs and self.device_macs[dev_id] != mac_address:
            print(f"🚨 [FIREWALL] Identity Spoofing Attack Detected! Expected MAC for {dev_id} is {self.device_macs[dev_id]}, but got {mac_address}. Dropping payload.")
            
            # Find the true identity of the attacker by reverse-looking up the malicious MAC address
            attacker_id = None
            for registered_id, registered_mac in self.device_macs.items():
                if registered_mac == mac_address:
                    attacker_id = registered_id
                    break
            
            if attacker_id:
                print(f"🚨 [FIREWALL] Attacker Identified! Device '{attacker_id}' is trying to spoof '{dev_id}'.")
                # Punish and isolate the ACTUAL attacker, not the victim!
                self.penalize_and_isolate(attacker_id, payload.get("timestamp", 0), "Security Breach: Identity Spoofing")
            else:
                # Outside attacker (unregistered MAC). Just drop it.
                self.log_to_db(payload.get("timestamp", 0), dev_id, 0.0, self.reputation_scores.get(dev_id, 100), False, f"Blocked Spoofing Attack from unknown MAC: {mac_address}")
            return
            
        # Optional: Check for unexpected keys (like "command")
        if "command" in payload:
            print(f"🚨 [FIREWALL] Malicious command detected from {payload['device_id']}. Dropping payload.")
            self.penalize_and_isolate(payload['device_id'], payload['timestamp'], "Security Breach: Malicious Command")
            return

        dev_id = payload["device_id"]
        temp = payload["temperature"]
        ts = payload["timestamp"]
        batt = payload.get("battery", 0.0)

        # 4. Type Check
        if not isinstance(temp, (int, float)) or isinstance(temp, bool):
            print(f"🚨 [FIREWALL] Type mismatch (SQL Injection/String) from {dev_id}: {temp}. Dropping payload.")
            self.penalize_and_isolate(dev_id, ts, "Security Breach: Data Type Mismatch", batt)
            return

        # 5. Physical Bounds Check
        if temp < -50.0 or temp > 150.0:
            print(f"🚨 [FIREWALL] Impossible physical value ({temp}) from {dev_id}. Dropping payload.")
            self.penalize_and_isolate(dev_id, ts, "Security Breach: Physical Bounds Violation", batt)
            return

        # Passed Firewall!
        self.evaluate_data(dev_id, temp, ts, batt)

    def penalize_and_isolate(self, device_id, timestamp, reason, battery=0.0):
        if device_id == "Unknown" or not device_id:
            return
            
        if device_id not in self.reputation_scores:
            self.reputation_scores[device_id] = self.INITIAL_REP
            
        if battery > 0:
            self.last_battery[device_id] = battery
        else:
            battery = self.last_battery.get(device_id, 0.0)
            
        # Huge penalty for firewall violation
        self.reputation_scores[device_id] = self.MIN_REP
        print(f"[Evaluator] Device {device_id} penalized to MIN_REP due to firewall violation: {reason}")
        self.bridge.update_reputation(device_id, self.MIN_REP)
        self.isolation_reasons[device_id] = reason
        
        # Log it
        isolated_status = self.bridge.is_device_isolated(device_id)
        self.history.append({
            "timestamp": timestamp,
            "device_id": device_id,
            "data": 0.0,
            "reputation": self.MIN_REP,
            "isolated": isolated_status,
            "event_type": reason,
            "battery": battery
        })
        self.log_to_db(timestamp, device_id, 0.0, self.MIN_REP, isolated_status, reason)
        self.save_dashboard_data()

    def evaluate_data(self, device_id, data_value, timestamp, battery=0.0):
        self.process_external_inputs()
        if device_id not in self.reputation_scores:
            self.reputation_scores[device_id] = self.INITIAL_REP
            
        if battery > 0:
            self.last_battery[device_id] = battery
        else:
            battery = self.last_battery.get(device_id, 0.0)

        current_rep = self.reputation_scores[device_id]
        
        # Check Plausibility
        if self.VALID_RANGE[0] <= data_value <= self.VALID_RANGE[1]:
            # Normal behavior
            new_rep = min(self.MAX_REP, current_rep + self.REWARD)
        else:
            # Anomalous behavior
            new_rep = max(self.MIN_REP, current_rep - self.PENALTY)
            
        if new_rep != current_rep:
            self.reputation_scores[device_id] = new_rep
            print(f"[Evaluator] Device {device_id} reputation updated to {new_rep}")
            # Update smart contract
            self.bridge.update_reputation(device_id, new_rep)

        if self.reputation_scores[device_id] < 30 and device_id not in self.isolation_reasons:
            self.isolation_reasons[device_id] = "Repeated Anomalous Data (Reputation below threshold)"
            
        # Log to history
        isolated_status = self.bridge.is_device_isolated(device_id)
        self.history.append({
            "timestamp": timestamp,
            "device_id": device_id,
            "data": data_value,
            "reputation": self.reputation_scores[device_id],
            "isolated": isolated_status,
            "event_type": "Normal",
            "battery": battery
        })
        self.log_to_db(timestamp, device_id, data_value, self.reputation_scores[device_id], isolated_status, "Normal")
        self.save_dashboard_data()

    def save_dashboard_data(self):
        import json
        import os
        dashboard_dir = self.dashboard_dir
        
        with open(os.path.join(dashboard_dir, "dashboard_data.json"), "w") as f:
            json.dump(self.history, f)
            
        with open(os.path.join(dashboard_dir, "device_macs.json"), "w") as f:
            json.dump(self.device_macs, f)
            
        with open(os.path.join(dashboard_dir, "isolation_reasons.json"), "w") as f:
            json.dump(self.isolation_reasons, f)

    def check_temp_bans(self, current_time):
        expired = []
        for dev_id, expire_time in self.temp_bans.items():
            if current_time >= expire_time:
                expired.append(dev_id)
                
        for dev_id in expired:
            print(f"✅ [FIREWALL] Temporary ban expired for {dev_id}. Restoring...")
            del self.temp_bans[dev_id]
            self.reputation_scores[dev_id] = 60
            self.bridge.update_reputation(dev_id, 60)
            self.isolation_reasons.pop(dev_id, None)
            
            self.history.append({
                "timestamp": current_time,
                "device_id": dev_id,
                "data": 0.0,
                "reputation": 60,
                "isolated": False,
                "event_type": "Ban Lifted",
                "battery": self.last_battery.get(dev_id, 0.0)
            })
            self.save_dashboard_data()

    def handle_ddos(self, device_id, timestamp, battery):
        if device_id not in self.ddos_strikes:
            self.ddos_strikes[device_id] = 0
            
        self.ddos_strikes[device_id] += 1
        
        if self.ddos_strikes[device_id] == 1:
            print(f"🚨 [FIREWALL] DDoS Attack from {device_id}! Strike 1: Temporary Ban for 5 steps.")
            self.temp_bans[device_id] = timestamp + 5
            self.reputation_scores[device_id] = 29
            self.bridge.update_reputation(device_id, 29)
            self.isolation_reasons[device_id] = "Security Breach: DDoS Attack (Strike 1 - Temp Isolated)"
            
            if battery > 0: self.last_battery[device_id] = battery
            self.history.append({
                "timestamp": timestamp,
                "device_id": device_id,
                "data": 0.0,
                "reputation": 29,
                "isolated": True,
                "event_type": "Security Breach: DDoS Attack (Strike 1 - Temp Isolated)",
                "battery": battery
            })
            self.save_dashboard_data()
        else:
            print(f"🚨 [FIREWALL] DDoS Attack from {device_id}! Strike 2: Permanent Ban.")
            self.penalize_and_isolate(device_id, timestamp, "Security Breach: DDoS Attack (Strike 2 - Permanent Ban)", battery)



