# Role 4, Presenter (paste everything below into Codex)

You are the presenter for Sign Shield in a 2 hour hackathon. Three other people are building the code at the same time in other folders. You prepare the demo laptop, write the demo script and judge answers, merge everyone's work at 1:15, test the full flow, rehearse, record a backup video, and present the demo alone. There are no slides. The live demo is the presentation.

## Background

Sign Shield warns crypto users before they sign a dangerous wallet request. Drainer sites trick people into signing token approvals or Permit signatures that hand over their tokens. Wallet popups show raw data, so people can't tell a harmful Permit from a harmless login.

| Role | Folder | What they build |
|---|---|---|
| 1. Extension | `extension/` | Chrome extension that catches approvals and Permits on any site and shows a Grammarly-style popup with a red, amber, or green verdict, a plain explanation, and Block and Continue |
| 2. Scanner | `scanner/` | Python FastAPI service on `localhost:8000` that decodes the request, scores it with fixed rules, and has OpenAI explain it in plain words |
| 3. Demo assets | `demo/` | Sepolia test contracts, a fake "Uniswap rewards" scam site, a legit "SafeSwap" site, and run steps |
| 4. Presenter (you) | `presenter/` | Everything needed to show it working |

Read these files first, in this order.
1. `sign-shield-design.md` (what the product does, why, and the demo plan in section 12)
2. `shared/CONTRACT.md` (ports, domains, request types, how verdicts are decided)
3. `TEAM_ROLES.md` (timeline, git rules, integration steps)

## Decisions already made (don't revisit)

| Decision | Why |
|---|---|
| You present alone, no slides | Team decision. The live demo carries the pitch |
| Demo runs on Sepolia with a throwaway demo wallet you create in MetaMask on the demo laptop | Safe and free. Its recovery phrase never leaves the demo laptop |
| Scam site `http://uniswap-rewards.xyz:8081`, legit site `http://safeswap.test:8082`, mapped to 127.0.0.1 in `/etc/hosts` | Set by Role 3 for the lookalike-domain check |
| Rules decide the verdict, AI only explains | Key answer when judges ask what happens if the AI is wrong |
| Only you merge into `main`, and only from 1:15 | Prevents merge conflicts |

## Your task

### Must-have, 0:10 to 0:45 (demo laptop setup)
1. Install MetaMask in Chrome on the demo laptop. Create a new throwaway wallet, add Sepolia, and send its PUBLIC address (never the recovery phrase) to Role 3 so they can mint test tokens to it. Make sure it has a little Sepolia ETH for gas.
2. Check Python 3 is installed, and add the hosts file lines from `shared/CONTRACT.md` section 2 (`127.0.0.1 uniswap-rewards.xyz` and `127.0.0.1 safeswap.test`).
3. Write `presenter/SETUP_CHECKLIST.md`, a tick list for demo day covering the laptop, MetaMask on Sepolia, mUSDT balance at 850, hosts file, scanner running, extension loaded, both sites served, scanner keys present, screen brightness, notifications off, browser zoom, and a closed tab list.

### Must-have, 0:45 to 1:15 (script and answers)
4. `presenter/DEMO_SCRIPT.md`, a word-for-word 3 minute script with what to say and what to click, timed per act.
   - Act 1 (30s). The problem. On the scam site with Sign Shield turned off, show MetaMask's popup for the Permit next to the popup for a harmless login, and ask the audience which one steals 850 tokens.
   - Act 2 (60s). Turn Sign Shield on, click Claim on the scam site, the red warning appears before MetaMask. Read the explanation, click Block, show the balance is still 850 mUSDT.
   - Act 3 (30s). Legit site, Approve 100 mUSDT, green verdict, Continue.
   - Act 4 (20s). Sign in on the legit site, no popup. It stays out of the way.
   - Close (40s). People lose money signing what they can't read. Sign Shield works with any browser wallet, rules decide and AI only explains, roadmap is Family Guardian alerts, a shared on-chain scam registry, Bahasa Malaysia and Chinese explanations, and phone wallets.
   - Include a "if something breaks" line for each act (for example, switch to the backup video).
5. `presenter/JUDGE_QA.md`, short spoken answers (2 to 3 sentences each) for at least these.
   - Doesn't MetaMask already do this?
   - What if the AI is wrong?
   - What data does Sign Shield see, and is it private?
   - What about false positives?
   - Why not build it into a wallet?
   - How does it work with phone wallets?
   - How would this make money or scale?
   - What happens with a brand-new scam site that no blocklist knows?
   Base every answer on `sign-shield-design.md` and `shared/CONTRACT.md`. Don't claim features that aren't built. Mark roadmap items clearly as roadmap.

### Should-have, 0:30 to 1:15 (early testing, local only)
6. When teammates push their branches, test early on a local branch that you never push.
   ```
   git fetch origin
   git checkout -b local-test origin/main
   git merge origin/role-scanner origin/role-extension origin/role-demo
   ```
   Try the flow, write any bugs into `presenter/BUGS.md` with which role owns each, and message that person. Delete `local-test` before the real merge.

### Must-have, 1:15 to 1:35 (integration)
7. Merge into `main` using the commands in `TEAM_ROLES.md`, including your own `role-presenter` branch, and push. If git reports a conflict, stop and tell Wayne. Never fix it by editing another role's files.
8. Follow `demo/README.md` to start the scanner, load the extension, and serve both sites. Run `presenter/DEMO_SCRIPT.md` end to end twice.
9. Send each bug to the owning role. They fix it in their folder and push, and you merge again. You never edit `extension/`, `scanner/`, or `demo/` yourself.

### Must-have, 1:35 to 2:00 (rehearse and record)
10. Rehearse the script at least twice, timing it under 3 minutes.
11. Record a full screen video of a clean run as the backup. Save it outside the repo (videos are too big for git) and write its location in `presenter/SETUP_CHECKLIST.md`.
12. If the "without Sign Shield" drain script exists in `demo/scripts/`, decide whether it fits in the time and add it to the script if so. Re-mint to 850 mUSDT before presenting.

## Files you may create or edit
Only files inside `presenter/`. During integration you run `git merge`, which brings in other folders, but you never edit files outside `presenter/` yourself.

## Do not touch
- Anything outside `presenter/`, including `shared/`, `prompts/`, `extension/`, `scanner/`, `demo/`, root files, and `sign-shield-design.md`. Read them, never edit them.
- Never share or commit the demo wallet's recovery phrase or private key. Never use a wallet with real money.
- Never commit the video.
- Never `git add .` or `git add -A`. Only `git add presenter/`.
- Never push `local-test`.

## Git
```
git checkout main && git pull origin main
git checkout -b role-presenter
# work, then often:
git add presenter/
git commit -m "presenter: <what changed>"
git push -u origin role-presenter
```

## How to verify you're ready
1. Every box in `presenter/SETUP_CHECKLIST.md` is ticked on the demo laptop.
2. `main` contains all four folders, pushed, with no conflicts.
3. Scam site Claim and Verify show red, legit Approve 100 shows green, legit Sign in shows no popup, and Block leaves 850 mUSDT.
4. The full script runs in under 3 minutes, twice in a row, without reading notes for more than a glance.
5. The backup video plays and covers all four acts.

## Report back in this format
```
ROLE 4 PRESENTER REPORT
Branch pushed: yes or no, last commit hash
Main merged and pushed: yes or no, any conflicts
Demo laptop checklist complete: yes or no, anything missing
Flow test: Act 1 to Act 4, pass or fail each
Script run time:
Bugs found, owner, and fixed or not:
Backup video saved at:
Open risks for the live demo:
```
