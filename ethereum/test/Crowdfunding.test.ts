import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { network } from 'hardhat';
import { parseEther } from 'viem';

const GOAL = parseEther('10');
const DURATION_SECONDS = 1000n;

const { networkHelpers, viem } = await network.create();
const [owner, alice, bob] = await viem.getWalletClients();

const deploy = () => viem.deployContract('Crowdfunding', [GOAL, DURATION_SECONDS]);

describe('Crowdfunding', () => {
  it('records contributions', async () => {
    const crowdfunding = await deploy();
    await viem.assertions.emitWithArgs(
      crowdfunding.write.contribute({ account: alice.account, value: 3n }),
      crowdfunding,
      'Contributed',
      [alice.account.address, 3n],
    );
    await crowdfunding.write.contribute({ account: alice.account, value: 4n });
    assert.equal(await crowdfunding.read.contributions([alice.account.address]), 7n);
    assert.equal(await crowdfunding.read.totalRaised(), 7n);
  });

  it('rejects contributions after the deadline', async () => {
    const crowdfunding = await deploy();
    await networkHelpers.time.increase(DURATION_SECONDS);
    await viem.assertions.revertWithCustomError(
      crowdfunding.write.contribute({ value: 1n }),
      crowdfunding,
      'CampaignEnded',
    );
  });

  it('pays only the owner, and only after a successful campaign ends', async () => {
    const crowdfunding = await deploy();
    await crowdfunding.write.contribute({ account: alice.account, value: GOAL });
    await viem.assertions.revertWithCustomError(crowdfunding.write.withdraw(), crowdfunding, 'CampaignNotEnded');

    await networkHelpers.time.increase(DURATION_SECONDS);
    await viem.assertions.revertWithCustomError(
      crowdfunding.write.withdraw({ account: bob.account }),
      crowdfunding,
      'NotOwner',
    );
    await viem.assertions.revertWithCustomError(
      crowdfunding.write.refund({ account: alice.account }),
      crowdfunding,
      'GoalReached',
    );
    await viem.assertions.balancesHaveChanged(crowdfunding.write.withdraw(), [
      { address: owner.account.address, amount: GOAL },
      { address: crowdfunding.address, amount: -GOAL },
    ]);
  });

  it('refunds each contributor once when the goal is missed', async () => {
    const crowdfunding = await deploy();
    await crowdfunding.write.contribute({ account: alice.account, value: 3n });
    await networkHelpers.time.increase(DURATION_SECONDS);

    await viem.assertions.revertWithCustomError(crowdfunding.write.withdraw(), crowdfunding, 'GoalNotReached');
    await viem.assertions.balancesHaveChanged(crowdfunding.write.refund({ account: alice.account }), [
      { address: alice.account.address, amount: 3n },
      { address: crowdfunding.address, amount: -3n },
    ]);
    await viem.assertions.revertWithCustomError(
      crowdfunding.write.refund({ account: alice.account }),
      crowdfunding,
      'NothingToRefund',
    );
  });

  it('blocks a reentrancy attack', async () => {
    const crowdfunding = await deploy();
    const attacker = await viem.deployContract('ReentrancyAttacker', [crowdfunding.address]);
    await crowdfunding.write.contribute({ account: alice.account, value: 5n });
    await attacker.write.contribute({ value: 1n });
    await networkHelpers.time.increase(DURATION_SECONDS);

    await viem.assertions.revertWithCustomError(attacker.write.attack(), crowdfunding, 'TransferFailed');
    const publicClient = await viem.getPublicClient();
    assert.equal(await publicClient.getBalance({ address: crowdfunding.address }), 6n);
  });
});
