#!/usr/bin/env bash
# Shared helpers for the demo scripts. Sourced, not run.
#
# Two networks:
#   local   (default) a local fork of Sepolia run by scripts/local-chain.sh on 127.0.0.1:8545.
#           No private keys and no faucet: the deployer is impersonated and test ETH is set directly.
#   sepolia set DEMO_NETWORK=sepolia plus SEPOLIA_RPC_URL and DEPLOYER_PRIVATE_KEY in demo/.env.
set -euo pipefail

DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$PATH:$HOME/.foundry/bin"

ENV_FILE="${DEMO_ENV_FILE:-$DEMO_DIR/.env}"
if [[ -f "$ENV_FILE" ]]; then set -a; source "$ENV_FILE"; set +a; fi
strip_cr() { local v="${1-}"; printf '%s' "${v%$'\r'}"; }

DEMO_NETWORK="$(strip_cr "${DEMO_NETWORK:-local}")"
# Fresh public address (nonce 0 on Sepolia), so local-fork deploys always give the same contract addresses.
DEPLOYER_ADDRESS="$(strip_cr "${DEPLOYER_ADDRESS:-0xeD7Bc136aA11d7650CC03ae411C7168d9158ED0b}")"
# The MetaMask account used on stage. Override with your own: DEMO_WALLET_ADDRESS=0x... bash ...
DEMO_WALLET_ADDRESS="$(strip_cr "${DEMO_WALLET_ADDRESS:-0x8ABaC238843239d957863C2f468d8E03B143E6C8}")"
export DEMO_NETWORK DEPLOYER_ADDRESS DEMO_WALLET_ADDRESS

if [[ "$DEMO_NETWORK" == "sepolia" ]]; then
  RPC="$(strip_cr "${SEPOLIA_RPC_URL:?set SEPOLIA_RPC_URL in demo/.env}")"
  DEPLOYER_PRIVATE_KEY="$(strip_cr "${DEPLOYER_PRIVATE_KEY:?set DEPLOYER_PRIVATE_KEY in demo/.env}")"
  DEPLOYER_ADDRESS="$(cast wallet address --private-key "$DEPLOYER_PRIVATE_KEY")"
  SIGN=(--private-key "$DEPLOYER_PRIVATE_KEY")
else
  RPC="$(strip_cr "${LOCAL_RPC_URL:-http://127.0.0.1:8545}")"
  unset DEPLOYER_PRIVATE_KEY
  SIGN=(--unlocked --from "$DEPLOYER_ADDRESS")
  if ! cast chain-id --rpc-url "$RPC" >/dev/null 2>&1; then
    echo "Local chain not running on $RPC. Start it first: bash demo/scripts/local-chain.sh" >&2
    exit 1
  fi
fi
export RPC

# Send a transaction from the deployer (owner of MockUSD, attacker behind Drainer).
send_as_deployer() { cast send "$@" "${SIGN[@]}" --rpc-url "$RPC" >/dev/null; }

# Read a top-level address from demo/deployments.json, e.g. json_addr drainer
json_addr() {
  local f="$DEMO_DIR/deployments.json"
  [[ -f "$f" ]] || { echo "demo/deployments.json not found. Run scripts/deploy.sh first." >&2; exit 1; }
  if [[ "$1" == "mock_token" ]]; then
    sed -n 's/.*"mock_token": *{"address": *"\(0x[0-9a-fA-F]\{40\}\)".*/\1/p' "$f"
  else
    sed -n "s/.*\"$1\": *\"\(0x[0-9a-fA-F]\{40\}\)\".*/\1/p" "$f"
  fi
}

# Print a cast uint result as a plain integer (cast may append " [8.5e8]")
first_word() { awk '{print $1}'; }
mUSDT() { cast to-unit "$1" 6; }
balance_of() { cast call "$(json_addr mock_token)" "balanceOf(address)(uint256)" "$1" --rpc-url "$RPC" | first_word; }
