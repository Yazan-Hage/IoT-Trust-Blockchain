import hre from "hardhat";
import fs from "fs";

async function main() {
  const ReputationManager = await hre.ethers.getContractFactory("ReputationManager");
  const reputationManager = await ReputationManager.deploy();

  await reputationManager.waitForDeployment();

  const address = reputationManager.target;
  console.log(`ReputationManager deployed to ${address}`);

  fs.writeFileSync(
    "deploy_output.json",
    JSON.stringify({ address }, null, 2)
  );
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
