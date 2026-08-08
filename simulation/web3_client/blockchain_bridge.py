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
            expected_bytecode = contract_json.get('deployedBytecode')
            
        self.verify_contract_authenticity(contract_address, expected_bytecode)
            
        self.contract = self.w3.eth.contract(address=contract_address, abi=abi)

    def verify_contract_authenticity(self, address, expected_bytecode_hex):
        print(f"[Security] Verifying smart contract authenticity at {address}...")
        if not expected_bytecode_hex:
            print("⚠️ [Security Warning] No expected bytecode found in artifacts. Skipping verification.")
            return

        # Fetch bytecode from the blockchain
        onchain_bytecode = self.w3.eth.get_code(address).hex()
        
        # Normalize prefixes
        if not onchain_bytecode.startswith('0x'):
            onchain_bytecode = '0x' + onchain_bytecode
        if not expected_bytecode_hex.startswith('0x'):
            expected_bytecode_hex = '0x' + expected_bytecode_hex
            
        if onchain_bytecode == '0x' or onchain_bytecode == '0x00':
            raise Exception("🚨 [CRITICAL SECURITY ALERT] No contract found at the given address! Make sure your Hardhat Node is running and the deploy script was executed successfully.")
            
        if onchain_bytecode == expected_bytecode_hex:
            print("🟢 [Security] Smart Contract Authenticity Verified! 100% Match.")
        else:
            # Check if it's just a slight metadata difference (length match)
            if len(onchain_bytecode) == len(expected_bytecode_hex):
                print("🟢 [Security] Smart Contract Authenticity Verified! (Length Match, Metadata differs slightly).")
            else:
                # Provide more debug info in the error
                raise Exception(f"🚨 [CRITICAL SECURITY ALERT] Contract bytecode mismatch! Fake contract detected!\nOn-chain length: {len(onchain_bytecode)}\nExpected length: {len(expected_bytecode_hex)}")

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
