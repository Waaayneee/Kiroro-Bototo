# Sign Shield shared contract

This file is FROZEN once the team starts. Nobody edits anything in `shared/` during the build. If something here is wrong, tell Wayne, and Wayne changes it on `main` and tells everyone to pull.

Every role builds against this file so the three parts fit together without anyone touching another role's folder.

---

## 1. Folder ownership

| Path | Owner | Others may |
|---|---|---|
| `extension/` | Role 1 (Extension) | Read only |
| `scanner/` | Role 2 (Scanner) | Read only |
| `demo/` | Role 3 (Demo assets) | Read only |
| `presenter/` | Role 4 (Presenter, uses Codex) | Read only |
| `shared/`, `prompts/`, `.gitignore`, `README.md`, `TEAM_ROLES.md`, `sign-shield-design.md` | Wayne | Read only |

No root `package.json`, no root `requirements.txt`, no root lockfile. Each role keeps its own dependencies, `.env`, `.env.example`, and `README.md` inside its own folder.

## 2. Ports and URLs

| Service | URL |
|---|---|
| Scanner | `http://localhost:8000` |
| Scam demo site | `http://uniswap-rewards.xyz:8081` (hosts file maps it to 127.0.0.1) |
| Legit demo site | `http://safeswap.test:8082` (hosts file maps it to 127.0.0.1) |

Chain for the demo is Sepolia, chain id `11155111`.

## 3. Which requests are in scope

The extension sends a request to the scanner ONLY if it matches one of these. Everything else passes straight to the wallet with no popup and no scanner call.

| Method | Condition | `request_type` |
|---|---|---|
| `eth_sendTransaction` | `data` starts with `0x095ea7b3` (case-insensitive) | `erc20_approve` |
| `eth_sendTransaction` | `data` starts with `0x39509351` | `erc20_increase_allowance` |
| `eth_sendTransaction` | `data` starts with `0xa22cb465` | `set_approval_for_all` |
| `eth_signTypedData_v4` or `eth_signTypedData_v3` | `primaryType` is `Permit` | `erc2612_permit` |
| `eth_signTypedData_v4` or `eth_signTypedData_v3` | `primaryType` is `PermitSingle` or `PermitBatch` | `permit2_allowance` |
| `eth_signTypedData_v4` or `eth_signTypedData_v3` | `primaryType` is `PermitTransferFrom` or `PermitBatchTransferFrom` | `permit2_transfer` |

For typed data, `params[1]` may be a JSON string or an object. Both sides must handle both.

The scanner makes the final call. If it receives something out of scope (for example `setApprovalForAll` with approved set to false), it returns `in_scope: false` and the extension passes the request through with no popup.

## 4. Scanner API

### `GET /health`

Returns `{"ok": true}`.

### `POST /scan`

Request body

```json
{
  "request_id": "string, unique per request, made by the extension",
  "origin": "hostname of the page, for example uniswap-rewards.xyz",
  "chain_id": 11155111,
  "from": "0x... the user's address",
  "method": "eth_sendTransaction | eth_signTypedData_v4 | eth_signTypedData_v3",
  "params": ["exactly the params array the page passed to the wallet"]
}
```

Response body (always HTTP 200 for a request it understood)

```json
{
  "request_id": "same as request",
  "in_scope": true,
  "verdict": "green | amber | red | null when not in scope",
  "score": 125,
  "request_type": "one of the request_type values in section 3, or null",
  "summary": "one or two plain sentences, or null when not in scope",
  "summary_source": "ai | template | null",
  "details": {
    "token": {"address": "0x...", "symbol": "mUSDT", "name": "Mock USD"},
    "spender": "0x...",
    "amount_display": "Unlimited | 100 mUSDT | All NFTs in this collection",
    "expiry_display": "2030-01-01 or null",
    "exposure_percent": 100
  },
  "signals": [
    {"id": "unlimited_amount", "label": "Unlimited amount", "points": 20}
  ],
  "incomplete_checks": ["contract_age"],
  "latency_ms": 1840
}
```

