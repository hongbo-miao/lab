# Ethereum

## Core Idea

A smart contract is a program that holds money and follows its own rules. This example is a small crowdfunding contract: people send ETH until a deadline, and then the code decides who gets it. Nobody has to trust the owner to give refunds.

```mermaid
flowchart LR
    A[People contribute ETH] --> B{Goal reached at the deadline?}
    B -- yes --> C[Owner withdraws everything]
    B -- no --> D[Each person takes a refund]
```

It runs on a local blockchain inside [Hardhat](https://hardhat.org), so it needs no wallet, no account and no real ETH.

```sh
just install-dependencies
just dev
```

`just dev` runs one campaign that reaches its goal and one that misses it:

```text
Campaign 2: the goal of 10 ETH is missed
  Alice contributes 6 ETH (block 7, 67547 gas)
  Bob contributes 1 ETH (block 8, 50447 gas)
  ...
  7 days pass
  Owner tries to withdraw: rejected with GoalNotReached
  Alice takes a refund (block 10, 32550 gas)
  Bob takes a refund (block 11, 32550 gas)
```

## What to Learn From It

Start with [`Crowdfunding.sol`](contracts/Crowdfunding.sol), then see how [`main.ts`](scripts/main.ts) calls it.

| Concept          | Where to look                                                                                                                                |
| ---------------- | -------------------------------------------------------------------------------------------------------------------------------------------- |
| Receiving ETH    | `payable` and `msg.value` in `contribute`                                                                                                    |
| Who is calling   | `msg.sender`, checked against `OWNER` in `withdraw`                                                                                          |
| Storage          | `contributions` is kept on the blockchain. `immutable` values are part of the code, which is cheaper to read                                 |
| Time             | `block.timestamp`. The script moves the local clock forward 7 days                                                                           |
| Rejecting a call | `revert` undoes every change the transaction made                                                                                            |
| Events           | `emit` writes a log that apps can read. `main.ts` prints them at the end                                                                     |
| Gas              | Every transaction costs gas. Alice pays more than Bob because she is first to write `totalRaised`, and changing a zero to a value costs more |

### Reentrancy

Sending ETH to a contract runs that contract's code. In `refund`, a malicious receiver could use that moment to call `refund` again, before its balance is cleared, and take other people's money. The 2016 hack of The DAO worked this way.

The fix is the order of the lines: clear the balance first, then send. [`ReentrancyAttacker.sol`](contracts/test/ReentrancyAttacker.sol) tries the attack, and a test checks that it fails.

## Try It

1. In `refund`, move `contributions[msg.sender] = 0;` below `_send`. Run `just test`: the attack now works, so its test fails.
2. Add a maximum contribution per person, with its own error and test.
3. Let people take back their contribution before the deadline.
