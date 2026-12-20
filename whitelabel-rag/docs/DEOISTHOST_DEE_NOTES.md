# PocketProRoot — DeoistHost (Dee) Notes

Deo, 2026-12-20. Root concierge name is **DeoistHost**, **Dee** for short. App remains PocketProRoot.

## What Dee is
- Concierge chat is the main IO of PocketProRoot. Home opens Dee's thread.
- The thread is transparent to the user: every step, agent, tool, and result shown plain in the thread — no silent anything.
- Real-time status as a thread timeline, with progress bars between task steps and an overall bar.

## Orchestrator, apps unchanged
- Dee is orchestrator, not monolith. Talk → capability routing → existing PocketPro app answers, attributed by app name.
  - flip/retail → DeoShop · homes → PocketProRE · lottery → PocketProNYGames · media/RSS → PocketProMedia · jobs → PocketProWS · grants → PocketProSBA · documents → PocketProFSA
- Root-side adapters only. **Apps are not changed**; Dee accesses existing apps via API once they are running.
- Discovery: registered concierges → localhost candidate ports → home WiFi LAN (192.168.1.169) only with `ROOT_LAN_DISCOVERY=1` opt-in. Localhost default; LAN exposes to home network, plain.
- Identity-checked `/health` — wrong app refused. App down or no ask endpoint = plain fallback, never faked.

## Comms port
- Dedicated localhost comms port, base **5099**, port-standard +1 walk, identity PocketProRoot/Dee.
- All PocketPro concierges dialogue there: register / heartbeat / thread / step / message / handoff / board.
- Dee tracks thread id, step, agent, status, handoff — step agents visible on the board.

## Forking timeline (how a task flows) — Deo correction 2026-12-20
Left → right, linear, following the main thread.
1. **MAIN is Dee, the Root concierge, always running.** The main line runs continuous left → right and never stops.
2. A task starts by **forking off main** at the point Dee takes the ask.
3. The branch runs **parallel, alongside main** (above/below the main line) — step agents / app concierges, own progress bar. Main keeps moving while branches work.
4. When done, the branch **returns to main as complete** — result attributed in the thread, main progress advances.
5. Main continues left → right past the merge point. Nothing completes silently: fork, branch work, return-to-main all shown.

## Voice
- 🎙 Talk to Dee: browser speech recognition, typed fallback plain, spoken prompts.
- "Start DeoShop" (any app): Dee plans exact Git Bash start, runs only after "confirm start" / tap, status in timeline.
- "Scan document into RAG": camera/file pick, preview, Confirm scan — OCR when available (honest failure otherwise), text/PDF chunks into RAG.

## Admin over D: (safe)
- Allowlist registry of D: projects; edit only inside allowlist. `.env`, system folders, path escape refused.
- Backup snapshot before write, pillars ledger hash before/after chained, undo, confirm before write, git guard on every plan.
- Elevation named actions only (install/service/firewall/ACL) via UAC tap instructions — never silent admin.
- Run: exact allowlist, no shell, output streamed into thread.
- Internet search: free/keyless, honest open-by-hand fallback, results never faked.

## Dojo PM snapshot
- Snapshot of dojo builds in Dee + panel: project, repo, main, branch, tests, Denise, status.

## State
- PR #20 admin + concierge main IO · PR #21 test fix 93 passed · PR #22 orchestrator + voice 107 tests · PR #23 Dee rename, main `a2da8f46`, 108 tests, Denise HAPPY.
- Live proof owed: Git Bash `cd "/d/2024 RESET/dvoid-WhiteLabelRag/whitelabel-rag"`, `git pull origin main`, `./start.sh --build`.

## Chronological icon timeline — Deo 2026-12-20
- Labels sit relative to the Dee thread chronologically: T+0s is Dee (main,
  always running), each fork label shows its T+ offset, ordered left → right.
- Labels are icons: click/tap (or Tab + Enter) an icon for that task's detail
  panel — task, agent, app, status, progress, result, ledger.
- Render is Marvel-styled HUD: Jarvis rings, arc-reactor Dee node, holographic
  glass, LCARS bar, Afrocentric gold/red/teal/purple; labels stay readable,
  reduced-motion respected. Segment progress bars between nodes preserved.

## Deo sketch graph + collapse + scope + discussion — 2026-12-20
- Graph matches Deo's sketch: ROOT main line along the bottom left → right, always running; TASK forks up from Root; TASK splits Step 1 / Step 2 / Step 3 parallel lanes; steps converge COMPLETE; complete returns down to Root main, main continues.
- Responsive collapse: when space is limited, task/steps minimize to a single node icon; tap expands detail; Root main stays visible. Minimize/Expand toggle too.
- Chronological scope zoom: Now / Hour / Day / All; nodes positioned by actual chronological offset on Dee thread; steps outside scope collapse to a node, tap expands scope to All.
- Discussion: Dee can discuss with the user in the thread — questions, options, confirm/redirect — attached to timeline nodes, transparent.
- Google Trends cardinal search: direction, rising queries, region, timeframe in search parameters and timeline detail; trending RSS keyless where available, Explore open-by-hand, never faked. Ranking = relevance + trend boost, factors shown plain per result.
