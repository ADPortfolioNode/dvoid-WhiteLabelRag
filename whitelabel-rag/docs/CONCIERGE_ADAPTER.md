# PocketPro concierge adapter contract — DeoistHost (Dee) — optimum architecture

DeoistHost (Dee), the PocketProRoot concierge, is the orchestrator. Each PocketPro app keeps its own concierge
and answers for its own capability; Root routes, tracks the thread
timeline with progress between steps, and attributes every answer to
the app that gave it. No app speaks in another app's name.

```
Deo ── talk ──▶ DeoistHost (Dee) (main IO, timeline + progress bars)
                  │  comms registry :5099 (+1 standard, localhost)
                  ├─▶ DeoShop concierge      flip / products / buyers
                  ├─▶ PocketProRE concierge  homes / real estate
                  ├─▶ PocketProNYGames       lottery / picks
                  ├─▶ PocketProMedia         media / rss / video
                  ├─▶ PocketProWS            jobs / recruiter
                  ├─▶ PocketProSBA           grants
                  └─▶ PocketProFSA           documents
Root itself: snapshot, allowlist files (read/list/add/edit),
allowlisted run, free/keyless internet search (honest fallback).
```

## Root-side only (Deo clarification 2026-12-20)
Do not change the apps. Root customizes its own adapters against
existing app APIs once they are running. Discovery: registered
base_url, then localhost candidate ports, then home WiFi LAN
192.168.1.169 only with ROOT_LAN_DISCOVERY=1. Security plain:
localhost is the default; LAN opt-in exposes discovery to the home
WiFi network, so it stays off unless Deo turns it on. Identity
(/health app name) decides — a port alone never proves the app.
If a running app's existing API has no concierge ask endpoint,
Root says so plainly and points to that app's screen.

## Adapter shape (when an app already exposes it)
- `GET /health` → `{status: "ok", app: "<AppName>"}` — identity check;
  Root refuses a port answering as a different app.
- `GET /api/concierge/capabilities` → `{app, capabilities: [...]}`
- `POST /api/concierge/ask {text, thread_id}` →
  `{app, reply, steps: [{agent, action, status, progress, detail}]}`
- `POST /api/concierge/task {text, thread_id}` → same shape.
- On startup register with Root comms:
  `POST http://127.0.0.1:5099/register`
  `{name, app, port, base_url, capabilities}` then heartbeat.
  (In-app mirror: `/api/concierge/register` on Root's main port.)

Reference adapter: PocketProRoot itself
(`app/services/concierge_orchestrator.py` + routes). Copy its shape;
`scripts/concierge_adapter_reference.py` is a minimal stdlib example.

## Routing rules
Capability keywords route (flip→DeoShop, homes→RE, lottery→NYGames,
rss/media→Media, jobs→WS, grants→SBA, documents→FSA), or explicit
`ask DeoShop: ...`. App down / unregistered / wrong identity →
plain fallback naming the start command. Never a faked answer.

## Timeline
Every task: steps with agent + action + status + progress 0–100,
progress bar between steps in the thread, overall bar on top.
Live: `GET /api/concierge/task/<id>/events` (SSE), poll fallback
`GET /api/concierge/task/<id>`. Step agents tracked on comms board.

## Safety (unchanged)
Files: allowlist projects only, backup + ledger + undo, confirm
before write, `.env`/system refused. Run: exact allowlist
(`git status --short`, `git log --oneline -5`,
`git branch --show-current`, `git diff --stat`), no shell, output
streamed into the thread. Elevation: UAC tap only, never silent.
Internet search: free/keyless, failure plain with open-by-hand link.

## Voice (Deo 2026-12-20)
Browser speech recognition where available, typed fallback plain,
spoken prompts via speech synthesis. "Start DeoShop" plans the exact
allowlisted start (`bash start.sh --build` in its allowlist folder,
Git Bash) and runs only after "confirm start" / Confirm start tap;
status steps in the timeline. "Scan document into RAG" prompts
camera (`capture=environment`) or file pick, preview, then Confirm
scan into RAG: images OCR (pytesseract when installed, honest plain
failure otherwise), text/PDF via DocumentProcessor, chunks stored in
RAG with source metadata. Nothing starts or ingests without confirm.
