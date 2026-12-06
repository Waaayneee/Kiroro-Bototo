# Sign Shield team roles (2 hour build)

Four people build in parallel. Three use Claude Code, one uses Codex. Each role owns one folder and never edits outside it, so merging is conflict-free.

| Role | Tool | Folder | Builds |
|---|---|---|---|
| 1. Extension | Claude Code | `extension/` | Chrome extension that catches approval and Permit requests and shows the Grammarly-style popup |
| 2. Scanner | Claude Code | `scanner/` | Python FastAPI service that decodes, scores, and explains requests |
| 3. Demo assets | Claude Code | `demo/` | Sepolia contracts, `deployments.json`, scam site, legit site, run steps |
| 4. Presenter | Codex | `presenter/` | Demo laptop setup, demo script, judge Q&A, final merge, testing, rehearsal, backup video. Presents the demo alone |

Read these first, in this order: `sign-shield-design.md`, `shared/CONTRACT.md`, then your prompt in `prompts/`.

---

## Before anyone starts (Wayne, about 10 minutes)

- [ ] Commit and push `shared/`, `prompts/`, `.gitignore`, `TEAM_ROLES.md`, and `sign-shield-design.md` to `main`
- [ ] Send each teammate their prompt file from `prompts/`
- [ ] Get Sepolia ETH from a faucet for two throwaway, testnet-only wallets (do this first, faucets can be slow)
  - A deployer wallet for Role 3, used only to deploy contracts
  - A demo wallet that Role 4 creates in MetaMask on the demo laptop. Role 4 sends only its public address to Role 3, who mints the test tokens to it. Its recovery phrase never leaves the demo laptop
- [ ] Share keys privately (never in git). OpenAI API key and Etherscan API key to Role 2. Sepolia RPC URL to Roles 2 and 3. The deployer wallet's private key to Role 3 only

## Timeline

| Time | Roles 1, 2, 3 | Role 4 |
|---|---|---|
| 0:00 to 0:10 | Pull `main`, create your branch, read the docs | Same, plus start setting up the demo laptop |
| 0:10 to 1:15 | Build must-haves, then should-haves. Push your branch often | Write the script and Q&A, finish laptop setup, test early builds on a local branch that is never pushed |
| 1:15 | Hard stop on new features. Push your branch | Merge all branches into `main` |
| 1:15 to 1:35 | Stay on call. Fix bugs Role 4 reports, only in your own folder, and push | Run the full flow, report bugs to the owning role, re-merge fixes |
| 1:35 to 2:00 | Done | Rehearse and record the backup video |

If you're behind at 0:50, drop your nice-to-haves and should-haves and make sure your must-haves work.

## Git rules (this is what prevents merge conflicts)

1. Branch names are `role-extension`, `role-scanner`, `role-demo`, `role-presenter`.
2. Only stage files inside your own folder. Use `git add extension/` (or `scanner/`, `demo/`, `presenter/`), never `git add .` or `git add -A`.
3. Never edit `shared/`, `prompts/`, root files, or another role's folder. Reading them is fine.
4. Never merge another role's branch into your own branch. If you need the latest `main`, use `git pull origin main`.
5. Only Role 4 merges into `main`, and only from 1:15.
6. If `shared/CONTRACT.md` looks wrong, message Wayne. Don't edit it.
7. Copy what you need from `shared/fixtures/` into your own folder if you want to change it.

Because every branch only touches its own folder, Role 4 can merge the four branches into `main` in any order with no conflicts.

## Integration (Role 4, at 1:15)

```
git fetch origin
git checkout main
git pull origin main
git merge origin/role-scanner
git merge origin/role-extension
git merge origin/role-demo
git merge origin/role-presenter
git push origin main
```

Then follow `demo/README.md` to start everything, and `presenter/DEMO_SCRIPT.md` to run the demo.
