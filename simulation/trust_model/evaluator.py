class TrustEvaluator:
    def __init__(self, bridge):
        self.bridge = bridge
        self.reputation_scores = {}
        self.history = []
        self.MAX_REP = 100
        self.MIN_REP = 0
        self.PENALTY = 10
        self.REWARD = 2
        
        self.VALID_RANGE = (10.0, 28.0)

    def process_external_inputs(self):
        import json
        import os
        dashboard_dir = "/mnt/hgfs/IoT-Trust-Blockchain/dashboard"
        if not os.path.exists(dashboard_dir):
            dashboard_dir = "../dashboard"
            
        # Check config
        config_path = os.path.join(dashboard_dir, "config.json")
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
        commands_path = os.path.join(dashboard_dir, "commands.json")
        if os.path.exists(commands_path):
            try:
                with open(commands_path, 'r') as f:
                    commands = json.load(f)
                
                if commands:
                    for cmd in commands:
                        if cmd.get("action") == "restore":
                            dev_id = cmd.get("device_id")
                            if dev_id in self.reputation_scores:
                                print(f"[Evaluator] Restoring device {dev_id} to 100!")
                                self.reputation_scores[dev_id] = self.MAX_REP
                                self.bridge.update_reputation(dev_id, self.MAX_REP)
                        elif cmd.get("action") == "add_device":
                            dev_id = cmd.get("device_id")
                            print(f"[Evaluator] Spawning new device {dev_id} on the fly!")
                            if hasattr(self, 'env'):
                                # Local import to avoid circular dependency
                                import sys
                                # Add the parent directory to sys.path just in case
                                import os
                                sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
                                from devices.sensor import IoTDevice
                                new_dev = IoTDevice(self.env, dev_id, self.bridge, self, is_malicious=False, is_faulty=False)
                    
                    # Clear commands after processing
                    with open(commands_path, 'w') as f:
                        json.dump([], f)
            except:
                pass

    def log_isolated_status(self, device_id, timestamp):
        # Even if isolated, we log it so it appears on the dashboard!
        if device_id not in self.reputation_scores:
            self.reputation_scores[device_id] = 20 # Show a low score initially if we just discovered it
            
        self.history.append({
            "timestamp": timestamp,
            "device_id": device_id,
            "data": 0.0, # Dummy data
            "reputation": self.reputation_scores[device_id],
            "isolated": True
        })
        self.save_dashboard_data()

    def evaluate_data(self, device_id, data_value, timestamp):
        self.process_external_inputs()
        if device_id not in self.reputation_scores:
            self.reputation_scores[device_id] = self.MAX_REP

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
            
        # Log to history
        self.history.append({
            "timestamp": timestamp,
            "device_id": device_id,
            "data": data_value,
            "reputation": self.reputation_scores[device_id],
            "isolated": self.bridge.is_device_isolated(device_id)
        })
        
        self.save_dashboard_data()

    def save_dashboard_data(self):
        import json
        import os
        # Save directly to the shared folder so Windows can read it in real-time
        dashboard_dir = "/mnt/hgfs/IoT-Trust-Blockchain/dashboard"
        if not os.path.exists(dashboard_dir):
            try:
                os.makedirs(dashboard_dir)
            except:
                dashboard_dir = "../dashboard"
                if not os.path.exists(dashboard_dir):
                    os.makedirs(dashboard_dir)
                    
        with open(os.path.join(dashboard_dir, "dashboard_data.json"), "w") as f:
            json.dump(self.history, f)
