# Sign Shield extension

Chrome MV3 extension, plain JavaScript, no build step.

| File | Job |
|---|---|
| `manifest.json` | MV3 manifest |
| `inpage.js` | Page-world script at `document_start`. Wraps `request()` on `window.ethereum` (injected before or after it runs), on `window.ethereum.providers`, and on EIP-6963 providers. Holds in-scope requests (CONTRACT section 3). Everything else goes straight to the wallet |
| `content.js` | Isolated-world script. Relays requests to the background worker and draws the popup in a closed Shadow DOM |
| `background.js` | Calls `POST http://localhost:8000/scan` (8 s timeout). `MOCK_SCANNER = true` answers from `dev-fixtures/` instead |
| `popup.html`, `popup.js` | Toolbar on and off switch (`chrome.storage.local.enabled`, default on) |
| `dev-fixtures/` | Copies of `shared/fixtures/` |
| `test-page/` | Buttons that send each fixture request through `window.ethereum.request` |

## Load it

1. Open `chrome://extensions`, turn on Developer mode, click Load unpacked, and pick this `extension/` folder.
2. After any code change, click the reload icon on the Sign Shield card, then refresh the tabs you test in.

## Serve the test page

Content scripts and wallets don't run on `file://`, so serve it over http from the repo root:

```bash
python3 -m http.server 8090 --directory extension
```

Open http://localhost:8090/test-page/

- With MetaMask: switch MetaMask to Sepolia, click Connect wallet first, then the fixture buttons. Typed-data fixtures use chain id 11155111, so MetaMask refuses them on other chains.
- Without a wallet: open http://localhost:8090/test-page/?fake. A fake wallet is injected 300 ms late and also announced through EIP-6963. The log shows `FAKE WALLET received ...` when a request reaches the wallet.

## Verify

1. Load the extension (above).
2. Set `MOCK_SCANNER = true` in `background.js`, reload the extension, open the test page.
   - Approve unlimited, Permit2, and ERC-2612 Permit show the red popup before MetaMask opens.
   - Approve exactly 100 and setApprovalForAll show the green popup (mock mode only returns red or green).
   - Block: the log shows `REJECTED ... code=4001` and MetaMask never opens.
   - Continue: MetaMask opens with the original request. Reject it in MetaMask, since fixture addresses are placeholders.
   - personal_sign login: MetaMask opens directly, no popup.
   - Escape works as Block.
3. Set `MOCK_SCANNER = false`, reload the extension, start the scanner, and check `curl http://localhost:8000/health` returns `{"ok": true}`. Repeat step 2. Real verdicts appear, with "AI explanation" or "Template explanation" and the latency in small text.
4. Stop the scanner and click a fixture. The grey Checking popup appears, then the amber "couldn't check" popup (scanner unreachable at once, or after 8 s if the scanner hangs).
5. Open any normal site with no wallet calls. Nothing changes. Turning the toolbar switch off makes in-scope requests go straight to the wallet.

## Notes for the team

- Scanner: `origin` is `location.hostname` (no port). `chain_id` is a number from the wallet's `eth_chainId`, falling back to the tx `chainId` or typed-data `domain.chainId`, and may be `null`. `from` is the tx `from`, typed-data `params[0]`, or `eth_accounts[0]`, and may be `null`. `params` is sent exactly as the page passed it (typed data may be a string or an object). Any non-200 reply, invalid JSON, or an in-scope reply without a green, amber, or red verdict shows the amber "couldn't check" popup. `in_scope: false` closes the popup and passes the request through.
- Demo sites must call `window.ethereum.request(...)` or an EIP-6963 provider's `request(...)`. ethers v6 `BrowserProvider` and viem do this.
- The amber "couldn't check" popup is the only amber state the extension makes itself. Amber from the scanner uses the scanner's summary.

## Known limits

- Only `request()` is wrapped. The legacy `send` and `sendAsync` methods are not, so a site that uses them skips the check.
- The page script runs in the site's own JS world, so a site written to dodge Sign Shield can get around it, for example by calling the wallet's prototype `request`. That is fine against today's drainer kits, but it is not a hard security boundary.
- One popup at a time. Extra in-scope requests wait in a queue.
- After reloading the extension, refresh open tabs. Old tabs show "couldn't check" with "Extension context invalidated".
