// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

contract ReputationManager {
    struct Device {
        bool isRegistered;
        uint256 reputation;
        bool isIsolated;
    }

    mapping(string => Device) public devices;
    
    uint256 public constant ISOLATION_THRESHOLD = 30;
    uint256 public constant MAX_REPUTATION = 100;
    uint256 public constant INITIAL_REPUTATION = 60;

    event DeviceRegistered(string deviceId);
    event ReputationUpdated(string deviceId, uint256 newReputation);
    event DeviceIsolated(string deviceId);
    event DeviceRestored(string deviceId);

    function registerDevice(string memory deviceId) public {
        require(!devices[deviceId].isRegistered, "Device already registered");
        devices[deviceId] = Device({
            isRegistered: true,
            reputation: INITIAL_REPUTATION,
            isIsolated: false
        });
        emit DeviceRegistered(deviceId);
    }

    function updateReputation(string memory deviceId, uint256 newReputation) public {
        require(devices[deviceId].isRegistered, "Device not registered");
        require(newReputation <= MAX_REPUTATION, "Reputation exceeds max");

        devices[deviceId].reputation = newReputation;
        emit ReputationUpdated(deviceId, newReputation);

        if (newReputation < ISOLATION_THRESHOLD && !devices[deviceId].isIsolated) {
            devices[deviceId].isIsolated = true;
            emit DeviceIsolated(deviceId);
        } else if (newReputation >= ISOLATION_THRESHOLD && devices[deviceId].isIsolated) {
            devices[deviceId].isIsolated = false;
            emit DeviceRestored(deviceId);
        }
    }

    function getDeviceStatus(string memory deviceId) public view returns (bool, uint256, bool) {
        Device memory device = devices[deviceId];
        return (device.isRegistered, device.reputation, device.isIsolated);
    }
}
