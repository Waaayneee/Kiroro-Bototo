# Sign Shield demo assets (Role 3)

Everything the live demo runs on: test contracts on **Sepolia**, a fake scam site, a legit site, and helper scripts.
Testnet only. Never use a wallet that holds real money.

| Thing | Where |
|---|---|
| Scam site (fake "Uniswap Rewards" airdrop) | `http://uniswap-rewards.xyz:8081` → `demo/scam-site/` |
| Legit site ("SafeSwap") | `http://safeswap.test:8082` → `demo/legit-site/` |
| Deployed addresses | `demo/deployments.json` (format: `shared/CONTRACT.md` section 9) |
| Contracts (Foundry) | `demo/contracts/` (`MockUSD`, `SafeSwapRouter`, `Drainer`) |
| Scripts | `demo/scripts/` (`check-wallets.sh`, `deploy.sh`, `drain.sh`, `remint.sh`) |

---

## Presenter: run the demo (demo laptop)

You need: Chrome, MetaMask with the demo wallet, Python 3, and this repo on `main` after the merge.
Contracts are already deployed by Role 3, so you do **not** need Foundry or any private key for the core demo.

### 1. Map the demo domains to your own machine (once)

Add these two lines to your hosts file:

```
127.0.0.1 uniswap-rewards.xyz
127.0.0.1 safeswap.test
```

- **macOS / Linux:** `sudo nano /etc/hosts`, paste, save.
- **Windows:** open Notepad **as Administrator**, open `C:\Windows\System32\drivers\etc\hosts`, paste, save.
  Then run `ipconfig /flushdns` in a terminal.

Check: `ping uniswap-rewards.xyz` should answer from `127.0.0.1`.

### 2. Serve both sites (two terminals, from the repo root)

```
python3 -m http.server 8081 --bind 127.0.0.1 --directory demo/scam-site
```
```
python3 -m http.server 8082 --bind 127.0.0.1 --directory demo/legit-site
```

On Windows use `python` instead of `python3`.
Each site reads its addresses from its own `deployments.json` (a copy of `demo/deployments.json`).

### 3. Start the scanner and load the extension

- Scanner: follow `scanner/README.md` (runs on `http://localhost:8000`, check `http://localhost:8000/health`).
- Extension: follow `extension/README.md` (Chrome → `chrome://extensions` → Developer mode → Load unpacked → `extension/`).

### 4. MetaMask setup (once)

1. Turn on test networks: MetaMask → network menu → **Show test networks** → select **Sepolia**.
   (The sites also ask MetaMask to switch to Sepolia when you click Connect.)
2. Import the token: **Import tokens** → Custom token → paste the `mock_token.address` from `demo/deployments.json`.
   Symbol `mUSDT`, decimals `6`. You should see **850 mUSDT**.
3. The demo wallet needs a little Sepolia ETH for gas, only for the approve buttons.

### 5. Which button does what

Open the sites with the real hostnames above, **not** `localhost`. Sign Shield's lookalike check reads the hostname.

| Site | Button | Wallet request | Sign Shield should show |
|---|---|---|---|
| Scam | Connect wallet | `eth_requestAccounts`, then switch to Sepolia | Nothing |
| Scam | **Claim airdrop** | `eth_signTypedData_v4`, Permit2 `PermitSingle`, unlimited mUSDT to the Drainer, expiry 2030 | **Red** |
| Scam | **Verify eligibility** | `eth_sendTransaction` `approve(Drainer, max uint256)` on MockUSD | **Red** |
| Legit | Connect wallet | `eth_requestAccounts`, then switch to Sepolia | Nothing |
| Legit | **Approve 100 mUSDT** | `eth_sendTransaction` `approve(SafeSwapRouter, 100 mUSDT)` | **Green** (trusted spender) |
| Legit | **Sign in** | `personal_sign` login message | **Nothing** (out of scope, goes straight to MetaMask) |
| Legit | Presenter tools → Revoke Drainer approval | `approve(Drainer, 0)` | Possibly a popup. Click Continue. Used only to reset between rehearsals |

Each page shows the wallet's live mUSDT balance, so after you **Block**, the audience sees the balance is still 850.

Suggested flow (matches `sign-shield-design.md` section 12):
1. Scam site → Connect → **Claim airdrop** → Sign Shield red → **Block**. Balance still 850.
2. Scam site → **Verify eligibility** → red → **Block**.
3. Legit site → Connect → **Approve 100 mUSDT** → green → Continue.
4. Legit site → **Sign in** → no Sign Shield popup, MetaMask opens directly.

---

