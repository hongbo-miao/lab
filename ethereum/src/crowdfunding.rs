use alloy_sol_types::sol;

sol!("contracts/Crowdfunding.sol");

pub const BYTECODE: &str = include_str!(concat!(env!("OUT_DIR"), "/Crowdfunding.bin"));

#[cfg(test)]
mod tests {
    use alloy_sol_types::{SolCall, SolError, SolEvent};
    use anyhow::Result;
    use revm::primitives::{Address, U256};

    use super::{BYTECODE, Crowdfunding};
    use crate::blockchain::{Blockchain, Outcome, Receipt};

    alloy_sol_types::sol!("contracts/test/ReentrancyAttacker.sol");

    const ATTACKER_BYTECODE: &str =
        include_str!(concat!(env!("OUT_DIR"), "/ReentrancyAttacker.bin"));

    const OWNER: Address = Address::repeat_byte(0x01);
    const ALICE: Address = Address::repeat_byte(0x0a);
    const BOB: Address = Address::repeat_byte(0x0b);
    const GOAL: u64 = 10;
    const DURATION_SECONDS: u64 = 1000;

    const CONTRIBUTE: Crowdfunding::contributeCall = Crowdfunding::contributeCall {};
    const WITHDRAW: Crowdfunding::withdrawCall = Crowdfunding::withdrawCall {};
    const REFUND: Crowdfunding::refundCall = Crowdfunding::refundCall {};

    struct Fixture {
        blockchain: Blockchain,
        contract: Address,
    }

    impl Fixture {
        fn new() -> Result<Self> {
            let balance = U256::from(10).pow(U256::from(18));
            let mut blockchain =
                Blockchain::new(&[(OWNER, balance), (ALICE, balance), (BOB, balance)]);
            let constructor = Crowdfunding::constructorCall {
                goal: U256::from(GOAL),
                durationSeconds: U256::from(DURATION_SECONDS),
            };
            let contract = blockchain.deploy(OWNER, BYTECODE, &constructor)?;
            Ok(Self {
                blockchain,
                contract,
            })
        }

        fn send(&mut self, sender: Address, value: u64, call: &impl SolCall) -> Result<Outcome> {
            self.blockchain
                .send(sender, self.contract, U256::from(value), call)
        }

        fn contract_balance(&mut self) -> Result<U256> {
            self.blockchain.balance(self.contract)
        }
    }

    fn assert_success(outcome: Outcome) -> Receipt {
        match outcome {
            Outcome::Success(receipt) => receipt,
            Outcome::Revert(output) => panic!("unexpected revert: {output}"),
        }
    }

    fn assert_revert<E: SolError>(outcome: Outcome) {
        match outcome {
            Outcome::Success(_) => panic!("expected {}", E::SIGNATURE),
            Outcome::Revert(output) => assert_eq!(output[..], E::SELECTOR, "{}", E::SIGNATURE),
        }
    }

    #[test]
    fn records_contributions() -> Result<()> {
        let mut fixture = Fixture::new()?;
        let receipt = assert_success(fixture.send(ALICE, 3, &CONTRIBUTE)?);
        let event = Crowdfunding::Contributed::decode_log(&receipt.logs[0])?;
        assert_eq!(event.contributor, ALICE);
        assert_eq!(event.amount, U256::from(3));

        assert_success(fixture.send(ALICE, 4, &CONTRIBUTE)?);
        let contribution = fixture.blockchain.read(
            fixture.contract,
            &Crowdfunding::contributionsCall { contributor: ALICE },
        )?;
        assert_eq!(contribution, U256::from(7));
        Ok(())
    }

    #[test]
    fn rejects_contributions_after_the_deadline() -> Result<()> {
        let mut fixture = Fixture::new()?;
        fixture.blockchain.increase_time(DURATION_SECONDS);
        assert_revert::<Crowdfunding::CampaignEnded>(fixture.send(ALICE, 1, &CONTRIBUTE)?);
        Ok(())
    }

    #[test]
    fn pays_only_the_owner_after_a_successful_campaign() -> Result<()> {
        let mut fixture = Fixture::new()?;
        assert_success(fixture.send(ALICE, GOAL, &CONTRIBUTE)?);
        assert_revert::<Crowdfunding::CampaignNotEnded>(fixture.send(OWNER, 0, &WITHDRAW)?);

        fixture.blockchain.increase_time(DURATION_SECONDS);
        assert_revert::<Crowdfunding::NotOwner>(fixture.send(BOB, 0, &WITHDRAW)?);
        assert_revert::<Crowdfunding::GoalReached>(fixture.send(ALICE, 0, &REFUND)?);
        assert_eq!(fixture.contract_balance()?, U256::from(GOAL));
        assert_success(fixture.send(OWNER, 0, &WITHDRAW)?);
        assert_eq!(fixture.contract_balance()?, U256::ZERO);
        Ok(())
    }

    #[test]
    fn refunds_each_contributor_once_when_the_goal_is_missed() -> Result<()> {
        let mut fixture = Fixture::new()?;
        assert_success(fixture.send(ALICE, 3, &CONTRIBUTE)?);
        assert_success(fixture.send(BOB, 2, &CONTRIBUTE)?);
        assert_revert::<Crowdfunding::CampaignNotEnded>(fixture.send(ALICE, 0, &REFUND)?);

        fixture.blockchain.increase_time(DURATION_SECONDS);
        assert_revert::<Crowdfunding::GoalNotReached>(fixture.send(OWNER, 0, &WITHDRAW)?);
        assert_success(fixture.send(ALICE, 0, &REFUND)?);
        assert_eq!(fixture.contract_balance()?, U256::from(2));
        assert_revert::<Crowdfunding::NothingToRefund>(fixture.send(ALICE, 0, &REFUND)?);
        Ok(())
    }

    #[test]
    fn blocks_a_reentrancy_attack() -> Result<()> {
        let mut fixture = Fixture::new()?;
        let constructor = ReentrancyAttacker::constructorCall {
            crowdfunding: fixture.contract,
        };
        let attacker = fixture
            .blockchain
            .deploy(BOB, ATTACKER_BYTECODE, &constructor)?;
        assert_success(fixture.send(ALICE, 5, &CONTRIBUTE)?);
        assert_success(fixture.blockchain.send(
            BOB,
            attacker,
            U256::ONE,
            &ReentrancyAttacker::contributeCall {},
        )?);

        fixture.blockchain.increase_time(DURATION_SECONDS);
        let outcome = fixture.blockchain.send(
            BOB,
            attacker,
            U256::ZERO,
            &ReentrancyAttacker::attackCall {},
        )?;
        assert_revert::<Crowdfunding::TransferFailed>(outcome);
        assert_eq!(fixture.contract_balance()?, U256::from(6));
        Ok(())
    }
}
