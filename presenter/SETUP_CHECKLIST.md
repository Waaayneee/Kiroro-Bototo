# Sign Shield demo-day setup checklist

Use this on the demo laptop. Check an item only after verifying it there. Do not write a recovery phrase or private key here.

## Laptop and browser

- [ ] Demo laptop is plugged in or fully charged; Chrome is ready.
- [ ] MetaMask is installed in Chrome and unlocked to the throwaway demo wallet.
- [ ] Wallet is on Sepolia (chain ID `11155111`); recovery phrase remains on this laptop and is never recorded or shared.
- [ ] Wallet has a little Sepolia ETH for gas.
- [ ] Wallet has exactly 850 mUSDT before the demo; verify the token and balance in MetaMask or the demo UI.
- [x] Python 3 is installed (`python3 --version` reported `Python 3.15.2`).
- [ ] `/etc/hosts` contains `127.0.0.1 uniswap-rewards.xyz` and `127.0.0.1 safeswap.test`.
- [ ] Screen brightness is high enough for the room.
- [ ] Desktop notifications and unrelated popups are off.
- [ ] Chrome zoom is set to the rehearsed value (record it here: ______%).
- [ ] Only the required demo tabs are open: scam site, legit site, and any explicitly needed wallet/scanner tabs. Close all unrelated tabs.

## Services and demo flow

- [ ] Scanner is running at `http://localhost:8000`; `/health` returns `{"ok": true}`.
- [ ] Required scanner API keys are configured locally and are not visible on screen or in git.
- [ ] Sign Shield extension is loaded and enabled in Chrome.
- [ ] Scam site is served at `http://uniswap-rewards.xyz:8081`.
- [ ] Legit site is served at `http://safeswap.test:8082`.
- [ ] Scam Claim produces a red warning before MetaMask; Block rejects it and leaves the wallet at 850 mUSDT.
- [ ] SafeSwap Approve 100 mUSDT produces green; Continue reaches MetaMask and completes the intended test action.
- [ ] SafeSwap Sign in produces no Sign Shield popup.
- [ ] Backup video plays and shows all four acts.

## Rehearsal and recovery

- [ ] Full script completed twice in a row in under 3 minutes.
- [ ] Backup video location (outside the repo): ______________________________
- [ ] Backup video playback verified on the demo laptop.
- [ ] Current known issues are recorded in `presenter/BUGS.md` (if any).
- [ ] Starting balance has been restored to 850 mUSDT after rehearsal, if any test changed it.

## Current handoff status

The Python check is verified on this machine. The host mappings are not present and could not be written because this process lacks permission to change `/etc/hosts`. All other boxes remain unchecked until verified on the demo laptop. The current checkout does not include the demo, extension, scanner, or teammate branches, so end-to-end readiness is not yet established.
