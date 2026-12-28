"""Industry-standard agentic + structural design-pattern pillars.

Deo 2026-12-22: add the pillars where they apply across everything
Root / Dee / timeline. This registry is the single map: each pillar
names the standard pattern, where it lives in PocketProRoot, what it
shows on Dee's timeline, and the guardrail that keeps it honest.
Concierge = brain, server = body, frontend = face, API = nerves;
information is food consumed and digested, actions are then taken,
and the concierge infers in RAG-like operation blending information
for accuracy. A pillar with no real home here is not listed.
"""

# family: agentic | structural | reliability | ease
PILLARS = [
    {"id": "orchestrator-workers", "name": "Orchestrator-Workers",
     "family": "agentic",
     "where": "Dee (concierge_orchestrator.Orchestrator) forks a task and clones a step-specific assistant per step; PocketPro concierges are the workers.",
     "timeline": "TASK forks up from ROOT main; each clone is a lane node with populated checklist; COMPLETE returns to main.",
     "guardrail": "Clone resources reclaim only at checklist 100%; blocked clone stays active, never silently dropped."},
    {"id": "routing", "name": "Routing",
     "family": "agentic",
     "where": "CAPABILITY_ROUTES capability routing to DeoShop / PocketProRE / NYGames / Media / WS / SBA / FSA.",
     "timeline": "Route step node names the app chosen and why, before the app answers.",
     "guardrail": "Identity-checked /health before trusting a port; wrong identity = plain fallback, never a faked answer in that app's name."},
    {"id": "prompt-chaining", "name": "Prompt Chaining / Workflow Decomposition",
     "family": "agentic",
     "where": "Every ask decomposes heard -> route/search/file -> step clones -> inference -> finish, each step feeding the next.",
     "timeline": "Sequential step nodes with progress bars between actions on the main thread.",
     "guardrail": "A step checks its box only with evidence; chain stops plainly on a blocked step instead of inventing the rest."},
    {"id": "parallelization", "name": "Parallelization (sectioning + voting)",
     "family": "agentic",
     "where": "Step 1/2/3 lanes run alongside main; Resource Search checks sources in parallel and relevance-ranks them (voting by evidence).",
     "timeline": "Parallel lanes above ROOT main, converging at COMPLETE.",
     "guardrail": "Counts are dynamic from real sources; partial matches never upgraded to a direction or answer they do not support."},
    {"id": "evaluator-optimizer", "name": "Evaluator-Optimizer / Reflection",
     "family": "agentic",
     "where": "Checklist litmus + Denise gate evaluate every build; Dee's inference reflects over evidence before answering.",
     "timeline": "Node detail shows checklist percent and inference; under 100% is visibly not complete.",
     "guardrail": "Denise flag = unchecked box, never a comment; nothing merges red or under 100%."},
    {"id": "planning", "name": "Planning (plan-then-execute)",
     "family": "agentic",
     "where": "File add/edit/delete, fill-from-search, start-app and scan all show plan + preview first.",
     "timeline": "Plan node sits on the fork before any action node runs.",
     "guardrail": "Confirm before any change; no confirm = nothing touched, plainly stated."},
    {"id": "tool-use", "name": "Tool Use / Function Calling",
     "family": "agentic",
     "where": "API nerves: Dee interfaces with the app through endpoints (ask, search, files, run allowlist, start, scan).",
     "timeline": "Each tool call is a step node naming agent, action, status, progress.",
     "guardrail": "Run is an exact allowlist, no shell; typed, voice and tap run the same handlers."},
    {"id": "memory", "name": "Memory (short + long term)",
     "family": "agentic",
     "where": "Thread conversation, persistent Dee memory store, local-only profile (birthday/blood type last init step), init D: scan catalog.",
     "timeline": "Chronological T+ labels relative to the Dee thread; discussion stays attached to its node.",
     "guardrail": "Profile/memory stay local in the app; nothing moves or deletes without approval."},
    {"id": "rag-grounding", "name": "Retrieval-Augmented Generation (RAG grounding)",
     "family": "agentic",
     "where": "Basic RAG is a function Dee adds; Resource Search + Follow parse/search/infer over cited evidence.",
     "timeline": "Search node shows sources checked/found/relevant and the cited summary.",
     "guardrail": "Inference first, never an I-dont-know opening; RAG/self first; local miss, Dee asks — internet only when Deo asks/confirms; honest none named, Google open-by-hand never scraped or faked."},
    {"id": "human-in-the-loop", "name": "Human-in-the-Loop",
     "family": "agentic",
     "where": "Confirm gates on writes/start/scan, UAC-only elevation, exact-text approval before anything leaves the building.",
     "timeline": "Awaiting-confirm node pauses the fork; main thread keeps running.",
     "guardrail": "A timed-out or declined approval stops the write; nothing pushed, sent or changed on silence."},
    {"id": "guardrails", "name": "Guardrails / Least Privilege",
     "family": "reliability",
     "where": "D: allowlist only; Windows system, non-D: drives, .env, folder-delete and path escapes refused.",
     "timeline": "Refusal is a visible blocked node naming what was refused and why.",
     "guardrail": "Refused = nothing touched; the refusal itself is reported, never hidden."},
    {"id": "observability", "name": "Observability / Tracing",
     "family": "reliability",
     "where": "Timeline + SSE step events + pillars ledger hash chain on every file change; truthful stats.",
     "timeline": "The timeline IS the trace: every agent, tool call and progress change lights up.",
     "guardrail": "Stats are measured or labelled unknown; no bogus 0%/100%, no hidden actions."},
    {"id": "state-machine", "name": "State Machine (task/clone lifecycle)",
     "family": "structural",
     "where": "Task running -> done/blocked/awaiting-confirm; clone spawned -> active -> reclaimed at 100%.",
     "timeline": "Node state colors and progress bars render the current state only.",
     "guardrail": "Illegal transitions refused: no reclaim before confirmed completion, no advance of a reclaimed clone."},
    {"id": "event-driven", "name": "Event-Driven / Observer (pub-sub)",
     "family": "structural",
     "where": "SSE task events stream step/progress/done; comms board heartbeats register concierges.",
     "timeline": "Nodes light up as events arrive; poll fallback reads the same task state.",
     "guardrail": "Events carry the same always_infers + inference payload; a missed event never fakes completion."},
    {"id": "adapter", "name": "Adapter",
     "family": "structural",
     "where": "Root-side adapters only: existing PocketPro apps unchanged behind /health + capabilities + ask contract.",
     "timeline": "App lane shows the adapter boundary; the app's own steps nest under it.",
     "guardrail": "No branding or behavior ported into other apps; adapter failure is plain, in Root's name only."},
    {"id": "facade", "name": "Facade (chat as main IO)",
     "family": "structural",
     "where": "Chat is all pages, the face of the app; concierge adds the function behind one conversation.",
     "timeline": "Dee main lane is always visible; functions fork from chat, never replace it.",
     "guardrail": "A page answering without Dee (classic Basic RAG dead end) is a regression."},
    {"id": "strategy-chain", "name": "Strategy + Chain of Responsibility",
     "family": "structural",
     "where": "LLM chain Gemini -> Groq -> Ollama, attributed; inference fallback retrieved-text -> honest none/no-key.",
     "timeline": "Answer node names the rung that answered, or plainly that none did.",
     "guardrail": "Placeholder keys rejected; configured-but-failed named differently from no-key."},
    {"id": "command-memento", "name": "Command + Memento (undo)",
     "family": "structural",
     "where": "Add/edit/delete/fill are commands with backup snapshot + ledger chain + undo.",
     "timeline": "Write node carries backup id; undo is its own node returning the file.",
     "guardrail": "Backup before write, every time; undo restores the snapshot, never a guess."},
    {"id": "composite", "name": "Composite (task > steps > clones)",
     "family": "structural",
     "where": "Task contains steps, steps contain clones with checklists; completed steps rearrange to present the finished task.",
     "timeline": "Fork graph collapses to a single node when space is limited; tap expands, ROOT stays visible.",
     "guardrail": "Collapse never hides a blocked or under-100% child; scope Now/Hour/Day/All is chronological."},
    {"id": "circuit-breaker", "name": "Circuit Breaker / Timeout (never silence)",
     "family": "reliability",
     "where": "Pending indicator, 90s abort, catch renders a friendly Dee reply; backend always returns JSON, never 500 HTML.",
     "timeline": "Snag node names the failure; inference still renders with the next step.",
     "guardrail": "Silence is the bug: every path answers, even blocked/no-key/error."},
    {"id": "separation-of-concerns", "name": "Separation of Concerns (brain/body/face/nerves)",
     "family": "structural",
     "where": "Concierge brain, server body, frontend face, API nerves; information consumed and digested, then action + inference.",
     "timeline": "Face speaks, nerves carry, body acts, brain infers — each visible as its own node kind.",
     "guardrail": "Zero-role or silent concierge, or a page bypassing the brain, blocks HAPPY/merge."},
    {"id": "add-proof", "name": "ADD-proof (ease of use priority)",
     "family": "ease",
     "where": "Build philosophy in every workflow/page/reply, never a separate card: one obvious next step embedded in Dee's chat, where-am-I/resume, park a thought, completed collapsed, secondary tools collapsed. Less is more; form follows function.",
     "timeline": "Reply carries exactly one next step; awaiting-confirm resumes on confirm/yes by type, voice or tap.",
     "guardrail": "Keep workflows simple to increase completion of goal; judged by goal completion (completed/started, dynamic). A separate ADD card, wall of choices, or dead control is a regression."},
]