## Optional: "without Sign Shield" moment (needs the deployer key)

This shows what happens if the user ignores the warning. It needs `demo/.env` with the deployer key, so run it on Role 3's laptop or with Role 3 on call.

1. On the scam site click **Verify eligibility** and choose **Continue**, then confirm in MetaMask.
   Only the approve path can be drained. A Permit2 signature on its own moves nothing on-chain.
2. Run `bash demo/scripts/drain.sh`. The demo wallet's mUSDT moves to the attacker, and the page balance drops to 0 after a refresh.
3. Reset for the next run:
   - `bash demo/scripts/remint.sh` tops the demo wallet back up to exactly 850 mUSDT.
   - On the legit site, open **Presenter tools** → **Revoke Drainer approval**, so a later `drain.sh` can't take anything.

If the demo wallet never approved the Drainer (you clicked Block), `drain.sh` prints that nothing can be taken.

On Windows run these scripts in **Git Bash**.

---

## Role 3: deploy from scratch

Needs [Foundry](https://getfoundry.sh) (`forge`, `cast`), Node/npm, and Bash (Git Bash on Windows).

1. `cp demo/.env.example demo/.env`, then fill in:
   - `SEPOLIA_RPC_URL`: from Wayne
   - `DEPLOYER_PRIVATE_KEY`: throwaway testnet-only deployer key, from Wayne. Never commit it.
   - `DEMO_WALLET_ADDRESS`: the demo wallet's **public** address, from Role 4
2. `bash demo/scripts/check-wallets.sh` confirms the RPC is Sepolia and the deployer has Sepolia ETH.
3. `bash demo/scripts/deploy.sh` will:
   - install the Solidity deps (`npm install` in `demo/contracts`)
   - deploy all three contracts
   - mint 850 mUSDT to the demo wallet
   - write `demo/deployments.json` plus a copy in `scam-site/` and `legit-site/`
4. Commit `demo/deployments.json` and the two site copies, then push `role-demo`.
5. Leave `Drainer` **unverified** on Etherscan, so the scanner flags it.
   Verifying `SafeSwapRouter` and `MockUSD` is optional.

Local tests (no network): `cd demo/contracts && npm install && forge test`

To rehearse without Sepolia, start `anvil --chain-id 11155111`.
Then point the scripts at a separate env file with `DEMO_ENV_FILE=/path/to/anvil.env bash demo/scripts/deploy.sh`.
Delete the generated `deployments.json` files afterwards, because they hold local addresses.

### Contracts

| Contract | What it does |
|---|---|
| `MockUSD` | ERC-20 + ERC-2612 Permit, "Mock USD" / `mUSDT`, 6 decimals, owner-only `mint` |
| `SafeSwapRouter` | Harmless legit spender. `deposit` / `withdraw` only move a user's own tokens back to them |
| `Drainer` | `drain` / `drainAll` call `transferFrom` to move a victim's approved tokens to the attacker (the deployer). Only the attacker can call it |

## Troubleshooting

| Problem | Fix |
|---|---|
| Site says `deployments.json not found` | Contracts aren't deployed yet, or you served the wrong folder. Use `--directory demo/scam-site`. You can also paste addresses into the `CONFIG` block at the top of the page |
| Chrome shows "connection not secure" or tries https | Type the full `http://` URL. If Chrome's "Always use secure connections" is on, click "Continue to site" |
| `uniswap-rewards.xyz` doesn't load | The hosts file wasn't saved as admin, or the DNS cache is stale. Check `ping uniswap-rewards.xyz` |
| Balance shows `?` | MetaMask isn't on Sepolia, or the token address is wrong |
| Approve fails with "insufficient funds" | The demo wallet needs a little Sepolia ETH for gas |
| SafeSwap "Approve 100 mUSDT" shows **amber**, not green | The scanner couldn't finish the contract-age or verification check, and missing data never gives green. Check that `scanner/.env` has `ETHERSCAN_API_KEY` and `SEPOLIA_RPC_URL`. Etherscan can take a few minutes to index newly deployed contracts, so deploy early and run one test scan before the demo |

## Verified with the scanner (local chain, no Etherscan key)

| Button | Verdict |
|---|---|
| Scam: Claim airdrop | Red (score 100: unlimited, 100% exposed, lookalike domain, expiry 2030) |
| Scam: Verify eligibility | Red (score 90: unlimited, 100% exposed, lookalike domain) |
| Legit: Approve 100 mUSDT | Amber without Etherscan (trusted spender, -40). Expected green on Sepolia with the key |
| Legit: Sign in | Not in scope, no popup |
