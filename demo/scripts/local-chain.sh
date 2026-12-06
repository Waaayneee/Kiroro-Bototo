#!/usr/bin/env bash
# Start a local copy (fork) of Sepolia on http://127.0.0.1:8545, chain id 11155111.
# Keep this terminal open during the demo. Every restart is a fresh chain:
# run scripts/deploy.sh again and reset MetaMask's activity (see README).
set -euo pipefail
export PATH="$PATH:$HOME/.foundry/bin"
FORK_URL="${FORK_URL:-https://ethereum-sepolia-rpc.publicnode.com}"
echo "Forking Sepolia from $FORK_URL on http://127.0.0.1:8545 (Ctrl+C to stop)"
exec anvil --fork-url "$FORK_URL" --chain-id 11155111 --host 127.0.0.1 --port 8545 --auto-impersonate