AREAS = ("root", "dee", "timeline", "clones", "search", "files", "apps")

def pillars():
    return [dict(p) for p in PILLARS]

def pillar_ids():
    return [p["id"] for p in PILLARS]

def pillars_for_action(action):
    """Tag a timeline step with the pillars it exercises."""
    low = str(action or "").lower()
    tags = ["observability", "state-machine", "add-proof"]
    if any(w in low for w in ("route", "concierge", "ask ")):
        tags += ["routing", "adapter"]
    if any(w in low for w in ("search", "trends", "resource", "follow")):
        tags += ["rag-grounding", "parallelization"]
    if any(w in low for w in ("file", "document", "fill", "undo", "write", "delete")):
        tags += ["planning", "human-in-the-loop", "guardrails", "command-memento"]
    if any(w in low for w in ("llm", "gemini", "groq", "ollama", "conversation", "heard")):
        tags += ["strategy-chain", "facade"]
    if any(w in low for w in ("clone", "step", "checklist")):
        tags += ["orchestrator-workers", "composite", "evaluator-optimizer"]
    if any(w in low for w in ("run", "start", "scan", "snapshot")):
        tags += ["tool-use", "planning"]
    if any(w in low for w in ("snag", "blocked", "refus", "failed")):
        tags += ["circuit-breaker", "guardrails"]
    seen, out = set(), []
    for t in tags:
        if t not in seen:
            seen.add(t); out.append(t)
    return out

def plain_summary():
    lines = ["Design pillars — how I'm built, Deo (industry-standard "
             "agentic + structural patterns, each with a real home here):"]
    for p in PILLARS:
        lines.append(f"- {p['name']} ({p['family']}): {p['where']} "
                     f"On the timeline: {p['timeline']}")
    lines.append("Brain/body/face/nerves: I infer over digested "
                 "evidence, act through the API, and the timeline "
                 "shows every step — nothing hidden, nothing faked.")
    return "\n".join(lines)

def pillars_payload():
    return {"app": "PocketProRoot", "host": "DeoistHost (Dee)",
            "architecture": "concierge brain, server body, frontend "
                            "face, API nerves; information consumed "
                            "and digested, actions taken, concierge "
                            "infers RAG-like blending for accuracy",
            "count": len(PILLARS), "pillars": pillars()}
