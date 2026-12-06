#!/usr/bin/env bash
# Step 1: confirm the deployer wallet has Sepolia ETH before deploying.
source "$(dirname "$0")/_common.sh"
: "${DEPLOYER_PRIVATE_KEY:?DEPLOYER_PRIVATE_KEY is not set in demo/.env}"

DEPLOYER="$(cast wallet address --private-key "$DEPLOYER_PRIVATE_KEY")"
CHAIN="$(cast chain-id --rpc-url "$SEPOLIA_RPC_URL")"
[[ "$CHAIN" == "11155111" ]] || { echo "RPC is chain $CHAIN, expected Sepolia 11155111" >&2; exit 1; }

echo "Deployer address : $DEPLOYER"
echo "Deployer balance : $(cast balance "$DEPLOYER" --ether --rpc-url "$SEPOLIA_RPC_URL") SepoliaETH"
if [[ -n "${DEMO_WALLET_ADDRESS:-}" && "$DEMO_WALLET_ADDRESS" != 0xDEMO* ]]; then
  echo "Demo wallet      : $DEMO_WALLET_ADDRESS"
  echo "Demo wallet ETH  : $(cast balance "$DEMO_WALLET_ADDRESS" --ether --rpc-url "$SEPOLIA_RPC_URL") SepoliaETH (needs a little for gas)"
else
  echo "Demo wallet      : not set yet (ask Role 4 for the public address)"
fi
