import json
from web3 import Web3
import matplotlib.pyplot as plt
import os

def main():
    RPC_URL = "http://127.0.0.1:8545"
    
    deploy_output = "../blockchain/deploy_output.json"
    if not os.path.exists(deploy_output):
        print("Contract not deployed.")
        return
        
    with open(deploy_output, 'r') as f:
        deploy_info = json.load(f)
        
    CONTRACT_ADDRESS = deploy_info["address"]
    ABI_PATH = "../blockchain/artifacts/contracts/ReputationManager.sol/ReputationManager.json"
    
    w3 = Web3(Web3.HTTPProvider(RPC_URL))
    with open(ABI_PATH, 'r') as f:
        contract_json = json.load(f)
        abi = contract_json['abi']
        
    contract = w3.eth.contract(address=CONTRACT_ADDRESS, abi=abi)
    
    # Fetch ReputationUpdated events
    events = contract.events.ReputationUpdated.get_logs(from_block=0)
    
    device_histories = {}
    
    for event in events:
        dev_id = event.args.deviceId
        new_rep = event.args.newReputation
        block_num = event.blockNumber
        
        if dev_id not in device_histories:
            device_histories[dev_id] = {'blocks': [0], 'reputations': [100]}
            
        device_histories[dev_id]['blocks'].append(block_num)
        device_histories[dev_id]['reputations'].append(new_rep)

    plt.figure(figsize=(10, 6))
    for dev_id, history in device_histories.items():
        plt.plot(history['blocks'], history['reputations'], marker='o', label=dev_id)
        
    plt.axhline(y=30, color='r', linestyle='--', label='Isolation Threshold (30)')
    
    plt.title('IoT Device Reputation over Time (Blockchain Events)')
    plt.xlabel('Block Number')
    plt.ylabel('Reputation Score')
    plt.legend()
    plt.grid(True)
    
    output_path = "reputation_plot.png"
    plt.savefig(output_path)
    print(f"Plot saved to {output_path}")

if __name__ == "__main__":
    main()
