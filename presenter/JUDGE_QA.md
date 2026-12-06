# Judge Q&A

Short spoken answers. Prototype behavior is separated from roadmap items; do not describe roadmap work as shipped.

### Doesn’t MetaMask already do this?

MetaMask shows the request and asks the user to approve it, but the design problem is that raw amounts, addresses, and generic signature labels are hard to understand. Sign Shield adds a pre-wallet explanation and a rule-based risk verdict for supported approvals and Permit signatures.

### What if the AI is wrong?

The AI does not set the verdict; fixed scanner rules do that. The AI receives decoded request details and fired signals, cannot add unsupported facts, and a template explanation is used if the AI call fails or is too slow.

### What data does Sign Shield see, and is it private?

The scanner receives the signing request, the website domain, and the user's public wallet address so it can decode the request and check risk signals. It never receives a seed phrase or private key; API keys stay in the scanner service. The prototype sends request data to its scanner, so I would not describe it as data-free or fully local.

### What about false positives?

Rules can produce false positives, which is why Sign Shield shows the reasons and lets the user choose Block or Continue instead of blocking automatically. The prototype uses agreed signals and score bands; tuning those rules against more real requests is future work.

### Why not build it into a wallet?

The prototype sits between a website and the browser wallet, so it can inspect supported requests from different browser wallets without changing each wallet. That approach is limited to desktop browsers in this prototype.

### How does it work with phone wallets?

Phone wallet support is out of scope for the prototype. Reusing the scanner service for phone wallets is on the roadmap; no phone integration is being demonstrated today.

### How would this make money or scale?

The approved design does not choose a pricing or revenue model, so we are not claiming one today. The scanner is a separate service that could be reused by future clients, but production capacity, operating costs, and a business model still need validation.

### What happens with a brand-new scam site that no blocklist knows?

The verdict is not based only on a blocklist: rules also inspect the request, amount, balance exposure, spender age or verification, and whether the domain imitates a protected site. A new scam can still evade some signals, and failed lookups are marked incomplete rather than treated as proof that the request is safe.
