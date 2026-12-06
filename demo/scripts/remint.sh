#!/usr/bin/env bash
# Top the demo wallet back up to exactly 850 mUSDT after a drain.
source "$(dirname "$0")/_common.sh"
: "${DEPLOYER_PRIVATE_KEY:?DEPLOYER_PRIVATE_KEY is not set in demo/.env}"
WALLET="${1:-${DEMO_WALLET_ADDRESS:?set DEMO_WALLET_ADDRESS in demo/.env or pass an address}}"
TOKEN="$(json_addr mock_token)"
TARGET=850000000

BAL="$(cast call "$TOKEN" "balanceOf(address)(uint256)" "$WALLET" --rpc-url "$SEPOLIA_RPC_URL" | first_word)"
if (( BAL >= TARGET )); then
  echo "Demo wallet already holds $(cast to-unit "$BAL" 6) mUSDT. Nothing to do."
  exit 0
fi
cast send "$TOKEN" "mint(address,uint256)" "$WALLET" "$((TARGET - BAL))" \
  --private-key "$DEPLOYER_PRIVATE_KEY" --rpc-url "$SEPOLIA_RPC_URL" >/dev/null
BAL="$(cast call "$TOKEN" "balanceOf(address)(uint256)" "$WALLET" --rpc-url "$SEPOLIA_RPC_URL" | first_word)"
echo "Demo wallet now holds $(cast to-unit "$BAL" 6) mUSDT"
