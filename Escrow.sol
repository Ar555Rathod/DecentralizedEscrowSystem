// SPDX-License-Identifier: MIT
pragma solidity ^0.8.0;

/// @title Decentralized Escrow for Freelancers
/// @notice 3-party escrow: client, freelancer, arbiter
/// @dev State machine with 6 states and 7 callable functions
contract Escrow {

    // ■■ State machine ■■
    enum State {
        CREATED,
        FUNDED,
        WORK_SUBMITTED,
        DISPUTED,
        COMPLETED,
        REFUNDED
    }

    // ■■ Storage ■■
    address public client;
    address public freelancer;
    address public arbiter;
    uint public amount;
    uint public deadline;
    State public currentState;

    // ■■ Events ■■
    event Funded(address indexed client, uint amount);
    event WorkSubmitted(address indexed freelancer);
    event WorkApproved(address indexed freelancer, uint amount);
    event DisputeRaised(address indexed client);
    event DisputeResolved(address indexed winner, uint amount);
    event Refunded(address indexed client, uint amount);

    // ■■ Modifiers ■■
    modifier onlyClient() {
        require(msg.sender == client, "Not client");
        _;
    }

    modifier onlyFreelancer() {
        require(msg.sender == freelancer, "Not freelancer");
        _;
    }

    modifier onlyArbiter() {
        require(msg.sender == arbiter, "Not arbiter");
        _;
    }

    modifier inState(State s) {
        require(currentState == s, "Wrong state");
        _;
    }

    // ■■ Constructor ■■
    constructor(
        address _freelancer,
        address _arbiter,
        uint _days
    ) {
        require(_freelancer != address(0), "Invalid freelancer");
        require(_arbiter != address(0), "Invalid arbiter");
        require(_freelancer != msg.sender, "Client = Freelancer");
        require(_arbiter != msg.sender, "Client = Arbiter");

        client = msg.sender;
        freelancer = _freelancer;
        arbiter = _arbiter;
        deadline = block.timestamp + (_days * 1 days);
        currentState = State.CREATED;
    }

    // ■■ fund() ■■
    function fund()
        external
        payable
        onlyClient
        inState(State.CREATED)
    {
        require(msg.value > 0, "Must send ETH");
        amount = msg.value;
        currentState = State.FUNDED;
        emit Funded(client, amount);
    }

    // ■■ submitWork() ■■
    function submitWork()
        external
        onlyFreelancer
        inState(State.FUNDED)
    {
        currentState = State.WORK_SUBMITTED;
        emit WorkSubmitted(freelancer);
    }

    // ■■ approveWork() ■■
    function approveWork()
        external
        onlyClient
        inState(State.WORK_SUBMITTED)
    {
        currentState = State.COMPLETED;
        uint payout = amount;
        amount = 0;

        (bool ok, ) = freelancer.call{value: payout}("");
        require(ok, "Transfer failed");

        emit WorkApproved(freelancer, payout);
    }

    // ■■ raiseDispute() ■■
    function raiseDispute()
        external
        onlyClient
        inState(State.WORK_SUBMITTED)
    {
        currentState = State.DISPUTED;
        emit DisputeRaised(client);
    }

    // ■■ resolveDispute() ■■
    function resolveDispute(bool releaseToFreelancer)
        external
        onlyArbiter
        inState(State.DISPUTED)
    {
        uint payout = amount;
        amount = 0;

        if (releaseToFreelancer) {
            currentState = State.COMPLETED;
            (bool ok, ) = freelancer.call{value: payout}("");
            require(ok, "Transfer failed");
            emit DisputeResolved(freelancer, payout);
        } else {
            currentState = State.REFUNDED;
            (bool ok, ) = client.call{value: payout}("");
            require(ok, "Transfer failed");
            emit DisputeResolved(client, payout);
        }
    }

    // ■■ refundIfExpired() ■■
    function refundIfExpired()
        external
        onlyClient
        inState(State.FUNDED)
    {
        require(block.timestamp > deadline, "Deadline not reached");

        currentState = State.REFUNDED;
        uint payout = amount;
        amount = 0;

        (bool ok, ) = client.call{value: payout}("");
        require(ok, "Transfer failed");

        emit Refunded(client, payout);
    }

    // ■■ View functions ■■
    function getBalance() external view returns (uint) {
        return address(this).balance;
    }

    function getState() external view returns (uint) {
        return uint(currentState);
    }

    function getDetails() external view returns (
        address, address, address, uint, uint, uint
    ) {
        return (client, freelancer, arbiter, amount, deadline, uint(currentState));
    }
}