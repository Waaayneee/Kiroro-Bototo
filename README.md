# Wallie

**Wallie warns you before you sign away your crypto.**

Wallie is a Chrome extension that pops up over a website, like Grammarly, at the moment the site asks your wallet to sign a token approval or a Permit.
It works out what the request would really allow and gives a red, amber or green verdict in plain words. Then you choose **Block** or **Continue**.
It works with any browser wallet (MetaMask, Rabby, Coinbase Wallet and others) without changing the wallet.

Built for the CSC x Kiro 26 hackathon. Theme: a tool that helps someone spot, understand, or respond to a security risk.

## The problem

Most drainer theft needs no hacking: the victim is tricked into signing a request they can't read.
Wallet popups show raw numbers and addresses, so a Permit that hands over every token looks almost the same as a harmless login.
Scam Sniffer's 2025 report found Permit and Permit2 signatures were the leading signature-phishing method.

## How it works

| Part | Folder | Job |
|---|---|---|
| Extension | `extension/` | Wraps the page's wallet (`window.ethereum` and EIP-6963 providers), holds approvals and Permits, and shows the Wallie popup. Everything else passes straight through |
| Scanner | `scanner/` | Python FastAPI service on `localhost:8000`. Decodes the request, checks the spender, balance and website, scores fixed rules, and has AI write one or two plain sentences (with a template fallback) |
| Demo | `demo/` | Test token, Drainer contract, a fake "Uniswap Rewards" scam site and a legit "SafeSwap" site, on a local copy of Sepolia |
| Presenter | `presenter/` | Demo script, judge Q&A and setup checklist |

The verdict comes from rules: unlimited amount, share of your balance exposed, new or unverified spender, lookalike domain, plain-wallet spender, long expiry, and known trusted spenders.
AI only explains the result. Wallie never blocks on its own, never touches seed phrases or keys, and missing data never produces green.

Full design: [`wallie-design.md`](wallie-design.md). Interfaces between parts: [`shared/CONTRACT.md`](shared/CONTRACT.md).

## Run the demo

Follow [`demo/README.md`](demo/README.md). In short:

1. Add `127.0.0.1 uniswap-rewards.xyz` and `127.0.0.1 safeswap.test` to your hosts file.
2. Start the chain and deploy, with no keys or faucet:
   ```
   bash demo/scripts/local-chain.sh
   bash demo/scripts/deploy.sh
   ```
   Run the first command in its own terminal and keep it open.
3. Serve the sites:
   ```
   python3 -m http.server 8081 --bind 127.0.0.1 --directory demo/scam-site
   python3 -m http.server 8082 --bind 127.0.0.1 --directory demo/legit-site
   ```
4. Start the scanner ([`scanner/README.md`](scanner/README.md)) with `SEPOLIA_RPC_URL=http://127.0.0.1:8545` in `scanner/.env`.
5. Load `extension/` unpacked in Chrome ([`extension/README.md`](extension/README.md)), and set up MetaMask (`demo/README.md` step 6).
6. Open `http://uniswap-rewards.xyz:8081` and click **Claim airdrop**. Wallie shows **red**; click **Block**.

Then follow [`presenter/DEMO_SCRIPT.md`](presenter/DEMO_SCRIPT.md).

## Tests

```
cd scanner && python -m pytest -q         # 45 tests, no keys or internet needed
cd demo/contracts && npm install && forge test   # 6 tests
```

## Roadmap

Phone wallets via the scanner service, trusted-contact alerts, Bahasa Malaysia, Chinese and Tamil explanations, a shared scam registry, and transaction simulation.
