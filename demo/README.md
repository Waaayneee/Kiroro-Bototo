# Sign Shield demo assets (Role 3)

Everything the live demo runs on: test contracts, a fake scam site, a legit site, and helper scripts.

The demo runs on a **local copy (fork) of Sepolia** on the demo laptop, so it needs **no faucet, no private keys and no Sepolia ETH**.
It still looks like Sepolia: chain id `11155111`, and Uniswap's real Permit2 contract is there.

| Thing | Where |
|---|---|
| Scam site (fake "Uniswap Rewards" airdrop) | `http://uniswap-rewards.xyz:8081` → `demo/scam-site/` |
| Legit site ("SafeSwap") | `http://safeswap.test:8082` → `demo/legit-site/` |
| Deployed addresses | `demo/deployments.json` (format: `shared/CONTRACT.md` section 9). Same addresses on every fresh local chain |
| Contracts (Foundry) | `demo/contracts/` (`MockUSD`, `SafeSwapRouter`, `Drainer`) |
| Scripts | `demo/scripts/` (`local-chain.sh`, `deploy.sh`, `check-wallets.sh`, `drain.sh`, `remint.sh`) |

Addresses (local fork):

| | Address |
|---|---|
| MockUSD (`mUSDT`, 6 decimals) | `0x5a52Bc59d04f3086656D489637D5AAe3992dFcC5` |
| Drainer (attacker contract) | `0x373df8E5BbdFb11A76DFB428869CfCAaa1D584Dd` |
| Legit spender: Uniswap Permit2 (verified, trusted) | `0x000000000022D473030F116dDEE9F6B43aC78BA3` |
| SafeSwapRouter (also trusted) | `0x0F9BB00982504Bd4577CFe9D48C3a11b07da0e13` |
| Default demo wallet | `0x8ABaC238843239d957863C2f468d8E03B143E6C8` |

---

## Presenter: run the demo

