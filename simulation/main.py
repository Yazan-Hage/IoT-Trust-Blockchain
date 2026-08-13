import simpy
from devices.sensor import IoTDevice
from trust_model.evaluator import TrustEvaluator
from web3_client.blockchain_bridge import BlockchainBridge
import time
import os
import json

def main():
    print("Starting IoT Trust & Reputation Simulation...")
    RPC_URL = "http://127.0.0.1:8545"
    
    # Load contract info
    deploy_output = "../blockchain/deploy_output.json"
    if not os.path.exists(deploy_output):
        print(f"Deployment info not found at {deploy_output}. Please deploy the contract first.")
        return
        
    with open(deploy_output, 'r') as f:
        deploy_info = json.load(f)
        
    CONTRACT_ADDRESS = deploy_info["address"]
    ABI_PATH = "../blockchain/artifacts/contracts/ReputationManager.sol/ReputationManager.json"
    
    try:
        bridge = BlockchainBridge(RPC_URL, CONTRACT_ADDRESS, ABI_PATH)
    except Exception as e:
        print("Blockchain connection failed. Make sure Ganache/Hardhat network is running and contract is deployed.")
        print(e)
        return

    evaluator = TrustEvaluator(bridge)
    
    env = simpy.Environment()
    evaluator.env = env
    
    dev1 = IoTDevice(env, "dev_normal", bridge, evaluator, is_malicious=False, is_faulty=False, mac_address="00:1B:44:11:3A:B7")
    dev2 = IoTDevice(env, "dev_faulty", bridge, evaluator, is_malicious=False, is_faulty=True, mac_address="00:1B:44:11:3A:B8")
    dev3 = IoTDevice(env, "dev_malicious", bridge, evaluator, is_malicious=True, is_faulty=False, mac_address="00:1B:44:11:3A:B9")
    
    # Load dynamically saved devices
    dashboard_dir = "/mnt/hgfs/IoT-Trust-Blockchain/dashboard"
    if not os.path.exists(dashboard_dir):
        dashboard_dir = "../dashboard"
    
    saved_devices_path = os.path.join(dashboard_dir, "saved_devices.json")
    if os.path.exists(saved_devices_path):
        try:
            with open(saved_devices_path, 'r') as f:
                saved_devices = json.load(f)
            
            for dev in saved_devices:
                if isinstance(dev, str):
                    print(f"Loading saved device (legacy format): {dev}")
                    IoTDevice(env, dev, bridge, evaluator, is_malicious=False, is_faulty=False, mac_address="UNKNOWN")
                elif isinstance(dev, dict):
                    dev_id = dev.get("device_id")
                    mac_address = dev.get("mac_address", "UNKNOWN")
                    print(f"Loading saved device: {dev_id} [{mac_address}]")
                    IoTDevice(env, dev_id, bridge, evaluator, is_malicious=False, is_faulty=False, mac_address=mac_address)
        except Exception as e:
            print(f"Error loading saved devices: {e}")
    
    print("Running simulation for 5000 time steps...")
    env.run(until=5000)
    print("Simulation complete.")

if __name__ == "__main__":
    main()
