# PocketProRoot design pillars

Industry-standard agentic + structural design patterns, mapped where they apply across Root / Dee / timeline (Deo 2026-12-22). Concierge brain, server body, frontend face, API nerves; information is food consumed and digested, actions are then taken, concierge infers RAG-like blending for accuracy. Registry: `app/services/design_pillars.py` · API: `GET /api/concierge/pillars` · Ask Dee: pillars. Timeline steps carry their pillar tags.

## Orchestrator-Workers (agentic)
- Where: Dee (concierge_orchestrator.Orchestrator) forks a task and clones a step-specific assistant per step; PocketPro concierges are the workers.
- Timeline: TASK forks up from ROOT main; each clone is a lane node with populated checklist; COMPLETE returns to main.
- Guardrail: Clone resources reclaim only at checklist 100%; blocked clone stays active, never silently dropped.

## Routing (agentic)
- Where: CAPABILITY_ROUTES capability routing to DeoShop / PocketProRE / NYGames / Media / WS / SBA / FSA.
- Timeline: Route step node names the app chosen and why, before the app answers.
- Guardrail: Identity-checked /health before trusting a port; wrong identity = plain fallback, never a faked answer in that app's name.

## Prompt Chaining / Workflow Decomposition (agentic)
- Where: Every ask decomposes heard -> route/search/file -> step clones -> inference -> finish, each step feeding the next.
- Timeline: Sequential step nodes with progress bars between actions on the main thread.
- Guardrail: A step checks its box only with evidence; chain stops plainly on a blocked step instead of inventing the rest.

## Parallelization (sectioning + voting) (agentic)
- Where: Step 1/2/3 lanes run alongside main; Resource Search checks sources in parallel and relevance-ranks them (voting by evidence).
- Timeline: Parallel lanes above ROOT main, converging at COMPLETE.
- Guardrail: Counts are dynamic from real sources; partial matches never upgraded to a direction or answer they do not support.

## Evaluator-Optimizer / Reflection (agentic)
- Where: Checklist litmus + Denise gate evaluate every build; Dee's inference reflects over evidence before answering.
- Timeline: Node detail shows checklist percent and inference; under 100% is visibly not complete.
- Guardrail: Denise flag = unchecked box, never a comment; nothing merges red or under 100%.

## Planning (plan-then-execute) (agentic)
- Where: File add/edit/delete, fill-from-search, start-app and scan all show plan + preview first.
- Timeline: Plan node sits on the fork before any action node runs.
- Guardrail: Confirm before any change; no confirm = nothing touched, plainly stated.

## Tool Use / Function Calling (agentic)
- Where: API nerves: Dee interfaces with the app through endpoints (ask, search, files, run allowlist, start, scan).
- Timeline: Each tool call is a step node naming agent, action, status, progress.
- Guardrail: Run is an exact allowlist, no shell; typed, voice and tap run the same handlers.

## Memory (short + long term) (agentic)
- Where: Thread conversation, persistent Dee memory store, local-only profile (birthday/blood type last init step), init D: scan catalog.
- Timeline: Chronological T+ labels relative to the Dee thread; discussion stays attached to its node.
- Guardrail: Profile/memory stay local in the app; nothing moves or deletes without approval.

## Retrieval-Augmented Generation (RAG grounding) (agentic)
- Where: Basic RAG is a function Dee adds; Resource Search + Follow parse/search/infer over cited evidence.
- Timeline: Search node shows sources checked/found/relevant and the cited summary.
- Guardrail: Inference first, never "I don't know" opening; RAG/self first; local miss, Dee asks — internet only when Deo asks/confirms; honest none named, Google open-by-hand never scraped or faked.

## Human-in-the-Loop (agentic)
- Where: Confirm gates on writes/start/scan, UAC-only elevation, exact-text approval before anything leaves the building.
- Timeline: Awaiting-confirm node pauses the fork; main thread keeps running.
- Guardrail: A timed-out or declined approval stops the write; nothing pushed, sent or changed on silence.

