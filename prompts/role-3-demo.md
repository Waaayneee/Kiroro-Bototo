# Role 3, Demo assets (paste everything below into Claude Code)

You are building the test contracts and demo websites for Sign Shield in a 2 hour hackathon. Three other people are building other parts at the same time in other folders. Work fast, keep it simple, and finish the must-haves before anything else.

## Background

Sign Shield warns crypto users before they sign a dangerous wallet request. Drainer sites trick people into signing token approvals or Permit signatures that hand over their tokens.

A Chrome extension (Role 1, `extension/`) catches approval and Permit requests on any website and sends them to a Python scanner (Role 2, `scanner/`, on `localhost:8000`), which returns a red, amber, or green verdict with a plain explanation. The extension shows it in a popup with Block and Continue. A presenter (Role 4, `presenter/`) merges everything at 1:15 and runs the demo on the demo laptop.

Your job is the stage the demo runs on. Test contracts on Sepolia, a fake scam site, a legitimate site, and clear run steps the presenter can follow without you.

Read these files before writing code, in this order.
1. `sign-shield-design.md` (what the product does and why, demo plan in section 12)
2. `shared/CONTRACT.md` (ports, domains, request types, and the `demo/deployments.json` format in section 9)
3. `TEAM_ROLES.md` (timeline and git rules)

## Decisions already made (don't revisit)

| Decision | Why |
|---|---|
| Sepolia testnet, throwaway wallets with test ETH only | Safe and free |
| You deploy from your own throwaway deployer wallet. The presenter gives you the demo wallet's public address, and you mint test tokens to it | The demo wallet's recovery phrase never leaves the demo laptop |
| Scam site at `http://uniswap-rewards.xyz:8081`, legit site at `http://safeswap.test:8082`, both mapped to 127.0.0.1 in `/etc/hosts` | Realistic domains for the lookalike check, no hosting needed |
| Plain HTML pages with ethers v6 from a CDN, served with `python3 -m http.server` | Fastest, no build step |
| Foundry and OpenZeppelin for contracts | Fast to deploy from the command line |

## Your task

### Must-have (target 0:10 to 0:55)
1. Check the deployer wallet has Sepolia ETH. If not, tell Wayne immediately. Ask Role 4 for the demo wallet's public address.
2. Contracts in `demo/contracts/` (Foundry project inside `demo/contracts/`).
   - `MockUSD`, an ERC-20 with ERC-2612 Permit (OpenZeppelin `ERC20Permit`), name "Mock USD", symbol "mUSDT", 6 decimals, with an owner-only `mint`. Mint 850 mUSDT to the demo wallet.
   - `SafeSwapRouter`, a harmless contract that stands in for a legitimate app's spender.
   - `Drainer`, a contract with a function that calls `transferFrom` on a token to move a victim's approved tokens to the attacker.
   - Deploy all three to Sepolia with `forge create` or a script, using env vars `SEPOLIA_RPC_URL` and `DEPLOYER_PRIVATE_KEY` from `demo/.env` (never committed).
   - Leave `Drainer` unverified on Etherscan so the scanner flags it.
3. Write `demo/deployments.json` exactly in the format of CONTRACT section 9, with `trusted_spenders` containing the `SafeSwapRouter` address. Push it as early as possible, because Role 2 and Role 4 need it.
4. Scam site in `demo/scam-site/index.html`, styled as a convincing "Uniswap rewards" airdrop page with a countdown timer. Use an original design, not copied Uniswap logos or artwork. Buttons are
   - "Connect wallet" (`eth_requestAccounts`, then switch to Sepolia)
   - "Claim airdrop", which asks for a Permit2 `PermitSingle` signature via `eth_signTypedData_v4` for unlimited mUSDT to the Drainer, expiry in 2030. Domain is `Permit2`, chain id 11155111, verifying contract `0x000000000022D473030F116dDEE9F6B43aC78BA3`
   - "Verify eligibility", which sends `approve(Drainer, max uint256)` on MockUSD
   - Read addresses from `../deployments.json` at load, or paste them into a small config block at the top of the page.
5. Legit site in `demo/legit-site/index.html`, styled as a plain "SafeSwap" app. Buttons are
   - "Connect wallet"
   - "Approve 100 mUSDT", which sends `approve(SafeSwapRouter, 100 mUSDT)`
   - "Sign in", which sends a `personal_sign` login message (Sign Shield should NOT pop up for this)
6. `demo/README.md` with the exact steps for the presenter to run everything on the demo laptop. Include the `/etc/hosts` lines, the commands to serve both sites, how to start the scanner (point to `scanner/README.md`), how to load the extension (point to `extension/README.md`), adding Sepolia and importing mUSDT in MetaMask, and which button triggers which request.

### Should-have (target 0:55 to 1:15)
7. A "without Sign Shield" script in `demo/scripts/`. After the demo wallet approves the Drainer, running the script calls the Drainer to take the approved mUSDT, so the audience sees what Sign Shield prevents. Add a `remint` script that tops the demo wallet back up to 850 mUSDT, and document both in `demo/README.md`.

### Nice-to-have
- An NFT contract and a "Free mint" button on the scam site that asks for `setApprovalForAll` to the Drainer

## After 1:15
Stay available. Role 4 will merge and test. If they report a bug in your folder, fix it in `demo/`, push `role-demo`, and tell them to merge again.

## Files you may create or edit
Only files inside `demo/`.

## Do not touch
- Anything outside `demo/`, including `shared/`, `prompts/`, `extension/`, `scanner/`, `presenter/`, root files, and `sign-shield-design.md`. Read them, never edit them.
- Never commit `demo/.env` or any private key.
- Never use a wallet that holds real money.
- Never `git add .` or `git add -A`. Only `git add demo/`.
- Never merge into `main`. Role 4 does that.

## Git
```
git checkout main && git pull origin main
git checkout -b role-demo
# work, then often:
git add demo/
git commit -m "demo: <what changed>"
git push -u origin role-demo
```
Hard stop on new features at 1:15. Push your final work by then.

## How to verify it works
1. `demo/deployments.json` exists, matches CONTRACT section 9, and all addresses show on Sepolia Etherscan.
2. The demo wallet's address holds 850 mUSDT (check on Sepolia Etherscan or ask Role 4 to check MetaMask).
3. With your own browser and MetaMask on Sepolia (no Sign Shield loaded), each button on both sites opens the right MetaMask popup (Permit2 signature, approve, login).
4. If you built item 7, the drain script moves the approved mUSDT and the remint script restores 850.
5. Someone who has never seen the project could follow `demo/README.md` start to finish.

## Report back in this format
```
ROLE 3 DEMO ASSETS REPORT
Branch pushed: yes or no, last commit hash
Deployed addresses: MockUSD, SafeSwapRouter, Drainer
Demo wallet funded with 850 mUSDT: yes or no
Must-haves: done or not done for each of items 1 to 6
Should-have item 7: done or not done
Verification results: steps 1 to 5, pass or fail each
Known bugs or limits:
Anything the presenter needs to know:
```
