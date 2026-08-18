import simpy
import random

class IoTDevice:
    def __init__(self, env, device_id, bridge, evaluator, is_malicious=False, is_faulty=False, mac_address='00:00:00:00:00:00'):
        self.env = env
        self.device_id = device_id
        self.mac_address = mac_address
        self.bridge = bridge
        self.evaluator = evaluator
        self.is_malicious = is_malicious
        self.is_faulty = is_faulty
        self.battery = 100.0
        
        # Register MAC with the Trust Evaluator Firewall
        if hasattr(self.evaluator, 'register_device'):
            self.evaluator.register_device(device_id, mac_address)
        
        # Register on blockchain
        self.bridge.register_device(device_id)
        
        # Start data generation process
        self.action = env.process(self.run())

    def generate_data(self):
        base_temp = 25.0
        
        # ACT NORMAL until step 15
        if self.env.now < 15:
            return base_temp + random.uniform(-1.0, 1.0)
            
        if self.is_malicious:
            # Random high noise for malicious
            return base_temp + random.uniform(20.0, 50.0)
        elif self.is_faulty:
            # Gradual drift for faulty
            return base_temp + (self.env.now * 0.1)
        else:
            # Normal data with small noise
            return base_temp + random.uniform(-1.0, 1.0)

    def run(self):
        import time
        while True:
            # Wait 1 time unit (e.g., 1 minute in simpy)
            yield self.env.timeout(1)
            
            # Real-world delay so we can watch the dashboard update live!
            time.sleep(0.5)
            
            # Check if isolated before sending
            is_isolated = self.bridge.is_device_isolated(self.device_id)
            if is_isolated:
                print(f"[{self.env.now}] Device {self.device_id} is ISOLATED. Skipping data transmission.")
                if hasattr(self.evaluator, 'log_isolated_status'):
                    self.evaluator.log_isolated_status(self.device_id, self.env.now, round(self.battery, 1))
                continue

            data = self.generate_data()
            
                        # Consume battery (slowed down: drops approx 1% every 5 steps)
            self.battery -= random.uniform(0.1, 0.3)
            if self.battery < 0:
                self.battery = 0.0
            
            import json
            
                        # Simulate JSON payload
            payload = {
                "device_id": self.device_id,
                "mac_address": self.mac_address,
                "temperature": data,
                "timestamp": self.env.now,
                "battery": round(self.battery, 1)
            }
            
            # Attack logic delayed until step 15 to allow dashboard demonstration of normal state
            attack_type = 'normal'
            if self.env.now >= 15:
                if self.is_faulty and random.random() < 0.3:
                    attack_type = 'ddos'
                elif self.is_malicious and random.random() < 0.8:
                    attack_type = random.choice(['sql_injection', 'bad_type', 'missing_field', 'out_of_bounds', 'identity_spoofing'])
                    if attack_type == 'sql_injection':
                        payload["temperature"] = "DROP TABLE device_logs;"
                    elif attack_type == 'bad_type':
                        payload["temperature"] = "twenty-five"
                    elif attack_type == 'missing_field':
                        del payload["temperature"]
                        payload["command"] = "hack_network"
                elif attack_type == 'out_of_bounds':
                    payload["temperature"] = 999999.0
                elif attack_type == 'identity_spoofing':
                    # Pretend to be a trusted device but with wrong MAC!
                    payload["device_id"] = "dev_normal"
                    
            payload_str = json.dumps(payload)
            
            # Send payload to evaluator's firewall
            # If DDoS, send 5 times instantly
            send_count = 5 if attack_type == 'ddos' else 1
            for _ in range(send_count):
                print(f"[{self.env.now}] Device {self.device_id} sending payload: {payload_str}")
                if hasattr(self.evaluator, 'receive_payload'):
                    self.evaluator.receive_payload(payload_str)
                else:
                    self.evaluator.evaluate_data(self.device_id, data, self.env.now)


