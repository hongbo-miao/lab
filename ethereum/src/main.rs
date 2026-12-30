use alloy_sol_types::{SolCall, SolEventInterface, SolInterface};
use anyhow::Result;
use revm::primitives::alloy_primitives::utils::{format_ether, parse_ether};
use revm::primitives::{Address, Log, U256};

use crate::blockchain::{Blockchain, Outcome};
use crate::crowdfunding::Crowdfunding::{CrowdfundingErrors as Error, CrowdfundingEvents as Event};
use crate::crowdfunding::{BYTECODE, Crowdfunding};

mod blockchain;
mod crowdfunding;

const OWNER: Address = Address::repeat_byte(0x01);
const ALICE: Address = Address::repeat_byte(0x0a);
const BOB: Address = Address::repeat_byte(0x0b);

const CAMPAIGN_SECONDS: u64 = 7 * 24 * 60 * 60;

fn to_ether(amount: U256) -> Result<f64> {
    Ok(format_ether(amount).parse()?)
}

struct Campaign {
    blockchain: Blockchain,
    contract: Address,
    logs: Vec<Log>,
}

impl Campaign {
    fn new() -> Result<Self> {
        let balance = parse_ether("100")?;
        let mut blockchain = Blockchain::new(&[(OWNER, balance), (ALICE, balance), (BOB, balance)]);
        let constructor = Crowdfunding::constructorCall {
            goal: parse_ether("10")?,
            durationSeconds: U256::from(CAMPAIGN_SECONDS),
        };
        let contract = blockchain.deploy(OWNER, BYTECODE, &constructor)?;
        println!("  Owner deploys the contract at {contract}");
        Ok(Self {
            blockchain,
            contract,
            logs: Vec::new(),
        })
    }

    fn send(
        &mut self,
        label: &str,
        sender: Address,
        ether: &str,
        call: &impl SolCall,
    ) -> Result<()> {
        let value = parse_ether(ether)?;
        match self.blockchain.send(sender, self.contract, value, call)? {
            Outcome::Success(receipt) => {
                println!(
                    "  {label} (block {}, {} gas)",
                    receipt.block_number, receipt.gas_used
                );
                self.logs.extend(receipt.logs);
            }
            Outcome::Revert(output) => {
                let error = Error::abi_decode(&output)?;
                let name = Error::name_by_selector(error.selector());
                println!("  {label}: rejected with {}", name.unwrap_or("unknown"));
            }
        }
        Ok(())
    }

    fn end(&mut self) -> Result<()> {
        let total_raised = self
            .blockchain
            .read(self.contract, &Crowdfunding::totalRaisedCall {})?;
        self.blockchain.increase_time(CAMPAIGN_SECONDS);
        println!("  7 days pass, {} ETH raised", to_ether(total_raised)?);
        Ok(())
    }

    fn print_balances(&mut self) -> Result<()> {
        for (name, address) in [
            ("Owner", OWNER),
            ("Alice", ALICE),
            ("Bob", BOB),
            ("Contract", self.contract),
        ] {
            let balance = to_ether(self.blockchain.balance(address)?)?;
            println!("    {name:<8} {balance:>8.4} ETH");
        }
        Ok(())
    }

    fn print_events(&self) -> Result<()> {
        println!("  Events");
        for log in &self.logs {
            match Event::decode_log(log)?.data {
                Event::Contributed(event) => {
                    println!(
                        "    Contributed: {} {} ETH",
                        event.contributor,
                        to_ether(event.amount)?
                    );
                }
                Event::Refunded(event) => {
                    println!(
                        "    Refunded: {} {} ETH",
                        event.contributor,
                        to_ether(event.amount)?
                    );
                }
                Event::Withdrawn(event) => {
                    println!("    Withdrawn: {} ETH", to_ether(event.amount)?);
                }
            }
        }
        Ok(())
    }
}

fn run_successful_campaign() -> Result<()> {
    println!("Campaign 1: the goal of 10 ETH is reached");
    let mut campaign = Campaign::new()?;
    let contribute = Crowdfunding::contributeCall {};
    campaign.send("Alice contributes 6 ETH", ALICE, "6", &contribute)?;
    campaign.send("Bob contributes 5 ETH", BOB, "5", &contribute)?;
    campaign.print_balances()?;
    campaign.end()?;
    campaign.send(
        "Owner withdraws",
        OWNER,
        "0",
        &Crowdfunding::withdrawCall {},
    )?;
    campaign.print_balances()
}

fn run_failed_campaign() -> Result<()> {
    println!("\nCampaign 2: the goal of 10 ETH is missed");
    let mut campaign = Campaign::new()?;
    let contribute = Crowdfunding::contributeCall {};
    let refund = Crowdfunding::refundCall {};
    campaign.send("Alice contributes 6 ETH", ALICE, "6", &contribute)?;
    campaign.send("Bob contributes 1 ETH", BOB, "1", &contribute)?;
    campaign.print_balances()?;
    campaign.end()?;
    campaign.send(
        "Owner tries to withdraw",
        OWNER,
        "0",
        &Crowdfunding::withdrawCall {},
    )?;
    campaign.send("Alice takes a refund", ALICE, "0", &refund)?;
    campaign.send("Bob takes a refund", BOB, "0", &refund)?;
    campaign.print_balances()?;
    campaign.print_events()
}

fn main() -> Result<()> {
    run_successful_campaign()?;
    run_failed_campaign()
}
