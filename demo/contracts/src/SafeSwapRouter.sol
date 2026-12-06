// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

/// @title SafeSwapRouter
/// @notice Harmless stand-in for a legitimate app's spender in the Sign Shield demo.
///         It can only move tokens a user explicitly asks it to, and only back to that user.
contract SafeSwapRouter {
    event Deposited(address indexed user, address indexed token, uint256 amount);
    event Withdrawn(address indexed user, address indexed token, uint256 amount);

    mapping(address user => mapping(address token => uint256)) public balances;

    /// @notice Pull `amount` of `token` from the caller (requires a prior approve).
    function deposit(address token, uint256 amount) external {
        balances[msg.sender][token] += amount;
        require(IERC20(token).transferFrom(msg.sender, address(this), amount), "transferFrom failed");
        emit Deposited(msg.sender, token, amount);
    }

    /// @notice Return the caller's own deposited tokens.
    function withdraw(address token, uint256 amount) external {
        balances[msg.sender][token] -= amount;
        require(IERC20(token).transfer(msg.sender, amount), "transfer failed");
        emit Withdrawn(msg.sender, token, amount);
    }
}
