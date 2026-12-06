// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ERC20Permit} from "@openzeppelin/contracts/token/ERC20/extensions/ERC20Permit.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

/// @title MockUSD (mUSDT)
/// @notice Testnet-only stablecoin stand-in for the Sign Shield demo.
///         ERC-20 with ERC-2612 Permit, 6 decimals, owner-only mint.
contract MockUSD is ERC20, ERC20Permit, Ownable {
    constructor(address initialOwner) ERC20("Mock USD", "mUSDT") ERC20Permit("Mock USD") Ownable(initialOwner) {}

    function decimals() public pure override returns (uint8) {
        return 6;
    }

    function mint(address to, uint256 amount) external onlyOwner {
        _mint(to, amount);
    }
}
