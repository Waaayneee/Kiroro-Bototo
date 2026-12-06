# Sign Shield scanner (Role 2)

FastAPI service on `http://localhost:8000` that decodes approval and Permit requests, scores them with the fixed rules in `shared/CONTRACT.md`, and returns a verdict with a one or two sentence explanation.

## Run it

macOS or Linux, Python 3.10 or newer:

```
cd scanner
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env        # then fill in the keys
uvicorn main:app --port 8000
```

Windows PowerShell: use `.venv\Scripts\Activate.ps1` instead of `source .venv/bin/activate`.

Check it:

```
curl http://localhost:8000/health
curl -s -X POST localhost:8000/scan -H 'Content-Type: application/json' -d @../shared/fixtures/request_permit2_single_unlimited.json
```

## Env vars (`scanner/.env`, never committed)

| Name | Needed for | Without it |
|---|---|---|
| `SEPOLIA_RPC_URL` | `is_contract`, `token_info`, `balance` | Those checks are listed in `incomplete_checks` |
| `ETHERSCAN_API_KEY` | `contract_age`, `verification` (Etherscan V2 multichain API) | Same |
| `OPENAI_API_KEY` | AI summary | Template summary, `summary_source` is `template` |
| `OPENAI_MODEL` | Model name, default `gpt-5.4-nano` | Default used |
| `OPENAI_REASONING_EFFORT` | Default `low`. Try `none` or `minimal` for speed if your model accepts it | Default used |
| `RPC_URL_<chain id>` | Other EVM chains, for example `RPC_URL_1` | Network checks on that chain are incomplete |
| `DEPLOYMENTS_PATH` | Override path to `deployments.json` | `../demo/deployments.json` |

The scanner works with no keys at all. It just can't return green then, because missing data never produces green.

## Tests

```
pip install -r requirements-dev.txt
python -m pytest -q
```

The tests run the real lookup and OpenAI code against a fake RPC node, Etherscan and OpenAI, so they need no keys and no internet.

## How it decides

1. `decode.py` reads the request. Calldata for `approve`, `increaseAllowance` and `setApprovalForAll`. Typed data for ERC-2612 `Permit` (plus DAI-style `allowed`), Permit2 `PermitSingle`, `PermitBatch`, `PermitTransferFrom` and `PermitBatchTransferFrom`. `params[1]` can be a JSON string or an object. Anything else, and `setApprovalForAll(..., false)`, is `in_scope: false`. Input that claims to be in scope but doesn't parse gets HTTP 400.
2. `chain.py` runs the lookups in parallel, 2 seconds each, cached for 10 minutes (balances for 30 seconds). Spender code, contract creation time, source verification, token symbol, name and decimals, and the user's balance. A failed lookup goes into `incomplete_checks`. A plain wallet spender has no creation record or source, so those two aren't counted as failed for it.
3. `scoring.py` applies the signals and points from CONTRACT section 5 and the bands from section 6.
4. `explain.py` asks OpenAI for one or two sentences, giving it only the decoded details and the signals that fired. Over 3 seconds, an error, an empty reply, more than 60 words, or a link in the reply all fall back to the template.

## Decisions I made inside this folder

- **Unlimited** means an amount of 2^159 or more. That covers max uint256, max uint160 (Permit2) and near-max values, plus the contract's "more than 10x your balance" case. The label then reads "Far more than you hold" and the amount shows as a number.
- **Batches** (`PermitBatch`, `PermitBatchTransferFrom`) show the riskiest token: unlimited first, then the largest amount. Lookups run for that token only.
- **Exposure** is `amount / balance`, capped at 100. A zero balance gives 0%. NFT approvals always show 100.
- **Lookalike.** A site is legit if it is a protected domain, a subdomain of one, or on the same registrable domain. It's flagged if it contains a protected brand name (4 or more letters), or if its name is within edit distance 2 of a brand of 6 or more letters after folding look-alike characters (`0`→`o`, `1`→`l`, `rn`→`m` and so on). Brands shorter than 6 letters (like `aave`) need distance 1 and the same first letter, so `aav3.com` is flagged but `dave.com` isn't. Everyday-word brands (curve, sushi, blur, lido) are left off the list to avoid false alarms.
- **Trusted spenders** come from `config/trusted_spenders.json` (keyed by chain id; Permit2 is trusted on every chain) plus `trusted_spenders` in `demo/deployments.json`. That file is re-read whenever it changes, so the scanner can be started before Role 3 pushes it.
- If the token lookup fails but the token is `mock_token` in `deployments.json`, its symbol and decimals come from there.

## Security notes

- The scanner only ever receives the request, the site's hostname and the user's public address. It never sees keys or seed phrases and never logs request params.
- Bodies over 64 KB, bad JSON, and wrong types get HTTP 400 with `{"error": "..."}`. Unexpected errors return a generic 500 with no stack trace.
- Token names and symbols come from contracts an attacker controls. They are stripped to printable characters, `<`, `>` and backticks are removed, they are capped at 16 or 40 characters, and they go to OpenAI as quoted JSON data. A prompt injection can at worst spoil one sentence, because the rules set the verdict.
- Nothing in the request is fetched or executed. The scanner only calls the configured RPC URL, Etherscan and OpenAI.
- **CORS is open to all origins. That's for local development only.** Before shipping, restrict it to the extension's `chrome-extension://<id>` origin.

## Known limits

- With keys set, the lookups take up to 2 seconds and OpenAI up to 3 more, so the worst case is about 5 seconds. That's inside the extension's 8 second wait. Typical runs should land well under 3 seconds once the cache is warm.
- No transaction simulation (out of scope).
- The lookalike check uses a small built-in suffix list, not the full Public Suffix List.
