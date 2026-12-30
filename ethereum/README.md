# Ethereum

## Core Idea

A smart contract is a program that holds money and follows its own rules. This example is a small crowdfunding contract: people send ETH until a deadline, and then the code decides who gets it. Nobody has to trust the owner to give refunds.

```mermaid
flowchart LR
    A[People contribute ETH] --> B{Goal reached at the deadline?}
    B -- yes --> C[Owner withdraws everything]
    B -- no --> D[Each person takes a refund]
```

The contract is written in Solidity, and Rust compiles, runs and tests it. Everything happens in memory with [revm](https://github.com/bluealloy/revm), the Ethereum Virtual Machine (EVM) that [Reth](https://github.com/paradigmxyz/reth) nodes use too. It needs no wallet, no account and no real ETH.

```sh
just dev
```

`just dev` runs one campaign that reaches its goal and one that misses it:

```text
Campaign 2: the goal of 10 ETH is missed
  Alice contributes 6 ETH (block 2, 67178 gas)
  Bob contributes 1 ETH (block 3, 50078 gas)
  ...
  7 days pass, 7 ETH raised
  Owner tries to withdraw: rejected with GoalNotReached
  Alice takes a refund (block 5, 32214 gas)
  Bob takes a refund (block 6, 32214 gas)
```

## What to Learn From It

1. [`Crowdfunding.sol`](contracts/Crowdfunding.sol) is the contract
2. [`build.rs`](build.rs) compiles it to bytecode with `solc`, the official Solidity compiler. The first build downloads it
3. [`crowdfunding.rs`](src/crowdfunding.rs) turns the contract into Rust types with `sol!` from [Alloy](https://github.com/alloy-rs/core), and holds the tests
4. [`blockchain.rs`](src/blockchain.rs) is a tiny blockchain: account balances, a clock and transactions
5. [`main.rs`](src/main.rs) plays the two campaigns

| Concept          | Where to look                                                                                                                                |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Receiving ETH    | `payable` and `msg.value` in `contribute`                                                                                                    |
| Who is calling   | `msg.sender`, checked against `OWNER` in `withdraw`                                                                                          |
| Storage          | `contributions` is kept on the blockchain. `immutable` values are part of the code, which is cheaper to read                                 |
| Time             | `block.timestamp`. `increase_time` moves the local clock forward 7 days                                                                      |
| Rejecting a call | `revert` undoes every change the transaction made                                                                                            |
| Events           | `emit` writes a log that apps can read. `main.rs` prints them at the end                                                                     |
| Gas              | Every transaction costs gas. Alice pays more than Bob because she is first to write `totalRaised`, and changing a zero to a value costs more |

### Reentrancy

Sending ETH to a contract runs that contract's code. In `refund`, a malicious receiver could use that moment to call `refund` again, before its balance is cleared, and take other people's money. The 2016 hack of The DAO worked this way.

The fix is the order of the lines: clear the balance first, then send. [`ReentrancyAttacker.sol`](contracts/test/ReentrancyAttacker.sol) tries the attack, and a test checks that it fails.

## Try It

1. In `refund`, move `contributions[msg.sender] = 0;` below `_send`. Run `just test`: the attack now works, so its test fails.
2. Add a maximum contribution per person, with its own error and test.
3. Let people take back their contribution before the deadline.
