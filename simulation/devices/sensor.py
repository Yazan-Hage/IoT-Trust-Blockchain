import simpy
import random

class IoTDevice:
    def __init__(self, env, device_id, bridge, evaluator, is_malicious=False, is_faulty=False):
        self.env = env
        self.device_id = device_id
        self.bridge = bridge
        self.evaluator = evaluator
        self.is_malicious = is_malicious
        self.is_faulty = is_faulty
        
        # Register on blockchain
        self.bridge.register_device(device_id)
        
        # Start data generation process
        self.action = env.process(self.run())

    def generate_data(self):
        base_temp = 25.0
        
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
                    self.evaluator.log_isolated_status(self.device_id, self.env.now)
                continue

            data = self.generate_data()
            print(f"[{self.env.now}] Device {self.device_id} sent data: {data:.2f}")
            
            # Send data to evaluator
            self.evaluator.evaluate_data(self.device_id, data, self.env.now)
