#!/usr/bin/env bash
# Deploy MockUSD, SafeSwapRouter, Drainer to Sepolia, mint 850 mUSDT to the demo wallet,
# and write demo/deployments.json (+ a copy in each site folder).
source "$(dirname "$0")/_common.sh"
: "${DEPLOYER_PRIVATE_KEY:?DEPLOYER_PRIVATE_KEY is not set in demo/.env}"
: "${DEMO_WALLET_ADDRESS:?DEMO_WALLET_ADDRESS is not set in demo/.env}"

cd "$DEMO_DIR/contracts"
[[ -d node_modules ]] || npm install --no-audit --no-fund
forge script script/Deploy.s.sol:Deploy --rpc-url "$SEPOLIA_RPC_URL" --broadcast
echo
echo "Wrote demo/deployments.json:"
cat "$DEMO_DIR/deployments.json"
