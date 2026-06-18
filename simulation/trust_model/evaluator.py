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

    def evaluate_data(self, device_id, data_value, timestamp):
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
