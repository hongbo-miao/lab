use alloy_sol_types::{SolCall, SolConstructor};
use anyhow::{Context as _, Result, bail};
use revm::context::result::{ExecutionResult, Output};
use revm::context::{BlockEnv, TxEnv};
use revm::database::InMemoryDB;
use revm::primitives::{Address, Bytes, Log, TxKind, U256, hex};
use revm::state::AccountInfo;
use revm::{Context, Database, ExecuteCommitEvm, ExecuteEvm, MainBuilder, MainContext};

const GAS_LIMIT: u64 = 5_000_000;
const GAS_PRICE: u128 = 1_000_000_000;
const SECONDS_PER_BLOCK: u64 = 12;

pub struct Receipt {
    pub block_number: U256,
    pub gas_used: u64,
    pub logs: Vec<Log>,
}

pub enum Outcome {
    Success(Receipt),
    Revert(Bytes),
}

pub struct Blockchain {
    database: InMemoryDB,
    block: BlockEnv,
}

impl Blockchain {
    pub fn new(accounts: &[(Address, U256)]) -> Self {
        let mut database = InMemoryDB::default();
        for (address, balance) in accounts {
            database.insert_account_info(*address, AccountInfo::from_balance(*balance));
        }
        Self {
            database,
            block: BlockEnv::default(),
        }
    }

    pub fn increase_time(&mut self, seconds: u64) {
        self.block.timestamp += U256::from(seconds);
    }

    pub fn balance(&mut self, address: Address) -> Result<U256> {
        Ok(self.database.basic(address)?.unwrap_or_default().balance)
    }

    pub fn deploy(
        &mut self,
        sender: Address,
        bytecode: &str,
        constructor: &impl SolConstructor,
    ) -> Result<Address> {
        let mut data = hex::decode(bytecode.trim())?;
        data.extend(constructor.abi_encode());
        match self.transact(sender, TxKind::Create, U256::ZERO, data)? {
            ExecutionResult::Success {
                output: Output::Create(_, address),
                ..
            } => address.context("no contract address"),
            result => bail!("deployment failed: {result:?}"),
        }
    }

    pub fn send(
        &mut self,
        sender: Address,
        contract: Address,
        value: U256,
        call: &impl SolCall,
    ) -> Result<Outcome> {
        match self.transact(sender, TxKind::Call(contract), value, call.abi_encode())? {
            ExecutionResult::Success { gas, logs, .. } => Ok(Outcome::Success(Receipt {
                block_number: self.block.number,
                gas_used: gas.tx_gas_used(),
                logs,
            })),
            ExecutionResult::Revert { output, .. } => Ok(Outcome::Revert(output)),
            ExecutionResult::Halt { reason, .. } => bail!("transaction halted: {reason:?}"),
        }
    }

    pub fn read<C: SolCall>(&mut self, contract: Address, call: &C) -> Result<C::Return> {
        let transaction = TxEnv::builder()
            .kind(TxKind::Call(contract))
            .data(call.abi_encode().into())
            .build_fill();
        let result = Context::mainnet()
            .with_db(&mut self.database)
            .with_block(self.block.clone())
            .build_mainnet()
            .transact(transaction)?
            .result;
        let output = result.into_output().context("the call returned nothing")?;
        Ok(C::abi_decode_returns(&output)?)
    }

    fn transact(
        &mut self,
        sender: Address,
        kind: TxKind,
        value: U256,
        data: Vec<u8>,
    ) -> Result<ExecutionResult> {
        self.block.number += U256::ONE;
        self.block.timestamp += U256::from(SECONDS_PER_BLOCK);

        let nonce = self.database.basic(sender)?.unwrap_or_default().nonce;
        let transaction = TxEnv::builder()
            .caller(sender)
            .nonce(nonce)
            .kind(kind)
            .value(value)
            .data(data.into())
            .gas_limit(GAS_LIMIT)
            .gas_price(GAS_PRICE)
            .build_fill();
        Ok(Context::mainnet()
            .with_db(&mut self.database)
            .with_block(self.block.clone())
            .build_mainnet()
            .transact_commit(transaction)?)
    }
}
