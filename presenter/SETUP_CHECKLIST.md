# Wallie demo-day setup checklist

Use this on the demo laptop. Check an item only after verifying it there. Do not write a recovery phrase or private key here.

## Laptop and browser

- [ ] Demo laptop is plugged in or fully charged; Chrome is ready.
- [ ] MetaMask is installed in Chrome and unlocked to the throwaway demo wallet (imported from `demo/demo-wallet.env`, shared privately, never committed).
- [ ] MetaMask's Sepolia network (chain ID `11155111`) uses the RPC URL `http://127.0.0.1:8545` (see `demo/README.md` step 6).
- [ ] Local chain is running: `bash demo/scripts/local-chain.sh`, then `bash demo/scripts/deploy.sh` (gives the wallet 10 test ETH and 850 mUSDT, no faucet needed).
- [ ] Wallet has exactly 850 mUSDT before the demo: `bash demo/scripts/check-wallets.sh`, MetaMask, or the demo page balance.
- [ ] Node/npm and Foundry (`anvil`, `forge`, `cast`) are installed; on Windows, Git Bash for the `bash` commands.
- [x] Python 3 is installed (`python3 --version` reported `Python 3.15.2`).
- [ ] Hosts file (`/etc/hosts`, or `C:\Windows\System32\drivers\etc\hosts` on Windows) contains `127.0.0.1 uniswap-rewards.xyz` and `127.0.0.1 safeswap.test`.
- [ ] Screen brightness is high enough for the room.
- [ ] Desktop notifications and unrelated popups are off.
- [ ] Chrome zoom is set to the rehearsed value (record it here: ______%).
- [ ] Only the required demo tabs are open: scam site, legit site, and any explicitly needed wallet/scanner tabs. Close all unrelated tabs.

## Services and demo flow

- [ ] Scanner is running at `http://localhost:8000`; `/health` returns `{"ok": true}`.
- [ ] `scanner/.env` has `SEPOLIA_RPC_URL=http://127.0.0.1:8545`, `ETHERSCAN_API_KEY` (needed for green) and `OPENAI_API_KEY`; keys are not visible on screen or in git.
- [ ] Wallie extension is loaded and enabled in Chrome.
- [ ] Scam site is served at `http://uniswap-rewards.xyz:8081`.
- [ ] Legit site is served at `http://safeswap.test:8082`.
- [ ] Scam Claim produces a red warning before MetaMask; Block rejects it and leaves the wallet at 850 mUSDT.
- [ ] SafeSwap Approve 100 mUSDT produces green; Continue reaches MetaMask and completes the intended test action.
- [ ] SafeSwap Sign in produces no Wallie popup.
- [ ] Backup video plays and shows all four acts.

## Rehearsal and recovery

- [ ] Full script completed twice in a row in under 3 minutes.
- [ ] Backup video location (outside the repo): ______________________________
- [ ] Backup video playback verified on the demo laptop.
- [ ] Current known issues are recorded in `presenter/BUGS.md` (if any).
- [ ] Starting balance has been restored to 850 mUSDT after rehearsal, if any test changed it.

## Current handoff status

All four roles are merged into `main`. Verified on the build laptop on a local Sepolia fork, using the real extension scripts and the real scanner (no Etherscan or OpenAI key):

- Scam Claim airdrop: red HIGH RISK popup before the wallet; Block returns "Request rejected" and the balance stays 850 mUSDT.
- Scam Verify eligibility: red; Continue sends the approve; `drain.sh` takes 850; `remint.sh` restores 850.
- SafeSwap Sign in: no Wallie popup.
- SafeSwap Approve 100 mUSDT: popup, Continue sends the approve. Shows amber without an Etherscan key; set `ETHERSCAN_API_KEY` for green.
- Tests: scanner 45 passed, contracts 6 passed.

Still to verify on the demo laptop: hosts file, MetaMask with the real extension loaded, green with the Etherscan key, and the backup video.