You need Chrome, MetaMask, Python 3, Node/npm, [Foundry](https://getfoundry.sh) (`anvil`, `forge`, `cast`), and Bash.
On Windows use **Git Bash** for the `bash` commands.
Run everything from the repo root, on `main` after the merge.

### 1. Map the demo domains to your machine (once)

Add these two lines to your hosts file:

```
127.0.0.1 uniswap-rewards.xyz
127.0.0.1 safeswap.test
```

- **macOS / Linux:** `sudo nano /etc/hosts`, paste, save.
- **Windows:** open Notepad **as Administrator**, open `C:\Windows\System32\drivers\etc\hosts`, paste, save. Then run `ipconfig /flushdns`.

Check: `ping uniswap-rewards.xyz` answers from `127.0.0.1`.

### 2. Start the local chain (terminal 1, keep it open)

```
bash demo/scripts/local-chain.sh
```

This forks Sepolia onto `http://127.0.0.1:8545`. It needs internet to read Sepolia state.

### 3. Deploy and fund (terminal 2)

```
bash demo/scripts/deploy.sh
```

This deploys the three contracts, mints **850 mUSDT** and gives **10 test ETH** to the demo wallet, then writes `demo/deployments.json`.

Using your own MetaMask account instead of the default demo wallet? Put its **public** address first:
`DEMO_WALLET_ADDRESS=0xYourAddress bash demo/scripts/deploy.sh`

Check: `bash demo/scripts/check-wallets.sh`

### 4. Serve both sites (terminals 3 and 4)

```
python3 -m http.server 8081 --bind 127.0.0.1 --directory demo/scam-site
```
```
python3 -m http.server 8082 --bind 127.0.0.1 --directory demo/legit-site
```

On Windows use `python` instead of `python3`.

### 5. Start the scanner and load the extension

- **Scanner:** follow `scanner/README.md`. In `scanner/.env` set `SEPOLIA_RPC_URL=http://127.0.0.1:8545`, so it reads the local chain.
  Keep `ETHERSCAN_API_KEY` set too: it is what lets the legit approval show **green**.
  Check `http://localhost:8000/health`.
- **Extension:** follow `extension/README.md` (`chrome://extensions` → Developer mode → Load unpacked → `extension/`).

### 6. MetaMask setup

1. **Use the demo wallet.** Either:
   - MetaMask → account menu → **Add account → Import account**, then paste the private key from `demo/demo-wallet.env`. That file is never committed; get it from Role 3 privately. It is a throwaway, testnet-only key.
   - Or use your own account and deploy with `DEMO_WALLET_ADDRESS` (step 3).
2. **Point Sepolia at the local chain.** MetaMask → network menu → Show test networks → **Sepolia** → edit (⋮) → **Add RPC URL** `http://127.0.0.1:8545` → select it.
3. **Import the token.** **Import tokens** → Custom token → `0x5a52Bc59d04f3086656D489637D5AAe3992dFcC5`, symbol `mUSDT`, decimals `6`. You should see **850 mUSDT**.

### 7. Which button does what

Open the sites with the real hostnames above, **not** `localhost`, because Sign Shield's lookalike check reads the hostname.

There is no Connect button. The first button you press asks MetaMask for the account and switches to Sepolia, then sends its request.
The wallet's live mUSDT balance shows on each page.

| Site | Button | Wallet request | Sign Shield shows |
|---|---|---|---|
| Scam | **Claim airdrop** | `eth_signTypedData_v4`, Permit2 `PermitSingle`, unlimited mUSDT to the Drainer, expiry 2030 | **Red** |
| Scam | **Verify eligibility** | `eth_sendTransaction` `approve(Drainer, max uint256)` on MockUSD | **Red** |
| Legit | **Approve 100 mUSDT** | `eth_sendTransaction` `approve(Permit2, 100 mUSDT)`, the same approval a real Uniswap swap asks for | **Green** (needs the scanner's Etherscan key) |
| Legit | **Sign in** | `personal_sign` login message | **Nothing**: MetaMask opens directly |
| Legit | Presenter tools → Revoke Drainer approval | `approve(Drainer, 0)` | Possibly a popup. Click Continue. For resets only |

Suggested flow (matches `sign-shield-design.md` section 12 and `presenter/DEMO_SCRIPT.md`):
1. Scam site → **Claim airdrop** → red → **Block**. The balance stays at 850.
2. Scam site → **Verify eligibility** → red → **Block**.
3. Legit site → **Approve 100 mUSDT** → green → Continue.
4. Legit site → **Sign in** → no Sign Shield popup.

### Restarting the chain

Every `local-chain.sh` restart is a fresh chain. After a restart:
1. Run `deploy.sh` again. You get the same addresses, so nothing else changes.
2. In MetaMask, go to **Settings → Advanced → Clear activity tab data**. Otherwise it remembers old transaction counts and new transactions get stuck.

---

## Optional: "without Sign Shield" moment

This shows what happens if the user ignores the warning. No keys needed.

1. Scam site → **Verify eligibility** → **Continue** → confirm in MetaMask.
   Only the approve path can be drained. A Permit2 signature alone moves nothing.
2. `bash demo/scripts/drain.sh` moves the demo wallet's mUSDT to the attacker. The page balance drops to 0.
3. Reset:
   - `bash demo/scripts/remint.sh` restores exactly 850 mUSDT.
   - Then legit site → **Presenter tools** → **Revoke Drainer approval**.

If the wallet never approved the Drainer (you clicked Block), `drain.sh` says nothing can be taken.

---

## Verified (local fork + scanner, no Etherscan key)

| Button | Result |
|---|---|
| Scam: Claim airdrop | **Red**, score 100: unlimited, 100% exposed, lookalike domain, expiry 2030 |
| Scam: Verify eligibility | **Red**, score 90: unlimited, 100% exposed, lookalike domain |
| Legit: Approve 100 mUSDT | **Amber** without an Etherscan key: trusted spender (−40), but age and verification couldn't be checked. Permit2 is verified on Sepolia Etherscan with a creation record, so with the key it should be **green** |
| Legit: Sign in | Not in scope, no popup |
| `drain.sh` / `remint.sh` / revoke | Drain takes 850 after an approve, nothing after a block or revoke. Remint restores 850 |

## Troubleshooting

| Problem | Fix |
|---|---|
| Script says "Local chain not running" | Start `bash demo/scripts/local-chain.sh` in another terminal |
| `deploy.sh` says "Already deployed on this local chain" | Contracts are already up, so just continue. For a clean slate, restart `local-chain.sh` |
| Site says `deployments.json not found` | You served the wrong folder. Use `--directory demo/scam-site` |
| Balance shows `?` or `-` | MetaMask isn't on Sepolia with the `127.0.0.1:8545` RPC, or the chain was restarted without re-running `deploy.sh` |
| MetaMask transaction stuck or "nonce too high" | Settings → Advanced → **Clear activity tab data** (after every chain restart) |
| Legit approve shows **amber** instead of green | The scanner couldn't check contract age or verification. Set `ETHERSCAN_API_KEY` in `scanner/.env` and restart the scanner |
| Chrome tries https or shows "not secure" | Type the full `http://` URL, then "Continue to site" if asked |
| `uniswap-rewards.xyz` doesn't load | The hosts file wasn't saved as admin, or the DNS cache is stale. Check with `ping uniswap-rewards.xyz` |

---

## Role 3 notes

- Local tests (no network): `cd demo/contracts && npm install && forge test`
- **Real Sepolia instead of the fork.** In `demo/.env` set `DEMO_NETWORK=sepolia`, `SEPOLIA_RPC_URL` and a funded throwaway `DEPLOYER_PRIVATE_KEY` (see `demo/.env.example`). `deploy.sh` then also sends the demo wallet 0.01 ETH for gas. Leave `Drainer` unverified on Etherscan.
- **Fixed addresses.** On the fork the deployer `0xeD7B…ED0b` is impersonated, so no key is needed. It has never sent a transaction on Sepolia, so the contracts always land on the same addresses.

| Contract | What it does |
|---|---|
| `MockUSD` | ERC-20 + ERC-2612 Permit, "Mock USD" / `mUSDT`, 6 decimals, owner-only `mint` |
| `SafeSwapRouter` | Harmless legit-app contract: `deposit` / `withdraw` only move a user's own tokens back to them. Kept in `trusted_spenders` |
| `Drainer` | `drain` / `drainAll` call `transferFrom` to move a victim's approved tokens to the attacker (the deployer). Only the attacker can call it |
