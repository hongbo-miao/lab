// SPDX-License-Identifier: MIT

pragma solidity ^0.9.0;

contract Crowdfunding {
    address public immutable OWNER;
    uint256 public immutable GOAL;
    uint256 public immutable DEADLINE;

    uint256 public totalRaised;
    mapping(address contributor => uint256 amount) public contributions;

    event Contributed(address indexed contributor, uint256 amount);
    event Withdrawn(uint256 amount);
    event Refunded(address indexed contributor, uint256 amount);

    error CampaignEnded();
    error CampaignNotEnded();
    error GoalNotReached();
    error GoalReached();
    error NotOwner();
    error NothingToRefund();
    error TransferFailed();

    constructor(uint256 goal, uint256 durationSeconds) {
        OWNER = msg.sender;
        GOAL = goal;
        DEADLINE = block.timestamp + durationSeconds;
    }

    function contribute() external payable {
        if (block.timestamp >= DEADLINE) revert CampaignEnded();

        contributions[msg.sender] += msg.value;
        totalRaised += msg.value;
        emit Contributed(msg.sender, msg.value);
    }

    function withdraw() external {
        if (msg.sender != OWNER) revert NotOwner();
        if (block.timestamp < DEADLINE) revert CampaignNotEnded();
        if (totalRaised < GOAL) revert GoalNotReached();

        uint256 amount = address(this).balance;
        emit Withdrawn(amount);
        _send(OWNER, amount);
    }

    function refund() external {
        if (block.timestamp < DEADLINE) revert CampaignNotEnded();
        if (totalRaised >= GOAL) revert GoalReached();

        uint256 amount = contributions[msg.sender];
        if (amount == 0) revert NothingToRefund();

        // Clear the balance before sending, or the receiver could call refund again (reentrancy)
        contributions[msg.sender] = 0;
        emit Refunded(msg.sender, amount);
        _send(msg.sender, amount);
    }

    function _send(address receiver, uint256 amount) private {
        (bool isSent, ) = receiver.call{value: amount}("");
        if (!isSent) revert TransferFailed();
    }
}
