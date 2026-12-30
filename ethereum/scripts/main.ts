import { network } from 'hardhat';
import { BaseError, ContractFunctionRevertedError, formatEther, parseEther } from 'viem';

const GOAL = parseEther('10');
const DURATION_SECONDS = 7n * 24n * 60n * 60n;

const { networkHelpers, viem } = await network.create();
const publicClient = await viem.getPublicClient();
const [owner, alice, bob] = await viem.getWalletClients();

const printTransaction = async (label: string, hash: `0x${string}`) => {
  const receipt = await publicClient.waitForTransactionReceipt({ hash });
  console.log(`  ${label} (block ${receipt.blockNumber}, ${receipt.gasUsed} gas)`);
};

const printBalances = async (address: `0x${string}`) => {
  const accounts = {
    owner: owner.account.address,
    alice: alice.account.address,
    bob: bob.account.address,
    contract: address,
  };
  for (const [name, account] of Object.entries(accounts)) {
    const balance = await publicClient.getBalance({ address: account });
    console.log(`    ${name.padEnd(8)} ${Number(formatEther(balance)).toFixed(4)} ETH`);
  }
};

const runCampaign = async (bobContribution: string) => {
  const crowdfunding = await viem.deployContract('Crowdfunding', [GOAL, DURATION_SECONDS]);
  console.log(`  Owner deploys the contract at ${crowdfunding.address}`);

  await printTransaction(
    'Alice contributes 6 ETH',
    await crowdfunding.write.contribute({ account: alice.account, value: parseEther('6') }),
  );
  await printTransaction(
    `Bob contributes ${bobContribution} ETH`,
    await crowdfunding.write.contribute({ account: bob.account, value: parseEther(bobContribution) }),
  );
  await printBalances(crowdfunding.address);

  await networkHelpers.time.increase(DURATION_SECONDS);
  console.log('  7 days pass');
  return crowdfunding;
};

console.log('Campaign 1: the goal of 10 ETH is reached');
const fundedCampaign = await runCampaign('5');
await printTransaction('Owner withdraws', await fundedCampaign.write.withdraw());
await printBalances(fundedCampaign.address);

console.log('\nCampaign 2: the goal of 10 ETH is missed');
const failedCampaign = await runCampaign('1');
try {
  await failedCampaign.write.withdraw();
} catch (error) {
  const revert = error instanceof BaseError && error.walk((cause) => cause instanceof ContractFunctionRevertedError);
  if (!(revert instanceof ContractFunctionRevertedError)) throw error;
  console.log(`  Owner tries to withdraw: rejected with ${revert.data?.errorName}`);
}
await printTransaction('Alice takes a refund', await failedCampaign.write.refund({ account: alice.account }));
await printTransaction('Bob takes a refund', await failedCampaign.write.refund({ account: bob.account }));
await printBalances(failedCampaign.address);

console.log('\nEvents of campaign 2');
for (const event of await publicClient.getContractEvents({
  address: failedCampaign.address,
  abi: failedCampaign.abi,
  fromBlock: 0n,
})) {
  const { contributor, amount } = event.args as { contributor: string; amount: bigint };
  console.log(`  ${event.eventName}: ${contributor} ${formatEther(amount)} ETH`);
}
