# Role 2, Scanner (paste everything below into Claude Code)

You are building the scanner service for Sign Shield in a 2 hour hackathon. Three other people are building other parts at the same time in other folders. Work fast, keep it simple, and finish the must-haves before anything else.

## Background

Sign Shield warns crypto users before they sign a dangerous wallet request. Drainer sites trick people into signing token approvals or Permit signatures that hand over their tokens.

A Chrome extension (built by Role 1) catches approval and Permit requests on any website and sends them to your scanner. Your scanner decodes the request, checks the spender and the website, scores the risk with fixed rules, asks OpenAI to turn the findings into one or two plain sentences, and returns a verdict. The extension shows that verdict in a popup with Block and Continue.

Read these files before writing code, in this order.
1. `sign-shield-design.md` (what the product does and why)
2. `shared/CONTRACT.md` (the exact API, request types, signals, points, and bands you must follow)
3. `TEAM_ROLES.md` (timeline and git rules)

## Decisions already made (don't revisit)

| Decision | Why |
|---|---|
| Python with FastAPI on `http://localhost:8000` | Team choice |
| Rules decide the verdict, AI only explains | Judges will ask what happens if the AI is wrong. The AI can't invent a warning |
| OpenAI writes the explanation, with a template fallback after 3 seconds | Team choice. The popup must always work even without AI |
| Signals, points, and bands exactly as CONTRACT sections 5 and 6 | So the extension and demo can rely on them |
| Missing data never produces green | A failed lookup must not look safe |
| Sepolia testnet for the demo, other EVM chains allowed if config exists | The demo runs on Sepolia |
| No transaction simulation | Out of scope for 2 hours |

## Your task

### Must-have (target 0:10 to 0:55)
1. `scanner/` FastAPI app with `GET /health` and `POST /scan` matching CONTRACT section 4 exactly. CORS open to all origins (dev only).
2. Decoders for every `request_type` in CONTRACT section 3.
   - Calldata for `approve`, `increaseAllowance`, `setApprovalForAll` (use `eth_abi` or decode the 32-byte words by hand).
   - Typed data for ERC-2612 `Permit`, Permit2 `PermitSingle`, `PermitBatch`, `PermitTransferFrom`, `PermitBatchTransferFrom`. `params[1]` may be a JSON string or an object.
   - Anything else, or `setApprovalForAll` with approved false, returns `in_scope: false`.
3. Signals you can compute without the network: `unlimited_amount` (max value case), `approve_all_nfts`, `long_expiry_over_30_days`, `lookalike_domain`, `trusted_spender`.
   - Lookalike: keep a protected list in `scanner/config/protected_domains.json` (at least uniswap.org, app.uniswap.org, opensea.io, metamask.io, pancakeswap.finance, aave.com, binance.com). Flag when the origin contains a protected brand name but isn't that domain or a subdomain of it, or when the registrable name is within edit distance 2 of a protected one.
   - Trusted list in `scanner/config/trusted_spenders.json`, plus `trusted_spenders` from `demo/deployments.json` loaded at startup if that file exists (read only).
4. Scoring and bands exactly as CONTRACT sections 5 and 6, including the "never green with incomplete checks" rule.
5. Template explanations that always work, one per `request_type`, filled in with the token, amount, spender, and the top signal.
6. Run each request fixture in `shared/fixtures/` through `/scan` and get the expected `in_scope` results from CONTRACT section 10.

### Should-have (target 0:55 to 1:15)
7. Network signals using env vars `SEPOLIA_RPC_URL` and `ETHERSCAN_API_KEY` (use Etherscan's multichain V2 API, check its current docs for the exact endpoints).
   - `spender_is_eoa` with `eth_getCode`
   - `spender_new_under_7_days` from the contract creation transaction's block time
   - `spender_unverified` from the explorer's source code endpoint
   - Token symbol, name, decimals, and the user's `balanceOf` for `balance_exposed_over_50`, `unlimited_amount` (over 10x balance), `amount_display`, and `exposure_percent`
   - Run lookups in parallel with short timeouts (about 2 seconds each). On failure add the id to `incomplete_checks` and carry on.
8. OpenAI explanation using env vars `OPENAI_API_KEY` and `OPENAI_MODEL`. Pick a current small fast model as the default (check the OpenAI docs). Follow CONTRACT section 7. Hard timeout of 3 seconds, then use the template and set `summary_source` to `template`.

### Nice-to-have (only if everything above works)
- In-memory cache of lookups per address for 10 minutes
- `pytest` tests for decoders and scoring using the fixtures

## Files you may create or edit
Only files inside `scanner/`. Include `scanner/requirements.txt`, `scanner/.env.example` (names only, no real keys), and `scanner/README.md` with run steps.

## Do not touch
- Anything outside `scanner/`, including `shared/`, `prompts/`, `extension/`, `demo/`, root files, and `sign-shield-design.md`. You may READ `demo/deployments.json` at runtime, never write it.
- Never commit `.env` or any real key.
- Never `git add .` or `git add -A`. Only `git add scanner/`.

## Git
```
git checkout main && git pull origin main
git checkout -b role-scanner
# work, then often:
git add scanner/
git commit -m "scanner: <what changed>"
git push -u origin role-scanner
```
Hard stop on new features at 1:15. Push your final work by then.

## How to verify it works
1. `cd scanner && python -m venv .venv && source .venv/bin/activate && pip install -r requirements.txt && uvicorn main:app --port 8000` (adjust to your file names, and write the real command in `scanner/README.md`).
2. `curl http://localhost:8000/health` returns `{"ok": true}`.
3. For every request fixture, `curl -s -X POST localhost:8000/scan -H 'Content-Type: application/json' -d @../shared/fixtures/<file>.json` returns the shape in CONTRACT section 4, and `in_scope` matches CONTRACT section 10.
4. With no network keys set, permits and unlimited approvals from `uniswap-rewards.xyz` still come back at least amber, with `incomplete_checks` filled and `summary_source` set to `template`.
5. With keys set, response time is under 3 seconds and `summary_source` is `ai`.
6. Send a malformed body and get HTTP 400, not a crash.

## Report back in this format
```
ROLE 2 SCANNER REPORT
Branch pushed: yes or no, last commit hash
Must-haves: done or not done for each of items 1 to 6
Should-haves: done or not done for items 7 and 8
Verification results: steps 1 to 6, pass or fail each, with the verdict and score for each fixture
Run command:
Env vars needed:
Known bugs or limits:
Anything the extension, demo assets, or presenter person needs to know:
```