`details.token` may be null if the token can't be read. `exposure_percent` may be null. For `permit2_allowance` with several tokens (`PermitBatch`), use the riskiest token for `details`.

Errors: HTTP 400 with `{"error": "message"}` for malformed input.

Examples of every shape are in `shared/fixtures/`.

## 5. Signals and points

| `id` | When it fires | Points |
|---|---|---|
| `unlimited_amount` | Amount is the max value for its type, or larger than 10x the user's balance | +20 |
| `approve_all_nfts` | `set_approval_for_all` with approved true | +25 |
| `balance_exposed_over_50` | Allowed amount covers more than 50% of the user's balance of that token | +40 |
| `spender_new_under_7_days` | Spender contract deployed less than 7 days ago | +20 |
| `spender_unverified` | Spender source code not verified on the block explorer | +15 |
| `lookalike_domain` | Origin imitates a protected domain but isn't it | +30 |
| `spender_is_eoa` | Spender has no contract code (plain wallet) | +25 |
| `long_expiry_over_30_days` | Permit or Permit2 expiry or deadline more than 30 days away | +10 |
| `trusted_spender` | Spender is on the trusted list | minus 40 |

`incomplete_checks` ids are `contract_age`, `verification`, `balance`, `token_info`, `is_contract`.

## 6. Verdict bands

| Score | Verdict |
|---|---|
| below 30 | green |
| 30 to 59 | amber |
| 60 and above | red |

Rule: if `incomplete_checks` is not empty and the verdict would be green, return amber instead. Missing data must never produce green.

## 7. Explanation rules

- The AI only receives the decoded details and the signals that fired.
- It writes one or two plain sentences, under 45 words, saying what the request allows, who gets it, and the biggest concern.
- It must not add facts that aren't in its input.
- If the AI call fails or takes more than 3 seconds, the scanner uses a template sentence and sets `summary_source` to `template`.

## 8. Extension behaviour

- Shows a small "Checking" popup over the page while waiting.
- Waits up to 8 seconds for the scanner. On timeout or error it shows an amber popup saying Sign Shield couldn't check the request, with the origin and method, plus Block and Continue.
- Continue forwards the original request to the wallet unchanged and returns the wallet's result to the page.
- Block rejects the page's promise with the standard EIP-1193 error `{ "code": 4001, "message": "User rejected the request." }`.
- Never blocks on its own. Never asks for, reads, or stores keys or seed phrases.

## 9. `demo/deployments.json`

Written by Role 3 after deploying. The scanner READS it at startup if it exists (read only, never writes it).

```json
{
  "chain_id": 11155111,
  "mock_token": {"address": "0x...", "symbol": "mUSDT", "name": "Mock USD", "decimals": 6},
  "drainer": "0x...",
  "legit_spender": "0x...",
  "trusted_spenders": ["0x... (the legit_spender, plus anything else safe)"],
  "scam_site_domain": "uniswap-rewards.xyz",
  "legit_site_domain": "safeswap.test"
}
```

## 10. Fixtures

| File | Expected result |
|---|---|
| `request_erc20_approve_unlimited.json` | In scope, red on the demo (unlimited, lookalike domain) |
| `request_erc20_approve_exact_100.json` | In scope, green when spender is trusted |
| `request_set_approval_for_all_true.json` | In scope, at least amber |
| `request_permit2_single_unlimited.json` | In scope, red on the demo |
| `request_erc2612_permit_unlimited.json` | In scope, red on the demo |
| `request_personal_sign_login_OUT_OF_SCOPE.json` | Extension never sends it. If sent, scanner returns in_scope false |
| `response_*.json` | Example scanner responses for the extension to render while the real scanner isn't ready |

Addresses in fixtures are placeholders. Real ones come from `demo/deployments.json`.
