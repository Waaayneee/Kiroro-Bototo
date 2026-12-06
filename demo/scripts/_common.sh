#!/usr/bin/env bash
# Shared helpers for the demo scripts. Sourced, not run.
set -euo pipefail

DEMO_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$PATH:$HOME/.foundry/bin"

ENV_FILE="${DEMO_ENV_FILE:-$DEMO_DIR/.env}"
if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing demo/.env. Copy demo/.env.example to demo/.env and fill it in." >&2
  exit 1
fi
set -a; source "$ENV_FILE"; set +a
# Strip Windows line endings if the .env was saved with CRLF
SEPOLIA_RPC_URL="${SEPOLIA_RPC_URL%$'\r'}"
DEPLOYER_PRIVATE_KEY="${DEPLOYER_PRIVATE_KEY%$'\r'}"
DEMO_WALLET_ADDRESS="${DEMO_WALLET_ADDRESS%$'\r'}"
export SEPOLIA_RPC_URL DEPLOYER_PRIVATE_KEY DEMO_WALLET_ADDRESS

: "${SEPOLIA_RPC_URL:?SEPOLIA_RPC_URL is not set in demo/.env}"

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
