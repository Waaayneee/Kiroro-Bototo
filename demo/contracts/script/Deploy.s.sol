// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Script, console} from "forge-std/Script.sol";
import {MockUSD} from "../src/MockUSD.sol";
import {SafeSwapRouter} from "../src/SafeSwapRouter.sol";
import {Drainer} from "../src/Drainer.sol";

/// @notice Deploys MockUSD, SafeSwapRouter and Drainer, mints 850 mUSDT to the demo
///         wallet, and writes demo/deployments.json (CONTRACT.md section 9) plus a copy
///         into each demo site.
/// Env: DEPLOYER_PRIVATE_KEY, DEMO_WALLET_ADDRESS
contract Deploy is Script {
    uint256 constant DEMO_BALANCE = 850 * 1e6; // 850 mUSDT, 6 decimals

    function run() external {
        uint256 pk = vm.envUint("DEPLOYER_PRIVATE_KEY");
        address deployer = vm.addr(pk);
        address demoWallet = vm.envAddress("DEMO_WALLET_ADDRESS");

        vm.startBroadcast(pk);
        MockUSD token = new MockUSD(deployer);
        SafeSwapRouter router = new SafeSwapRouter();
        Drainer drainer = new Drainer(deployer);
        token.mint(demoWallet, DEMO_BALANCE);
        vm.stopBroadcast();

        string memory json = _deploymentsJson(address(token), address(drainer), address(router));
        vm.writeFile("../deployments.json", json);
        vm.writeFile("../scam-site/deployments.json", json);
        vm.writeFile("../legit-site/deployments.json", json);

        console.log("MockUSD        ", address(token));
        console.log("SafeSwapRouter ", address(router));
        console.log("Drainer        ", address(drainer));
        console.log("Demo wallet    ", demoWallet, "funded with 850 mUSDT");
    }

    function _deploymentsJson(address token, address drainer, address router) internal view returns (string memory) {
        return string.concat(
            "{\n",
            '  "chain_id": 11155111,\n',
            '  "mock_token": {"address": "', vm.toString(token), '", "symbol": "mUSDT", "name": "Mock USD", "decimals": 6},\n',
            '  "drainer": "', vm.toString(drainer), '",\n',
            '  "legit_spender": "', vm.toString(router), '",\n',
            '  "trusted_spenders": ["', vm.toString(router), '"],\n',
            '  "scam_site_domain": "uniswap-rewards.xyz",\n',
            '  "legit_site_domain": "safeswap.test"\n',
            "}\n"
        );
    }
}
