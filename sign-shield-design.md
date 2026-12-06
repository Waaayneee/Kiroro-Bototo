# Sign Shield, design outline

Date 2026-12-06
Status, approved by the team
Owner, Wayne's team (CSC x Kiro 26 hackathon)

Items marked **(proposed)** were suggestions and have since been approved. Build details live in `shared/CONTRACT.md` and `TEAM_ROLES.md`.

---

## 1. What it is

Sign Shield is a browser extension that pops up over a website, like Grammarly, at the moment the site asks your wallet to sign something dangerous. It checks two kinds of request, token approvals and Permit signatures. It works out what the request would really allow, gives a red, amber, or green verdict with one or two plain sentences explaining why, and lets the user choose Continue or Block.

It sits on the website side, between the site and the wallet, so it works with any browser wallet (MetaMask, Rabby, Coinbase Wallet, OKX, Phantom, and others) without changing the wallet.

## 2. Why

The hackathon theme is "build a tool that helps someone spot, understand, or respond to a security risk."

Most crypto theft by drainer sites needs no hacking. The victim is tricked into signing a request they can't read. Wallet popups show raw numbers, contract addresses, or a generic "Signature request" title, so a dangerous Permit looks the same as a harmless login. Scam Sniffer's 2025 report found Permit and Permit2 signatures were the leading signature phishing method, and attackers are moving toward smaller, more frequent thefts that hit less experienced users.

Sign Shield targets the one moment every one of these thefts must pass through, the signature.

## 3. Who it's for

Everyday crypto users on desktop browsers, especially newcomers who can't read raw wallet requests. **(proposed)** Malaysian and SEA users are the pitch focus, since local investment and crypto scam losses are high.

## 4. Goals, non-goals, anti-goals

**Goals**
- Catch every token approval and Permit signature before the wallet popup appears
- Explain in plain words what the request would allow and who would get that permission
- Give a clear verdict (green, amber, red) and let the user decide
- Work with any browser wallet

**Non-goals for the prototype**
- Phone wallet apps
- Any request type other than approvals and Permits (transfers, swaps, logins, contract calls)
- Recovering funds or revoking old approvals
- Simulating transactions on a forked chain **(proposed, stretch goal only)**

**Anti-goals (failure even if it technically works)**
- Popping up on harmless actions, so users get annoyed and uninstall it
- The AI inventing a warning that isn't backed by a rule
- Blocking a request on its own, without the user choosing
- Ever asking for, reading, or storing a seed phrase or private key
- Being so slow that the user gives up waiting **(proposed target, verdict within 3 seconds)**

## 5. Prototype scope

| Item | Decision |
|---|---|
| Platform | Desktop browser extension (Chrome, Manifest V3) |
| Wallets | Any browser wallet, demo with MetaMask |
| Chains | Ethereum-style (EVM) chains, demo on Sepolia testnet |
| Mobile | Out of scope, listed as roadmap |

## 6. What it checks

| Request | How it arrives | What Sign Shield reads |
|---|---|---|
| ERC-20 `approve` | `eth_sendTransaction`, data starts with `0x095ea7b3` | Token, spender, amount |
| ERC-20 `increaseAllowance` **(proposed)** | `eth_sendTransaction`, data starts with `0x39509351` | Token, spender, added amount |
| NFT `setApprovalForAll` (ERC-721 and ERC-1155) | `eth_sendTransaction`, data starts with `0xa22cb465` | Collection, operator, approved true or false |
| ERC-2612 Permit | `eth_signTypedData_v4`, primary type `Permit` | Token, spender, value, deadline |
| Permit2 allowance (`PermitSingle`, `PermitBatch`) | `eth_signTypedData_v4`, domain name `Permit2` | Tokens, spender, amounts, expiration |
| Permit2 signature transfer (`PermitTransferFrom`) **(proposed)** | `eth_signTypedData_v4`, domain name `Permit2` | Token, amount, spender |

Every other request passes straight through with no popup. A `setApprovalForAll` with approved set to false (removing permission) also passes through, since it's safe.

## 7. User flow

1. The user clicks a button on a website, for example "Claim airdrop."
2. The site sends a request to the wallet. Sign Shield catches it first and holds it.
3. If it isn't an approval or Permit, Sign Shield releases it at once and nothing appears.
4. If it is, Sign Shield shows a small "Checking" popup over the page.
5. The scanner returns a verdict and explanation, usually within a few seconds.
6. The popup shows the verdict, the explanation, the key facts, and two buttons.
7. Continue passes the request on to the wallet as normal. Block cancels it, and the site receives a normal "user rejected" response.

**Popup sketch (red case)**

```
+--------------------------------------------------+
|  SIGN SHIELD                          HIGH RISK  |
|                                                  |
|  This is not a claim. It lets a contract created |
|  3 hours ago take all 850 of your USDT, until    |
|  2030. This site is imitating Uniswap.           |
|                                                  |
|  Type        Permit2 signature                   |
|  Token       USDT, unlimited                     |
|  Spender     0x7a3f...c3d2 (unverified, 3h old)  |
|  Site        uniswap-rewards.xyz                 |
|                                                  |
|        [ Block ]              [ Continue ]       |
+--------------------------------------------------+
```

