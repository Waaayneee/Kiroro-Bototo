# Role 1, Extension (paste everything below into Claude Code)

You are building the browser extension part of Sign Shield for a 2 hour hackathon. Three other people are building other parts at the same time in other folders. Work fast, keep it simple, and finish the must-haves before anything else.

## Background

Sign Shield warns crypto users before they sign a dangerous wallet request. Drainer sites trick people into signing token approvals or Permit signatures that hand over their tokens. Wallet popups show raw data, so people can't tell a harmful Permit from a harmless login.

Sign Shield is a Chrome extension that sits on the website side, between the page and the wallet. When a page asks the wallet to sign an approval or Permit, the extension holds the request, sends it to a scanner service, and shows a Grammarly-style popup over the page with a red, amber, or green verdict, a plain explanation, and Block and Continue buttons. Everything else passes straight through with no popup.

Read these files before writing code, in this order.
1. `sign-shield-design.md` (what the product does and why)
2. `shared/CONTRACT.md` (the exact API, request types, and rules you must follow)
3. `TEAM_ROLES.md` (timeline and git rules)

## Decisions already made (don't revisit)

| Decision | Why |
|---|---|
| Chrome extension, Manifest V3, desktop only | Fastest path to a demo that works with any browser wallet |
| Intercept on the page side, not inside a wallet | One extension then covers MetaMask, Rabby, Coinbase Wallet, and others |
| Only approvals and Permits trigger the popup (CONTRACT section 3) | Harmless actions must not annoy users |
| Warn only, user always picks Block or Continue | The tool advises, it never decides for the user |
| Scanner runs at `http://localhost:8000` | Defined in CONTRACT section 2 |
| Plain JavaScript, no build step | Saves setup time in a 2 hour build. Only add a bundler if you truly need one |

## Your task

### Must-have (target 0:10 to 0:50)
1. `extension/manifest.json` for MV3 with a page-world content script at `document_start`, an isolated-world content script, and a background service worker. `host_permissions` must include `http://localhost:8000/*` and pages on `http` and `https`.
2. Page script that wraps the wallet provider's `request` method. It must work whether the wallet injects `window.ethereum` before or after your script runs, and must also wrap providers announced through EIP-6963 (`eip6963:announceProvider`). Don't break the wallet when the request is out of scope.
3. In-scope filter exactly as in CONTRACT section 3. Out of scope requests go straight to the wallet with no delay and no popup.
4. For in-scope requests, build the `POST /scan` body from CONTRACT section 4. `origin` is `location.hostname`. Get `chain_id` and `from` from the provider (`eth_chainId`, `eth_accounts`) or from the request params.
5. Message path page script to isolated content script to background worker. The background worker does the `fetch` to the scanner, because page CSP can block fetches made from the page.
6. Popup overlay drawn in a Shadow DOM so the site's CSS can't break it. States are Checking, Result (green, amber, red), and Couldn't check (CONTRACT section 8). Show the summary, request type, token, amount, spender (shortened), expiry, the signals list, and Block and Continue buttons. Use the sketch in `sign-shield-design.md` section 7.
7. Continue forwards the original request to the wallet unchanged and returns its result to the page. Block rejects with `{ code: 4001, message: "User rejected the request." }`.
8. Mock mode. Copy `shared/fixtures/response_*.json` into `extension/dev-fixtures/`. If a constant `MOCK_SCANNER = true` is set in the background worker, return the red fixture for permits and unlimited approvals and the green fixture otherwise, so you can build before the scanner exists. Default it to `false` before you finish.

### Should-have (if time)
- A tiny test page at `extension/test-page/index.html` with buttons that send each fixture request through `window.ethereum.request`, so you can test without the demo sites
- Small toolbar popup with an on and off switch saved in `chrome.storage.local`
- Clear colours for each verdict and readable text in both light and dark sites

### Nice-to-have (only if everything above works)
- Show `latency_ms` and "AI" or "Template" in small text
- Keyboard shortcut, Escape equals Block

## Files you may create or edit
Only files inside `extension/`.

## Do not touch
- Anything outside `extension/`, including `shared/`, `prompts/`, `scanner/`, `demo/`, root files, and `sign-shield-design.md`. Read them, never edit them.
- Never ask for, read, or store private keys or seed phrases.
- Never `git add .` or `git add -A`. Only `git add extension/`.

## Git
```
git checkout main && git pull origin main
git checkout -b role-extension
# work, then often:
git add extension/
git commit -m "extension: <what changed>"
git push -u origin role-extension
```
Hard stop on new features at 1:15. Push your final work by then.

## How to verify it works
1. Load `extension/` as an unpacked extension in Chrome (`chrome://extensions`, Developer mode, Load unpacked).
2. With MetaMask installed and `MOCK_SCANNER = true`, open the test page and click each fixture button.
   - Approve unlimited and both Permits show the red popup before MetaMask opens.
   - Block makes the page's promise reject with code 4001, and MetaMask never opens.
   - Continue opens MetaMask with the original request.
   - The `personal_sign` login opens MetaMask directly with no popup.
3. With the scanner running (`curl http://localhost:8000/health` returns ok) and `MOCK_SCANNER = false`, repeat step 2 and confirm real verdicts appear.
4. Stop the scanner and confirm the amber "couldn't check" popup appears within 8 seconds.
5. Confirm a normal site (for example a page with no wallet calls) behaves exactly as before.

Write the steps to load and test the extension in `extension/README.md`.

## Report back in this format
```
ROLE 1 EXTENSION REPORT
Branch pushed: yes or no, last commit hash
Must-haves: done or not done for each of items 1 to 8
Should-haves done:
Verification results: steps 1 to 5, pass or fail each
Known bugs or limits:
Anything the scanner, demo assets, or presenter person needs to know:
```
