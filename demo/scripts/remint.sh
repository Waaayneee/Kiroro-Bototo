#!/usr/bin/env bash
# Top the demo wallet back up to exactly 850 mUSDT after a drain.
source "$(dirname "$0")/_common.sh"
WALLET="${1:-$DEMO_WALLET_ADDRESS}"
TARGET=850000000
BAL="$(balance_of "$WALLET")"
if (( BAL >= TARGET )); then
  echo "Demo wallet already holds $(mUSDT "$BAL") mUSDT. Nothing to do."
  exit 0
fi
send_as_deployer "$(json_addr mock_token)" "mint(address,uint256)" "$WALLET" "$((TARGET - BAL))"
echo "Demo wallet now holds $(mUSDT "$(balance_of "$WALLET")") mUSDT"