Green and amber cases use the same layout with a calmer colour and wording.

## 8. How the verdict is decided

The verdict comes from rules. The AI does not decide it.

**Agreed signals**

| Signal | Proposed points |
|---|---|
| Unlimited amount (maximum value, or far more than the user holds) | +20 |
| `setApprovalForAll` granting a whole collection | +25 |
| Share of the user's balance of that token exposed is over 50% | +40 |
| Spender contract is less than 7 days old | +20 |
| Spender contract source code is not verified | +15 |
| Website domain looks like a well-known site (lookalike) | +30 |

**Proposed extra signals**

| Signal | Proposed points |
|---|---|
| Spender is a plain wallet address, not a contract | +25 |
| Permit or Permit2 expiry is more than 30 days away | +10 |
| Spender is on a small list of known trusted contracts (for example the real Uniswap router) | minus 40 |

**Verdict bands (proposed)** 0 to 29 green, 30 to 59 amber, 60 and above red. The numbers are starting guesses to be tuned on test cases.

**Exposure for signatures.** A Permit moves nothing by itself, so Sign Shield compares the amount it allows with the user's current balance of that token to work out how much is exposed.

**If a lookup fails** (block explorer down, timeout), that signal is skipped and the popup says some checks could not be completed. It never shows green purely because data was missing.

## 9. The AI explanation

- Input is only the decoded request and the list of signals that fired, with their values.
- Output is one or two plain sentences that say what the request allows, who gets it, and the biggest reason for concern.
- It may not add facts that aren't in the input.
- If the AI call fails or is slow, a fixed template sentence is used instead, so the popup always works.

## 10. Approaches considered

| Approach | Covers | Trade-off | Decision |
|---|---|---|---|
| 1. Extension on the website side, scanner as a separate service | Every browser wallet on desktop, and the scanner could later plug into phone wallets as a service | No phone wallets in the prototype | **Chosen** |
| 2. Approach 1 plus a phone fallback (paste a link or use a Telegram bot) | Desktop live, phones by manual check | More build time, and the phone side isn't a real popup | Not chosen |
| 3. Android overlay that reads wallet screens | Some Android wallets | Fragile, needs accessibility permission, nothing on iOS | Not chosen |

Approach 1 was chosen because it delivers the Grammarly-style popup for every browser wallet, which is where the demo happens, and keeps the scanner reusable for a phone version later.

## 11. Architecture overview

| Part | Job |
|---|---|
| Page script | Runs inside each website, wraps the wallet connection (`window.ethereum` and wallets announced through EIP-6963), and holds approval and Permit requests |
| Content script | Passes messages between the page script and the extension |
| Background worker | Sends held requests to the scanner and returns verdicts |
| Popup overlay | Grammarly-style panel drawn over the page, isolated so the site's styling can't break it |
| Scanner service | Decodes the request, runs the lookups, scores the signals, calls the AI, and returns the verdict |

API keys (block explorer, AI provider) live only in the scanner service, never in the extension.

The scanner receives the request being signed, the website domain, and the user's public address. It never receives keys or seed phrases.

## 12. Demo plan

1. Show a plain wallet popup for a Permit next to one for a harmless login, and ask the audience which is dangerous.
2. Visit a fake airdrop site on Sepolia and click Claim. Sign Shield shows red and explains the Permit. Block it and show the balance is untouched.
3. Do a normal approval on a legitimate test site. Sign Shield shows green.
4. Do a normal swap or login. No popup appears, showing it stays out of the way.

Demo assets needed are a mock token with Permit support, a drainer contract, a fake airdrop site, and a legitimate test site, all on Sepolia. A recorded backup video is kept in case of network problems.

## 13. Decisions so far

**Decided by the team**
- Before-signing checks only (not auditing old approvals)
- Confirmed checks are token approvals and Permit signatures
- NFT `setApprovalForAll` counts as a token approval
- All other request types pass through with no popup
- Warn only, the user always chooses Continue or Block
- Rules decide the verdict, AI only explains it
- Works with any wallet, Grammarly-style popup
- Prototype is desktop browser only

- `increaseAllowance` and Permit2 signature transfers are also checked
- Extra signals and point values in section 8
- 3 second speed target
- Transaction simulation left as a stretch goal
- Malaysia and SEA as the pitch focus
- Build time is 2 hours, with 3 people each using their own Claude Code
- Scanner in Python with FastAPI
- OpenAI writes the explanations, with template fallback

## 14. Left open

- Lookalike domain list (the scanner role picks a starting list, see `shared/CONTRACT.md`)

## 15. Later (out of prototype scope)

- Family Guardian alerts to a trusted contact
- Shared on-chain scam registry
- Bahasa Malaysia, Chinese, and Tamil explanations
- Hacked real site detection (spender doesn't match the site's known contracts)
- Transaction simulation for full balance-change previews
- Phone wallet support through the scanner service
