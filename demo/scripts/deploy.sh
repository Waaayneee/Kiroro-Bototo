#!/usr/bin/env bash
# Deploy MockUSD, SafeSwapRouter, Drainer, mint 850 mUSDT to the demo wallet, give it gas money,
# and write demo/deployments.json (+ a copy in each site folder).
source "$(dirname "$0")/_common.sh"
cd "$DEMO_DIR/contracts"
[[ -d node_modules ]] || npm install --no-audit --no-fund

if [[ "$DEMO_NETWORK" == "sepolia" ]]; then
  forge script script/Deploy.s.sol:Deploy --rpc-url "$RPC" --broadcast
  cast send "$DEMO_WALLET_ADDRESS" --value 0.01ether "${SIGN[@]}" --rpc-url "$RPC" >/dev/null
else
  # Local fork: fund both wallets with test ETH directly, deploy as the impersonated deployer.
  cast rpc anvil_setBalance "$DEPLOYER_ADDRESS" 0x8AC7230489E80000 --rpc-url "$RPC" >/dev/null  # 10 ETH
  cast rpc anvil_setBalance "$DEMO_WALLET_ADDRESS" 0x8AC7230489E80000 --rpc-url "$RPC" >/dev/null
  [[ "$(cast nonce "$DEPLOYER_ADDRESS" --rpc-url "$RPC")" == "0" ]] || {
    echo "Already deployed on this local chain. Restart scripts/local-chain.sh for a clean chain." >&2; exit 1; }
  forge script script/Deploy.s.sol:Deploy --rpc-url "$RPC" --broadcast --unlocked --sender "$DEPLOYER_ADDRESS"
fi
echo
echo "Wrote demo/deployments.json:"
cat "$DEMO_DIR/deployments.json"