## Guardrails / Least Privilege (reliability)
- Where: D: allowlist only; Windows system, non-D: drives, .env, folder-delete and path escapes refused.
- Timeline: Refusal is a visible blocked node naming what was refused and why.
- Guardrail: Refused = nothing touched; the refusal itself is reported, never hidden.

## Observability / Tracing (reliability)
- Where: Timeline + SSE step events + pillars ledger hash chain on every file change; truthful stats.
- Timeline: The timeline IS the trace: every agent, tool call and progress change lights up.
- Guardrail: Stats are measured or labelled unknown; no bogus 0%/100%, no hidden actions.

## State Machine (task/clone lifecycle) (structural)
- Where: Task running -> done/blocked/awaiting-confirm; clone spawned -> active -> reclaimed at 100%.
- Timeline: Node state colors and progress bars render the current state only.
- Guardrail: Illegal transitions refused: no reclaim before confirmed completion, no advance of a reclaimed clone.

## Event-Driven / Observer (pub-sub) (structural)
- Where: SSE task events stream step/progress/done; comms board heartbeats register concierges.
- Timeline: Nodes light up as events arrive; poll fallback reads the same task state.
- Guardrail: Events carry the same always_infers + inference payload; a missed event never fakes completion.

## Adapter (structural)
- Where: Root-side adapters only: existing PocketPro apps unchanged behind /health + capabilities + ask contract.
- Timeline: App lane shows the adapter boundary; the app's own steps nest under it.
- Guardrail: No branding or behavior ported into other apps; adapter failure is plain, in Root's name only.

## Facade (chat as main IO) (structural)
- Where: Chat is all pages, the face of the app; concierge adds the function behind one conversation.
- Timeline: Dee main lane is always visible; functions fork from chat, never replace it.
- Guardrail: A page answering without Dee (classic Basic RAG dead end) is a regression.

## Strategy + Chain of Responsibility (structural)
- Where: LLM chain Gemini -> Groq -> Ollama, attributed; inference fallback retrieved-text -> honest none/no-key.
- Timeline: Answer node names the rung that answered, or plainly that none did.
- Guardrail: Placeholder keys rejected; configured-but-failed named differently from no-key.

## Command + Memento (undo) (structural)
- Where: Add/edit/delete/fill are commands with backup snapshot + ledger chain + undo.
- Timeline: Write node carries backup id; undo is its own node returning the file.
- Guardrail: Backup before write, every time; undo restores the snapshot, never a guess.

## Composite (task > steps > clones) (structural)
- Where: Task contains steps, steps contain clones with checklists; completed steps rearrange to present the finished task.
- Timeline: Fork graph collapses to a single node when space is limited; tap expands, ROOT stays visible.
- Guardrail: Collapse never hides a blocked or under-100% child; scope Now/Hour/Day/All is chronological.

## Circuit Breaker / Timeout (never silence) (reliability)
- Where: Pending indicator, 90s abort, catch renders a friendly Dee reply; backend always returns JSON, never 500 HTML.
- Timeline: Snag node names the failure; inference still renders with the next step.
- Guardrail: Silence is the bug: every path answers, even blocked/no-key/error.

## Separation of Concerns (brain/body/face/nerves) (structural)
- Where: Concierge brain, server body, frontend face, API nerves; information consumed and digested, then action + inference.
- Timeline: Face speaks, nerves carry, body acts, brain infers — each visible as its own node kind.
- Guardrail: Zero-role or silent concierge, or a page bypassing the brain, blocks HAPPY/merge.

## ADD-proof (ease)
- Where: Build philosophy in every workflow/page/reply, never a separate card: one obvious next step embedded in Dee's chat, where-am-I/resume, park a thought, completed collapsed, secondary tools collapsed. Less is more; form follows function.
- Timeline: Reply carries exactly one next step; awaiting-confirm resumes on confirm/yes by type, voice or tap.
- Guardrail: Keep workflows simple to increase completion of goal; judged by goal completion (completed/started, dynamic). A separate ADD card, wall of choices, or dead control is a regression.
