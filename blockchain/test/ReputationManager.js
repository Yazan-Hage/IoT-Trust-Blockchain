import pkg from "chai";
const { expect } = pkg;
import hre from "hardhat";

describe("ReputationManager", function () {
  let ReputationManager;
  let reputationManager;
  let owner;
  let addr1;

  beforeEach(async function () {
    ReputationManager = await hre.ethers.getContractFactory("ReputationManager");
    [owner, addr1] = await hre.ethers.getSigners();
    reputationManager = await ReputationManager.deploy();
  });

  it("Should register a device successfully", async function () {
    await reputationManager.registerDevice("device_01");
    const [isRegistered, reputation, isIsolated] = await reputationManager.getDeviceStatus("device_01");
    expect(isRegistered).to.equal(true);
    expect(reputation).to.equal(100n);
    expect(isIsolated).to.equal(false);
  });

  it("Should fail if device is already registered", async function () {
    await reputationManager.registerDevice("device_01");
    await expect(reputationManager.registerDevice("device_01")).to.be.revertedWith("Device already registered");
  });

  it("Should update reputation successfully", async function () {
    await reputationManager.registerDevice("device_01");
    await reputationManager.updateReputation("device_01", 80);
    const [, reputation, ] = await reputationManager.getDeviceStatus("device_01");
    expect(reputation).to.equal(80n);
  });

  it("Should isolate device if reputation falls below threshold", async function () {
    await reputationManager.registerDevice("device_01");
    await reputationManager.updateReputation("device_01", 20); // Threshold is 30
    const [, , isIsolated] = await reputationManager.getDeviceStatus("device_01");
    expect(isIsolated).to.equal(true);
  });

  it("Should restore device if reputation rises above threshold", async function () {
    await reputationManager.registerDevice("device_01");
    await reputationManager.updateReputation("device_01", 20); // Isolate
    let [, , isIsolated] = await reputationManager.getDeviceStatus("device_01");
    expect(isIsolated).to.equal(true);

    await reputationManager.updateReputation("device_01", 40); // Restore
    [, , isIsolated] = await reputationManager.getDeviceStatus("device_01");
    expect(isIsolated).to.equal(false);
  });
});
