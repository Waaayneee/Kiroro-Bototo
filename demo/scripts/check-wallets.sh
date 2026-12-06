#!/usr/bin/env bash
# Show the network, deployer and demo wallet balances.
source "$(dirname "$0")/_common.sh"
CHAIN="$(cast chain-id --rpc-url "$RPC")"
[[ "$CHAIN" == "11155111" ]] || { echo "RPC is chain $CHAIN, expected Sepolia 11155111" >&2; exit 1; }
echo "Network          : $DEMO_NETWORK ($RPC)"
echo "Deployer         : $DEPLOYER_ADDRESS  $(cast balance "$DEPLOYER_ADDRESS" --ether --rpc-url "$RPC") ETH"
echo "Demo wallet      : $DEMO_WALLET_ADDRESS  $(cast balance "$DEMO_WALLET_ADDRESS" --ether --rpc-url "$RPC") ETH"
if [[ -f "$DEMO_DIR/deployments.json" ]] && [[ "$(cast code "$(json_addr mock_token)" --rpc-url "$RPC")" != "0x" ]]; then
  echo "Demo wallet mUSDT: $(mUSDT "$(balance_of "$DEMO_WALLET_ADDRESS")")"
else
  echo "Contracts        : not deployed on this chain yet (run scripts/deploy.sh)"
fi
