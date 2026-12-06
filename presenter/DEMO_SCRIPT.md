# Sign Shield live demo script (3 minutes)

Target runtime: 3:00. Keep the two sites, wallet, and extension controls ready before starting the timer. The spoken lines are in quotes; bracketed lines are actions and timing cues.

## Act 1 — The problem (0:00–0:30)

**Say:** “Here are two wallet requests. One is a Permit that could let a spender take 850 mUSDT. The other is a harmless sign-in. MetaMask presents both as data most people cannot judge. Which one would you sign?”

**Click:** With Sign Shield off, trigger the scam site's Permit so its MetaMask request is visible. Show the harmless login request alongside it if the demo build supports a prepared side-by-side comparison; otherwise show the two wallet requests in quick succession. Do not approve either request.

**If something breaks:** “The wallet prompt is not opening, so I’ll use the recorded backup for this comparison.” Switch to the backup video.

## Act 2 — Block the drain (0:30–1:30)

**Say:** “Now Sign Shield checks the request before it reaches the wallet. I’m turning it on and pressing Claim.”

**Click:** Enable Sign Shield, return to the scam site, and click **Claim**. Wait for the red verdict to appear before MetaMask.

**Say:** “This warning explains what the Permit allows and why it is risky. I’ll block it. The site gets a normal user-rejected response, and the wallet balance stays at 850 mUSDT.”

**Click:** Read the explanation, click **Block**, then show the wallet or site balance at 850 mUSDT. Do not click Continue on the scam request.

**If something breaks:** “If the scanner or warning is unavailable, Sign Shield fails to an amber ‘couldn’t check’ choice; I’ll block and use the recorded clean run.” Switch to the backup video if the warning or balance check cannot be shown.

## Act 3 — Allow a normal approval (1:30–2:00)

**Say:** “A legitimate, limited approval should look different. On SafeSwap I’m approving 100 mUSDT. Sign Shield shows green, and I choose whether to continue.”

**Click:** Open SafeSwap, click **Approve 100 mUSDT**, show the green verdict, and click **Continue**. Complete the MetaMask testnet confirmation only if the live flow requires it.

**If something breaks:** “The safe approval is not reaching a green verdict, so I’ll show the verified backup recording rather than ask you to trust an unverified result.” Switch to the backup video.

## Act 4 — Stay out of the way (2:00–2:20)

**Say:** “A normal sign-in is outside the approval and Permit checks, so Sign Shield stays out of the way.”

**Click:** On SafeSwap, click **Sign in** and show that no Sign Shield popup appears. Do not approve an unexpected transaction or Permit.

**If something breaks:** “If sign-in triggers a Sign Shield warning, that is a bug; I’ll show the backup run and log it for the extension owner.” Switch to the backup video.

## Close (2:20–3:00)

**Say:** “People lose money when they sign something they cannot read. Sign Shield checks approvals and Permit signatures before the wallet prompt; fixed rules decide the verdict, and AI only puts the decoded facts into plain language. The user always chooses Block or Continue. Our roadmap includes Family Guardian alerts, a shared on-chain scam registry, Bahasa Malaysia and Chinese explanations, and phone wallets. Today’s prototype is a desktop browser demo. Thank you.”

**If something breaks:** “If the live demo has failed, the backup video shows the full flow; the product claims I’ve made are limited to what that recording demonstrates.” Start or resume the backup video and finish the close.
