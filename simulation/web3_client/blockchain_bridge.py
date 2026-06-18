import json
from web3 import Web3

class BlockchainBridge:
    def __init__(self, rpc_url, contract_address, contract_abi_path):
        self.w3 = Web3(Web3.HTTPProvider(rpc_url))
        assert self.w3.is_connected(), "Failed to connect to local blockchain (Ganache/Hardhat)"
        
        self.w3.eth.default_account = self.w3.eth.accounts[0]
        
        with open(contract_abi_path, 'r') as f:
            contract_json = json.load(f)
            abi = contract_json['abi']
            
        self.contract = self.w3.eth.contract(address=contract_address, abi=abi)

    def register_device(self, device_id):
        # Check if already registered
        status = self.contract.functions.getDeviceStatus(device_id).call()
        if not status[0]: # not registered
            tx_hash = self.contract.functions.registerDevice(device_id).transact({'from': self.w3.eth.default_account})
            self.w3.eth.wait_for_transaction_receipt(tx_hash)
            print(f"[Blockchain] Registered device: {device_id}")

    def update_reputation(self, device_id, new_reputation):
        tx_hash = self.contract.functions.updateReputation(device_id, new_reputation).transact({'from': self.w3.eth.default_account})
        self.w3.eth.wait_for_transaction_receipt(tx_hash)
        print(f"[Blockchain] Sent reputation {new_reputation} for {device_id}")

    def is_device_isolated(self, device_id):
        status = self.contract.functions.getDeviceStatus(device_id).call()
        return status[2] # isIsolated boolean
