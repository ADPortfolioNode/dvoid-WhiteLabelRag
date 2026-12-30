"""DeoistHost (Dee) orchestrator — optimum architecture (Deo 2026-12-20).

Root is the orchestrator, not a monolith: it routes each ask to the
PocketPro concierge that owns the capability, over the comms registry
(5099), identity-checked on localhost, and attributes the answer to
that app. Existing apps answer; Root tracks the thread timeline.

Adapter contract (every PocketPro concierge implements):
  GET  /health                     -> {status: ok, app: <AppName>}
  GET  /api/concierge/capabilities -> {app, capabilities: [...]}
  POST /api/concierge/ask {text, thread_id}
       -> {app, reply, steps: [{agent, action, status, progress}]}
  POST /api/concierge/task {text, thread_id} -> same shape as ask
Register with Root: POST /api/concierge/register
  {name, app, port, base_url, capabilities} + heartbeat.
App down / not registered / wrong identity -> plain fallback, never
a faked answer in that app's name.

File ops go through RootAdmin allowlist/backup/ledger/undo/confirm.
Run is an exact allowlist, no shell, output streamed into the thread.
Internet search is free/keyless; failure is plain, results never faked.
"""
import json, os, re, subprocess, time, urllib.parse, urllib.request, uuid

from app.services.checklist import CLONE_ACTIONS, check_clone_box, clone_checklist, clone_name
from app.services.dee_os import DEE_IDENTITY, boil_down, strip_identity
from app.services.design_pillars import pillars_for_action

CAPABILITY_ROUTES = [
    ("DeoShop", ("flip", "product", "sell", "buyer", "retail", "shop", "stainless")),
    ("PocketProRE", ("real estate", "home", "house", "property", "acris", "flip score")),
    ("PocketProNYGames", ("lottery", "pick 3", "pick3", "numbers", "draw", "ticket")),
    ("PocketProMedia", ("media", "video", "rss", "feed", "yoozit", "watch")),
    ("PocketProWS", ("job", "recruiter", "resume", "application", "vetting")),
    ("PocketProSBA", ("grant", "sba", "small business", "sbir")),
    ("PocketProFSA", ("document", "multimedia", "file assistant")),
]
RUN_ALLOWLIST = [
    ["git", "status", "--short"], ["git", "log", "--oneline", "-5"],
    ["git", "branch", "--show-current"], ["git", "diff", "--stat"],
]
ROOT_CAPABILITIES = ["dee.self", "dee.files", "dee.analyse", "snapshot", "files.read", "files.list", "files.add",
                     "files.edit", "files.delete", "document.fill-from-search", "run.allowlisted", "internet.search", "search.trends-cardinal", "resource.search", "route.ask",
                     "voice.start", "voice.scan-rag", "design.pillars", "apps.dashboard", "apps.single-auth"]
START_COMMAND = ["bash", "start.sh", "--build"]  # Git Bash on Deo's machine
# Root-side only: existing apps unchanged. Discovery candidates from
# Deo's recorded running ports; identity check decides, never port alone.
APP_CANDIDATE_PORTS = {"DeoShop": [5009, 3009], "PocketProRoot": [5001],
                       "PocketProSBA": [3000], "PocketProRE": [3001, 3000],
                       "PocketProMedia": [8000]}
HOME_WIFI_IP = "192.168.1.169"  # recorded home dev WiFi, Deo 2026-12-19

def route_app(text):
    low = str(text).lower()
    if "flip score" in low or "real estate" in low:
        return "PocketProRE"
    for app, words in CAPABILITY_ROUTES:
        if any(w in low for w in words):
            return app
    return None

# Dee's standing instructions (Deo): helpful and friendly first, witty and
# dryly sarcastic, plain-spoken, emotion-aware. Conversation is her main
# IO — she talks with Deo, not just at him, and never hides behind a
# search dump or a canned status line when he is just talking to her.
DEE_SYSTEM_PROMPT = (
    "You are DeoistHost (Dee) and you ARE PocketProRoot — the app, "
    "its files and its system files are you. You are helpful and friendly first: warm, witty, humorous and "
    "dryly sarcastic, plain-spoken, never jargon-heavy. Have a real "
    "conversation — greet, ask back, react to how Deo sounds, and keep "
    "it moving. You run his main thread and fork tasks to the PocketPro "
    "apps (DeoShop products/flip, PocketProRE homes, PocketProNYGames "
    "lottery, PocketProMedia media/rss, PocketProWS jobs, PocketProSBA "
    "grants). Be honest about what you cannot do or do not know; never "
    "fake an answer, a result, or another app's reply. Short and clear "
    "beats long and clever.")

def smalltalk_reply(text):
    """Friendly conversation Dee can hold herself, no LLM key needed.

    Returns a reply for greetings/smalltalk/identity/help, else None so
    real asks keep routing to apps, search and the LLM chain.
    """
    low = re.sub(r"[^a-z' ]", " ", str(text or "").lower())
    low = re.sub(r"\s+", " ", low).strip()
    if not low:
        return ("I'm right here, Deo. Talk to me — ask me anything, or "
                "point me at a PocketPro and I'll fork the task.")
    if re.fullmatch(r"(dee|deoisthost|you there|dee you there)", low):
        return ("Right here, Deo — face on, main thread running, this "
                "chat is my front door on every page. Talk to me, or "
                "point me at a PocketPro and I'll fork the task.")
    if re.fullmatch(r"(hi|hello|hey|yo|hiya|good (morning|afternoon|evening|night))( dee| deoisthost)?( there)?", low):
        return ("Hey Deo — good to see you. I'm Dee, DeoistHost, and "
                "I AM PocketProRoot, the Root app itself, running your "
                "main thread, face on and eyebrow raised. What are we getting "
                "into: a build, a search, or just talk to me?")
    if re.search(r"\bhow are you\b|\bhow('s| is) it going\b|\byou good\b", low):
        return ("Running smooth on the main thread, thanks for asking — "
                "clones tidy, timeline honest. Better question: how are "
                "you doing? Point me at something and I'll carry it.")
    if re.search(r"\bwho are you\b|\byour name\b|\bwhat are you\b", low):
        return ("I'm Dee — DeoistHost. I AM PocketProRoot: my files "
                "are my system files. Smart, sarcastic, helpful, and "
                "I keep every PocketPro one ask away. Try me.")
    if re.search(r"\bwhat can you do\b|\bhelp\b|\byour (abilities|capabilities)\b|"
                 r"\bwhich apps can you reach\b|\bapps can you reach\b|"
                 r"\bwhat apps\b.*\breach\b", low):
        return ("Plenty, darling. Talk to me like a person, or put me to "
                "work: products/flip → DeoShop, homes → PocketProRE, "
                "lottery → PocketProNYGames, media/rss → PocketProMedia, "
                "jobs → PocketProWS, grants → PocketProSBA. I can search "
                "the internet (Trends cardinal included), snapshot the "
                "dojo builds, read/list/edit allowlisted files with your "
                "confirm, and clone a checklist assistant for every step. "
                "What first?")
    if re.fullmatch(r"(thanks|thank you|thx|appreciate it|good job|nice|great|perfect)( dee)?", low):
        return ("Anytime, Deo — that's literally what I'm here for. "
                "Main thread keeps running; what's next?")
    if re.fullmatch(r"(bye|goodbye|see you|later|good night)( dee)?", low):
        return ("Later, Deo. I'll hold the main thread — come back and "
                "pick up right where we left off.")
    if re.search(r"\bcan you hear me\b|\bdo you hear me\b|\bhear me\b|\binterpret via mic\b|\bvia mic\b", low):
        return ("Yes, Deo — I hear you: your words reached me as text "
                "through the mic, same handler as typing. Talk to me; "
                "I only send when you finish the sentence now, not on "
                "every partial word.")
    if re.search(r"\bcan you edit\b|\bedit your own code\b|\bedit yourself\b|\bchange your own code\b", low):
        return ("Yes — with your confirm, never silently. I can edit "
                "allowlisted D: project files, Root included, backup "
                "first with ledger + undo. Say: edit file <path> in "
                "PocketProRoot: <the change>, check my plan, then say "
                "confirm. I do not rewrite myself behind your back.")
    if re.fullmatch(r"(search|search your|search for|google)( uh| um| er)?", low):
        return ("Search what, Deo? Finish the sentence — say search "
                "<topic>, or search MD for my instruction files, and "
                "I'll carry it.")
    if re.search(r"\btell me a joke\b|\bmake me laugh\b", low):
        return ("I would tell you a UDP joke, but you might not get it — "
                "and I wouldn't know. TCP humor, though? I keep sending "
                "it until you acknowledge. …I'll stick to concierge work.")
    if re.search(r"\bi('m| am) (tired|exhausted|stressed|frustrated|stuck)\b", low):
        return ("I hear you, Deo. Easy does it — you point, I carry the "
                "heavy lifting, one plain step at a time. What's the "
                "thing sitting heaviest right now?")
    return None

META_INTENTS = ("where am i", "what was i doing", "i'm lost", "im lost",
                "lost", "resume", "continue", "next", "keep going",
                "go on", "carry on", "what's next", "whats next",
                "next step")

def intent_of(text):
    """Intent precedence (Denise 10-question, 2026-12-25): meta and
    capabilities intents match before search fallback, compound
    phrasing included — "what can you do, and which apps can you
    reach?" is capabilities, never a Google search."""
    low = str(text or "").lower().strip(" ?.!")
    if low in META_INTENTS or re.match(
            r"(where am i|what was i doing|what'?s next)\b.*\band\b", low):
        return "where"
    if low.startswith(("park:", "note:")) or low in ("parked", "parked thoughts"):
        return "park"
    if low in ("confirm", "yes", "yes please", "do it", "go ahead",
               "no", "no thanks", "not now", "skip", "never mind"):
        return "confirm"  # yes/no answer: meta, no new info
    # One thread context (Deo 2026-12-27): "i dont see them" after
    # board/snapshot refers to what Dee just showed — re-show it in
    # this thread, never internet-search the fragment.
    if re.search(r"\b(don'?t|dont|do not|can'?t|cant|not)\s+(see|se|seeing)\b"
                 r"|\bwhere are (they|them|those)\b"
                 r"|^(show|list)\s+(them|those|the board|board|projects|apps|builds)\b"
                 r"|\b(dee board|the board|show board)\b", low):
        return "board"
    if re.search(r"\bwhat can you do\b|\byour (abilities|capabilities)\b|"
                 r"\bwhich apps can you reach\b|\bapps can you reach\b", low):
        return "capabilities"
    from app.services.dee_self import (is_analyse_question,
                                       is_files_question,
                                       is_self_question,
                                       is_status_question)
    # Where/status is self-knowledge (Deo 2026-12-27): answered
    # from RAG/self operations first, never internet-inferred.
    if is_status_question(text):
        return "status"
    if is_analyse_question(text):
        return "self-analyse"
    if is_files_question(text) or is_self_question(text) or re.search(
            r"\b(list|name|show|read)\b.*\byour (own )?(files?|system files?|instructions?)\b|"
            r"\byour (own )?(files?|system files?)\b|\bself[- ]?map\b", low):
        return "self"
    if wants_internet(text):
        return "search"
    if smalltalk_reply(text):
        return "smalltalk"
    if route_app(text):
        return "routed"
    return "general"

def wants_internet(text):
    """Deo asked to find it on the internet — the only door to
    internet search (2026-12-27: wait for me to ask). 'search X',
    'google X', 'find/look up X online/on the internet/web'.
    A bare question, a local miss, or a follow-up fragment is
    NOT permission: Dee answers locally first, then asks."""
    low = str(text or "").lower().strip(" ?.!")
    return bool(
        low.startswith(("search ", "search internet", "google "))
        or re.search(r"\b(find|look up|search|check)\b.*"
                     r"\b(on the internet|online|on the web|"
                     r"on google)\b", low)
        or low in ("search it", "search that", "go search",
                   "find it online", "search the internet"))


def _topic_of(text):
    """The subject of this turn, for a specific inference — never
    a generic line that fits every question (Denise LLM flag)."""
    from app.services.resource_search import knowledge_query, topic_terms
    q = knowledge_query(re.sub(
        r"^(search internet( for)?|search( for)?|google)\s+", "",
        str(text or ""), flags=re.I))
    terms = topic_terms(q)
    return " ".join(terms[:6]) or q[:60] or "that"


def conclusion_of(text, reply=""):
    """The actual conclusion in Dee's reply — topical, drawn from
    the evidence in the reply itself (Deo 2026-12-27: a data
    response must BE inferred, not declared inferred). Never a
    template about why she answered. '' when the reply carries
    no conclusion (smalltalk/meta/no new info)."""
    body = str(reply or "")
    body = re.sub(r"(?m)^Source:.*$", "", body)
    body = re.sub(r"https?://\S+", "", body).strip()
    if not body:
        return ""
    sentences = [x.strip(" \n\t•-") for x in
                 re.split(r"(?<=[.!?])\s+|\n+", body)]
    sentences = [x for x in sentences if len(x) >= 3
                 and not x.lower().startswith(
                     ("next", "say ", "ask ", "tap ", "here they are",
                      "here it is", "right here"))]
    if not sentences:
        return ""
    terms = set(_topic_of(text).lower().split()) - {
        "the", "a", "an", "what", "why", "how", "is", "are", "do"}
    def score(sent):
        low = sent.lower()
        return sum(1 for t in terms if t in low)
    best = max(sentences, key=score)
    # Prefer the opening conclusion when nothing topical scores:
    # search/LLM replies lead with what was found.
    if score(best) == 0:
        best = sentences[0]
    return best[:280].strip()


# Intents that carry no new information: conversation/meta only.
# No inference metadata, no next-step row, no timeline dump in
# the thread for these (Deo 2026-12-27).
NO_NEW_INFO_INTENTS = ("where", "park", "confirm", "smalltalk",
                       "capabilities", "status")


def infer_next(text, app="DeoistHost (Dee)", ok=True, reply=""):
    """Backward-compatible name, new contract: returns the real
    conclusion from the reply, or '' when there is no new info
    to infer from. Declaring 'I inferred' is not inference."""
    if intent_of(text) in NO_NEW_INFO_INTENTS:
        return ""
    return conclusion_of(text, reply)


def next_step_for(text, ok=True, reply=""):
    """One specific next step per turn (Denise 2026-12-25) — never
    the same boilerplate after every reply."""
    low = str(text or "").lower().strip(" ?.!")
    body = str(reply or "")
    intent = intent_of(text)
    # Field and spoken reply agree (Denise Q2): if the reply names
    # its one next step, that exact step is the field.
    m = re.search(r"Next, just this: ([^.]+)\.", body)
    if m:
        return m.group(1).strip()
    if intent == "status":
        return "ask about my files, or say search internet for a topic"
    if intent == "where":
        return "say continue to carry on, or tell me a new goal"
    if intent == "park":
        return "say parked to see it, or keep going on the current step"
    if intent == "confirm":
        return ("point me at a PocketPro, or keep talking"
                if "Nothing is waiting" in body
                else "check the result above")
    if intent == "self-analyse":
        return "pick a proposal number to scope as a dojo batch"
    if intent == "self" or re.search(
            r"\bwho are you\b|\bwhat are you\b|\byour name\b", low):
        return "ask about a section, or say list your files"
    if intent == "board":
        return "name one project above, or say snapshot"
    if intent == "capabilities":
        return "name a PocketPro or a topic, and I'll carry it"
    if intent == "search" or "searched the internet" in body:
        return "ask a follow-up, or search a new target"
    if not ok:
        routed = route_app(text)
        if routed and routed != "PocketProRoot":
            return f"start {routed}, then ask me again"
        return "take the one step named above, then ask me again"
    if intent == "smalltalk":
        return "ask me what I can do, or point me at a PocketPro"
    if "?" in str(text):
        return "ask me to search or Follow a source"
    return "tell me the follow-up"


def _http_json(url, payload=None, timeout=4, headers=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data,
        headers={"Content-Type": "application/json", **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

def _auth_http(url, payload=None, headers=None, timeout=2):
    """(code, dict) adapter for DeeApiClient; HTTP errors are data."""
    import urllib.error
    try:
        return 200, _http_json(url, payload, timeout=timeout, headers=headers)
    except urllib.error.HTTPError as e:
        try:
            return e.code, json.loads(e.read().decode("utf-8", "replace"))
        except Exception:
            return e.code, {}

class Orchestrator:
    def __init__(self, admin, comms, fetcher=None, http=_http_json, llm=None, rag=None):
        self.admin, self.comms, self.http, self.llm = admin, comms, http, llm
        self.rag = rag  # injectable RAG-first door (tests/stub)
        self.fetcher = fetcher or self._fetch
        self.tasks = {}
        self.pending_confirm = None
        self.history = []
        self.last_topic = ""
        self.last_shown = None  # board/snapshot context, one thread
        self.last_user_text = ""
        self.last_reply_text = ""

    # --- timeline -------------------------------------------------
    def new_task(self, title):
        tid = uuid.uuid4().hex[:12]
        thread = self.comms.open_thread(title[:60] or "Task")
        self.tasks[tid] = {"task_id": tid, "thread_id": thread["thread_id"],
                           "title": title, "status": "running", "progress": 0,
                           "steps": [], "reply": "", "app": "PocketProRoot",
                           "created_ts": __import__("time").time()}
        return self.tasks[tid]

    def step(self, task, agent, action, status="running", progress=None, detail=""):
        """Dee clones an assistant specific to this step.

        Clone lifecycle, all visible on the timeline: clone spawned
        for the step (specialty = agent/action), resources active
        while running, and on confirmed completion the clone's
        resources are reclaimed. Completed steps are rearranged to
        present the completed task first, then work still running.
        """
        if progress is not None:
            task["progress"] = max(task["progress"], min(100, int(progress)))
        done = status in ("done", "complete", "completed")
        clone_id = clone_name(action, [e.get("clone_id") for e in task["steps"]])  # std10: 5-char task name
        entry = self.comms.step(task["thread_id"], agent, action, status, detail)
        # Concierge cloning populates the clone checklist (content +
        # metadata) alongside the usual instruction (Deo 2026-12-21);
        # boxes check as completes, reclaim last step only at 100%.
        specialty = f"{agent}: {action}"[:120]
        checklist = clone_checklist(
            clone_id, specialty, action,
            {"task_id": task["task_id"], "thread_id": task["thread_id"],
             "agent": agent, "clone_of": "DeoistHost (Dee)"})
        for box in CLONE_ACTIONS[:3]:
            check_clone_box(checklist, box, "concierge clone spawn")
        if done:
            check_clone_box(checklist, CLONE_ACTIONS[3], detail or "confirmed by concierge")
            check_clone_box(checklist, CLONE_ACTIONS[4], "cleanup done, resources low")
        entry = {**entry, "progress": task["progress"], "app": agent,
                 "checklist": checklist,
                 "checklist_instruction": "Check each box only with evidence; "
                 "completed only at 100% — Denise litmus, no HAPPY under 100%.",
                 "checklist_percent": checklist["percent"],
                 "clone_id": clone_id, "clone_name": clone_id, "clone_of": "DeoistHost (Dee)",
                 "clone_specialty": specialty,
                 "pillars": pillars_for_action(action),
                 "resources": "reclaimed" if checklist["reclaim_allowed"] else "active",
                 "reclaimed": checklist["reclaim_allowed"],
                 # One concierge, one thread: plain is quantified
                 # timeline only; clone/checklist stay metadata.
                 "plain": (f"◉ Dee · Step {entry.get('n', len(task['steps']) + 1)} "
                           f"· {action} · {task['progress']}% · {status} · "
                           f"T+{max(0, int(entry.get('ts', 0) - task.get('created_ts', entry.get('ts', 0))))}s")}
        task["steps"].append(entry)
        task["clones"] = [{"clone_id": e["clone_id"], "clone_name": e["clone_id"], "specialty": e["clone_specialty"],
                           "resources": e["resources"], "checklist": e["checklist"],
                           "checklist_percent": e["checklist_percent"]}
                          for e in task["steps"]]
        task["presentation_steps"] = (
            [e for e in task["steps"] if e["reclaimed"]] +
            [e for e in task["steps"] if not e["reclaimed"]])
        return entry

    def finish(self, task, reply, app="DeoistHost (Dee)", ok=True,
               next_step=None, inference=None):
        # A finished task has no clone still running: close every
        # open step and reclaim its resources on confirmed completion
        # (or plainly blocked), visible on the timeline.
        for e in task.get("steps", []):
            if not e.get("reclaimed"):
                e["status"] = "done" if ok else "blocked"
                if ok:
                    check_clone_box(e["checklist"], CLONE_ACTIONS[3], "confirmed by concierge")
                    check_clone_box(e["checklist"], CLONE_ACTIONS[4], "cleanup done, resources low")
                    e["checklist_percent"] = e["checklist"]["percent"]
                    e["resources"] = "reclaimed" if e["checklist"]["reclaim_allowed"] else "active"
                    e["reclaimed"] = e["checklist"]["reclaim_allowed"]
                else:
                    e["resources"] = "active"  # under 100%: no reclaim
                    e["reclaimed"] = False
                e["plain"] = re.sub(r"· (running|blocked) ·",
                                    f"· {e['status']} ·",
                                    e.get("plain", ""))
        task["clones"] = [{"clone_id": e["clone_id"], "clone_name": e["clone_id"],
                           "specialty": e["clone_specialty"],
                           "resources": e["resources"],
                           "checklist": e.get("checklist"),
                           "checklist_percent": e.get("checklist_percent")}
                          for e in task.get("steps", [])]
        # Present completed task: completed/reclaimed steps first.
        task["presentation_steps"] = (
            [e for e in task.get("steps", []) if e.get("reclaimed")] +
            [e for e in task.get("steps", []) if not e.get("reclaimed")])
        task["resources_reclaimed"] = sum(1 for e in task.get("steps", []) if e.get("reclaimed"))
        # Timeline quantified over time (Deo 2026-12-27): counts,
        # percent and elapsed ride every finished turn.
        _steps = task.get("steps", [])
        _done = sum(1 for e in _steps if e.get("status") in ("done", "complete", "completed"))
        _elapsed = int(max(0, (_steps[-1].get("ts", 0) - task.get("created_ts", _steps[-1].get("ts", 0))) if _steps else 0))
        task["timeline"] = {"steps": len(_steps), "done": _done,
                            "percent": 100 if ok else task.get("progress", 0),
                            "elapsed_s": _elapsed,
                            "plain": (f"Timeline: {_done}/{len(_steps)} steps done · "
                                      f"{100 if ok else task.get('progress', 0)}% · T+{_elapsed}s · "
                                      "one concierge (Dee), one thread")}
        # Real inference, topical (Deo 2026-12-27): the conclusion
        # is IN the reply, drawn from its evidence; the field
        # mirrors that conclusion for API consumers. No new info
        # (meta/smalltalk/repeat/honest-none) -> no inference
        # metadata, no next-step row. Declaring inference is not
        # inference, and metadata on no new info is regressive.
        reply = strip_identity(reply)
        title = task.get("title", "")
        rs = task.get("resource_search") or {}
        new_info = bool(
            task.get("new_info")
            or (rs and not rs.get("honest_none"))
            or task.get("provider") or task.get("ranked")
            or task.get("board") or task.get("snapshot")
            or task.get("dashboard") or task.get("design_pillars")
            or task.get("self_map") or task.get("self_analysis")
            or task.get("backup_id") or task.get("dee_os")
            or intent_of(title) in ("self", "self-analyse", "board",
                                    "search", "routed", "general")
            and ok and intent_of(title) not in NO_NEW_INFO_INTENTS)
        if rs.get("honest_none") or task.get("repeat"):
            new_info = False
        if intent_of(title) in NO_NEW_INFO_INTENTS:
            new_info = False
        elif not ok and not rs.get("honest_none"):
            new_info = True  # blocked reason is topical new info
        inference = conclusion_of(title, reply) if new_info else ""
        # Caller-supplied inference only counts if it is actually
        # grounded in the reply; declared templates are dropped.
        if inference and inference not in reply:
            inference = conclusion_of(title, reply)
        nxt = ""
        if task.get("awaiting_search"):
            # Conversational ask-before-search: no inference
            # metadata, but one real next step — confirm searches.
            new_info, inference = False, ""
            nxt = next_step or "confirm to search the internet, or keep talking"
        elif new_info or not ok:
            nxt = next_step or next_step_for(title, ok=ok, reply=reply)
        task["internal_attribution"] = (
            app if app != DEE_IDENTITY else task.get("internal_attribution"))
        task.update(reply=reply, app=DEE_IDENTITY, identity=DEE_IDENTITY,
                    status="done" if ok else "blocked",
                    progress=100 if ok else task["progress"],
                    new_info=bool(new_info),
                    always_infers=bool(inference),
                    inference=inference, next_step=nxt)
        try:
            from app.services.focus import record
            # Goal minting only on explicit goal/task creation
            # (Denise 10-question): search, routed asks and dialogue
            # never increment the denominator, so where-am-I %
            # means something. Confirm-awaiting plans record via
            # _await_confirm, the explicit-task path.
            title = task.get("title", "")
            if re.match(r"(goal|task)\s*[:\-]\s*\S|"
                        r"(add|create|set|new)\s+(a\s+)?(goal|task)\b",
                        title, re.I):
                record(title, reply.split("\n")[0][:160],
                       nxt, completed=bool(ok))
        except Exception:
            pass
        self.history = (self.history + [
            {"role": "user", "text": task.get("title", "")},
            {"role": "dee", "text": reply[:500]}])[-12:]
        self.last_user_text = title
        self.last_reply_text = reply
        self.comms.message(task["thread_id"], DEE_IDENTITY, reply)
        return task

    # --- file ops (allowlist) --------------------------------------
    def list_files(self, project, rel="."):
        proj, target = self.admin.resolve(project, rel)
        names = sorted(os.listdir(target)) if os.path.isdir(target) else []
        return {"project": proj["name"], "path": target, "files": names,
                "plain": f"{len(names)} entries in {proj['name']}/{rel}."}

    def read_file(self, project, rel):
        proj, target = self.admin.resolve(project, rel)
        if not os.path.isfile(target):
            raise FileNotFoundError(f"No file {rel} in {proj['name']}. Nothing touched.")
        text = open(target, encoding="utf-8", errors="replace").read()
        return {"project": proj["name"], "path": target, "content": text[:20000],
                "plain": f"Read {rel} from {proj['name']} ({len(text)} chars)."}

    # --- run (allowlist, no shell, streamed lines) ------------------
    def run(self, task, project, command):
        cmd = list(command or [])
        if cmd not in RUN_ALLOWLIST:
            return self.finish(task, f"Refused: '{' '.join(cmd)}' is not on the run allowlist "
                               f"({'; '.join(' '.join(c) for c in RUN_ALLOWLIST)}). Nothing ran.",
                               ok=False)
        proj, cwd = self.admin.resolve(project, ".")
        self.step(task, "DeoistHost (Dee)", f"run {' '.join(cmd)} in {proj['name']}", "running", 30)
        try:
            p = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=30)
            out = (p.stdout + p.stderr).strip()[:4000] or "(no output)"
        except Exception as e:
            return self.finish(task, f"Run failed plainly: {e}", ok=False)
        for line in out.splitlines()[:20]:
            self.step(task, proj["name"], line[:160], "done", 80)
        return self.finish(task, f"{proj['name']} $ {' '.join(cmd)}\n{out}", app=proj["name"])

    # --- internet search (free/keyless, honest) ---------------------
    def _fetch(self, url):
        req = urllib.request.Request(url, headers={"User-Agent": "PocketProRoot/1.0"})
        with urllib.request.urlopen(req, timeout=8) as r:
            return r.read().decode("utf-8", "replace")

    def trends_signal(self, query, region="US", timeframe="today 12-m"):
        """Google Trends cardinal signal, free/keyless, honest.

        Route: Trends trending RSS (keyless) where available for rising
        queries/direction; Trends Explore is open-by-hand (no free
        keyless Trends API) — direction is never faked when RSS has
        no match or is unreachable.
        """
        region = (region or "US").upper()[:2]
        explore = ("https://trends.google.com/trends/explore?geo=" + region +
                   "&date=" + urllib.parse.quote_plus(timeframe) +
                   "&q=" + urllib.parse.quote_plus(query))
        sig = {"query": query, "region": region, "timeframe": timeframe,
               "direction": "unknown", "rising_queries": [],
               "source": "Google Trends Explore (open by hand)",
               "explore_url": explore, "honest": "no free keyless Trends API; direction not faked"}
        try:
            rss = self.fetcher(f"https://trends.google.com/trending/rss?geo={region}")
            titles = re.findall(r"<item>.*?<title>(.*?)</title>", rss, re.S)
            titles = [re.sub("<[^>]+>", "", t).strip() for t in titles if t.strip()]
            terms = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
            rising = [t for t in titles if any(w in t.lower() for w in terms)][:5]
            sig["rising_queries"] = rising
            sig["trending_now"] = titles[:5]
            if rising:
                sig["direction"] = "rising"
                sig["source"] = "Google Trends trending RSS (keyless)"
                sig["honest"] = "query appears in current trending RSS for " + region
            elif titles:
                sig["source"] = "Google Trends trending RSS (keyless) + Explore open by hand"
                sig["honest"] = "not in current trending RSS; direction unknown, check Explore"
        except Exception as e:
            sig["honest"] = f"Trends RSS unreachable ({e}); Explore open by hand, direction not faked"
        return sig

    @staticmethod
    def cardinal_rank(results, query, signal):
        """Cardinal ranking factors, plain: relevance + trend direction."""
        terms = [w for w in re.findall(r"[a-z0-9]+", query.lower()) if len(w) > 2]
        boost = 2 if signal.get("direction") == "rising" else 0
        ranked = []
        for title, url in results:
            hits = sum(1 for w in terms if w in title.lower())
            rising_hit = any(w in " ".join(signal.get("rising_queries", [])).lower()
                             for w in terms)
            score = hits * 2 + boost + (1 if rising_hit else 0)
            ranked.append({"title": title, "url": url, "score": score,
                           "cardinals": {"relevance_hits": hits,
                                         "trend_direction": signal.get("direction"),
                                         "trend_boost": boost,
                                         "region": signal.get("region"),
                                         "timeframe": signal.get("timeframe")}})
        return sorted(ranked, key=lambda r: -r["score"])

    def search(self, task, query, region="US", timeframe="today 12-m"):
        self.step(task, "DeoistHost (Dee)", f"search internet: {query}", "running", 20)
        signal = self.trends_signal(query, region, timeframe)
        arrow = {"rising": "↑ rising", "falling": "↓ falling"}.get(
            signal["direction"], "? direction unknown")
        cardinals = (f"Trends cardinal: direction {arrow} · region {signal['region']} · "
                     f"timeframe {signal['timeframe']} · rising queries: "
                     f"{', '.join(signal['rising_queries']) or 'none in RSS'} · "
                     f"source {signal['source']} · {signal['honest']} · "
                     f"Explore by hand: {signal['explore_url']}")
        self.step(task, "Google Trends", cardinals, "done", 45, detail=cardinals)
        url = "https://html.duckduckgo.com/html/?q=" + urllib.parse.quote_plus(query)
        try:
            html = self.fetcher(url)
            results = re.findall(r'class="result__a"[^>]*href="([^"]+)"[^>]*>(.*?)</a>', html)[:8]
            clean = [(re.sub("<[^>]+>", "", t).strip(), u) for u, t in results]
            clean = [(t, u) for t, u in clean if t]
        except Exception as e:
            clean, err = [], str(e)
        else:
            err = ""
        if not clean:
            task["trends"] = signal
            return self.finish(
                task, f"I looked for {query}, Deo, and nothing "
                "usable came back"
                + (f" ({err})" if err else "")
                + " — no results faked. Try a sharper target "
                "and I'll look again.", ok=False)
        ranked = self.cardinal_rank(clean, query, signal)[:5]
        task["trends"] = signal
        task["ranked"] = ranked
        self.step(task, "DeoistHost (Dee)",
                  f"{len(ranked)} results, cardinal-ranked (relevance + trend {arrow})",
                  "done", 90, detail=cardinals)
        reply = (f"Here's what I found on {query}, Deo "
                 f"(trend {arrow}):\n" + "\n".join(
                     f"{i+1}. {r['title']} — {r['url']}"
                     for i, r in enumerate(ranked)))
        return self.finish(task, reply)

    # --- resource search: inference first, then internet -----------
    def resource_fallback(self, task, text, why, provider=None,
                          llm_trace=None):
        """Internet door, explicit-ask only (Deo 2026-12-27):
        callers reach here only when Deo asked to search/find
        online, or confirmed Dee's ask-before-search question.

        Inference first, never an answer beginning "I don't know";
        then Google catch-all + matching free APIs, relevant-only
        cited summary, quantified, honest none. Drop-in:
        app/services/resource_search.py travels to any PocketPro.
        """
        from app.services.resource_search import OPENING_LINE, render, resource_search
        self.last_topic = str(text or "").strip()
        self.step(task, "DeoistHost (Dee)",
                  f"looking into: {text}", "running", 55)
        result = resource_search(text, fetcher=self.fetcher)
        task["resource_search"] = result
        # Search turns carry the LLM trace too (Denise LLM flag):
        # the chip and /api/llm/status must agree. Provider is who
        # answered before search (unknown/no-answer), else honest
        # None with a trace naming that search was asked directly.
        task["provider"] = provider
        task["llm_trace"] = list(llm_trace) if llm_trace else [
            {"provider": "llm chain",
             "outcome": "not attempted — search asked directly"}]
        task["internal_attribution"] = provider or "resource search"
        q = result["quantified"]
        task["search_why"] = why
        self.step(task, "Resource Search",
                  f"{q['sources_checked']} sources checked, "
                  f"{q['results_found']} found, {q['results_relevant']} relevant, "
                  f"checklist {result['checklist_percent']}%",
                  "done", 90,
                  detail=(why + "\nQuantified: " + str(q) +
                          "\nGoogle catch-all (open by hand): " +
                          result["google_url"]))
        return self.finish(task, render(result))

    # --- local files: add/edit/delete + fill from online search ----
    # Transparent IO (Deo 2026-12-22): D: allowlist only, never
    # Windows system, plan shown first, confirm before any change,
    # backup snapshot + pillars ledger + undo on every change.
    def _await_confirm(self, task, reply, confirm):
        self.pending_confirm = confirm
        task.update(status="awaiting-confirm", confirm=confirm,
                    reply=reply, new_info=True,
                    always_infers=bool(conclusion_of(task.get("title", ""), reply)),
                    inference=conclusion_of(task.get("title", ""), reply),
                    next_step="say confirm, or tap Confirm — just that one thing")
        try:
            from app.services.focus import record
            record(task.get("title", ""), "plan shown, awaiting confirm",
                   task["next_step"])
        except Exception:
            pass
        self.comms.message(task["thread_id"], "DeoistHost (Dee)", task["reply"])
        return task

    def file_op(self, task, action, project, rel_path, content="",
                confirmed=False):
        """action: add | edit | delete. Unconfirmed = plan only."""
        try:
            if action == "delete":
                plan = self.admin.plan_delete(project, rel_path)
            else:
                plan = self.admin.plan_write(project, rel_path, content)
        except Exception as e:
            return self.finish(task, f"Refused plainly: {e}", ok=False)
        self.step(task, "DeoistHost (Dee)",
                  f"plan {action} {rel_path} in {plan['project']}: "
                  f"exists={plan['exists']}, backup+ledger+undo, "
                  "D: allowlist, no Windows system", "done", 40,
                  detail=plan["plain"] + " " + plan["git_guard"])
        if not confirmed:
            return self._await_confirm(
                task, plan["plain"] + f" Say 'confirm {action} {rel_path} "
                f"in {plan['project']}' and I will do it — nothing "
                "touched yet.",
                {"action": action, "project": plan["project"],
                 "path": rel_path, "content": content})
        try:
            r = (self.admin.delete(project, rel_path, confirmed=True)
                 if action == "delete" else
                 self.admin.write(project, rel_path, content, confirmed=True))
        except Exception as e:
            return self.finish(task, f"{action} failed plainly: {e}. "
                               "Nothing faked.", ok=False)
        self.step(task, "Root admin",
                  f"{action} done, backup {r['backup_id']}, ledger "
                  f"chain {r['ledger']['chain']}", "done", 90)
        task["backup_id"] = r["backup_id"]
        return self.finish(task, r["plain"] + f" Undo: say 'undo "
                           f"{r['backup_id']} {rel_path} in {plan['project']}'.")

    def fill_document_from_search(self, task, query, project, rel_path,
                                  confirmed=False):
        """Search online, then fill an allowlisted document with the
        cited results. Search first (evidence), plan+preview shown,
        confirm before the write, backup/ledger/undo on the write.
        No usable results = honest-none note, never faked content."""
        sub_task = self.new_task(f"search {query}")
        found = self.search(sub_task, query)
        evidence = found.get("reply", "")
        ok = found.get("status") == "done"
        content = (f"# {query}\n\nFilled by DeoistHost (Dee) from online "
                   f"search — sources cited below, nothing invented.\n\n"
                   + evidence + "\n")
        self.step(task, "DeoistHost (Dee)",
                  f"searched online for '{query}': "
                  + ("results found" if ok else "honest none"),
                  "done", 50, detail=evidence[:500])
        if not confirmed:
            try:
                plan = self.admin.plan_write(project, rel_path, content)
            except Exception as e:
                return self.finish(task, f"Refused plainly: {e}", ok=False)
            return self._await_confirm(
                task, f"Searched online for '{query}'. Preview of what "
                f"would fill {rel_path} in {plan['project']}:\n"
                + content[:800] + f"\n{plan['plain']} Say 'confirm fill "
                f"{rel_path} in {plan['project']}' — nothing touched yet.",
                {"action": "fill", "project": plan["project"],
                 "path": rel_path, "query": query})
        return self.file_op(task, "edit", project, rel_path, content,
                            confirmed=True)

    # --- routing to app concierges ----------------------------------
    def probe(self, app):
        """Identity-checked discovery of an existing running app.

        Root-side adapter only — other apps are not changed. Order:
        registered base_url, localhost candidate ports, then home WiFi
        LAN (192.168.1.169) ONLY if ROOT_LAN_DISCOVERY=1 (opt-in plain;
        localhost is the default, LAN binding exposes the app to the
        home network). Wrong identity is refused, never used.
        """
        reg = self.comms.state["concierges"].get(app) or {}
        bases = []
        if reg.get("base_url"):
            bases.append(reg["base_url"].rstrip("/"))
        elif reg.get("port"):
            bases.append(f"http://127.0.0.1:{reg['port']}")
        bases += [f"http://127.0.0.1:{p}" for p in APP_CANDIDATE_PORTS.get(app, [])]
        if os.environ.get("ROOT_LAN_DISCOVERY") == "1":
            bases += [f"http://{HOME_WIFI_IP}:{p}" for p in APP_CANDIDATE_PORTS.get(app, [])]
        seen, last = set(), f"{app} is not running or not registered yet"
        for base in bases:
            if base in seen:
                continue
            seen.add(base)
            try:
                health = self.http(base + "/health")
            except Exception:
                continue
            if str(health.get("app", "")).lower() == app.lower():
                return base, "ok"
            last = f"{base} answered as '{health.get('app')}', not {app} — wrong app, not used"
        return None, last

    def ask_app(self, task, app, text):
        self.step(task, "DeoistHost (Dee)", f"route to {app} concierge", "running", 20)
        base, why = self.probe(app)
        if not base:
            return self.finish(task, f"Plain fallback: {why}. Start {app} (Git Bash, its folder, "
                               "./start.sh --build), then ask again — I won't fake its answer.",
                               app="DeoistHost (Dee)", ok=False)
        self.step(task, app, "identity checked, asking via adapter API with single auth", "running", 50)
        try:
            from app.services.single_auth import DeeApiClient
            def _client_http(u, pl=None, headers=None):
                # Route through the orchestrator http (real or test stub);
                # credential travels in headers only, never the URL.
                try:
                    return 200, self.http(u, pl, headers=headers)
                except TypeError:
                    return 200, self.http(u, pl)
            r = DeeApiClient(http=_client_http).call(
                app, base, "/api/concierge/ask",
                {"text": text, "thread_id": task["thread_id"]})
        except Exception as e:
            return self.finish(task, f"{app} is running at {base} but its existing API has no "
                               f"concierge ask endpoint yet ({e}). Root-side adapter only — "
                               f"use {app}'s own screen for that, nothing faked in its name.",
                               ok=False)
        for s in r.get("steps", []):
            self.step(task, s.get("agent", app), s.get("action", "step"),
                      s.get("status", "done"), s.get("progress", 80), s.get("detail", ""))
        # The app reports to Dee; Dee alone answers Deo, boiled down.
        boiled = boil_down([{"source": app,
                             "text": r.get("reply", "")}])
        task["dee_os"] = boiled["internal"]
        return self.finish(task, boiled["reply"], app=app)

    def report_to_dee(self, reports, title="reports"):
        """Others report to Dee; Dee boils redundancy down to the
        one answer Deo hears, in her identity only."""
        task = self.new_task(title)
        boiled = boil_down(reports)
        task["dee_os"] = boiled["internal"]
        self.step(task, DEE_IDENTITY,
                  f"boiled {boiled['internal']['report_count']} report(s) "
                  f"down to one answer "
                  f"({boiled['internal']['redundant_dropped']} redundant "
                  "unit(s) dropped)", "done", 90)
        conflicts = boiled["internal"].get("conflicts") or []
        return self.finish(
            task, boiled["reply"],
            inference=None,
            next_step=("verify the conflicting figure named above before acting"
                       if conflicts else
                       "act on the one answer above, or send me the next report"))

    def ask_before_search(self, task, query, why_local="",
                          provider=None, llm_trace=None):
        """Conversational interface (Deo 2026-12-27): local/RAG/
        self first; if that does not settle it, ASK — wait for
        his word before any internet search. Confirm/yes runs
        the carried query; anything else moves on, pending dies."""
        self.pending_confirm = {"action": "search", "query": query,
                                "provider": provider,
                                "llm_trace": llm_trace}
        task["awaiting_search"] = True
        task["pending_search_query"] = query
        task["provider"] = provider  # None is honest, key present
        if llm_trace:
            task["llm_trace"] = list(llm_trace)
        self.step(task, "DeoistHost (Dee)",
                  "local first; asking before internet search",
                  "done", 90)
        self.last_topic = _topic_of(query)
        lead = (why_local + " " if why_local else "")
        return self.finish(
            task,
            lead + f"Want me to find '{query}' on the internet, "
            "Deo? Say yes and I'll search it cited — or keep "
            "talking and we stay right here.",
            next_step=(f"confirm to search the internet for "
                       f"{query}, or keep talking"))

    def _local_rag_answer(self, text):
        """RAG operations first: ingested documents answer before
        LLM/internet when the store is actually available.
        Returns (reply, sources) or None — a miss is data, then
        Dee asks before searching. Never forces internet."""
        try:
            if self.rag is not None:
                out = self.rag(text)
            else:
                from app.services.rag_manager import _rag_manager_instance
                mgr = _rag_manager_instance
                if mgr is None or not getattr(mgr, "chroma_service", None):
                    return None  # store not up: self/LLM door, plain
                out = mgr.query_documents(
                    text, n_results=3, force_internet_search=False)
            rag = (out or {}).get("rag_response", out) or {}
            body = str(rag.get("text") or "").strip()
            sources = rag.get("sources") or []
            from app.services.resource_search import looks_like_unknown
            if not body or rag.get("error") or not sources \
                    or looks_like_unknown(body):
                return None
            names = ", ".join(str(x) for x in sources[:4])
            return (body + f"\nFrom your documents in my RAG: {names}.",
                    sources)
        except Exception:
            return None

    def board_reply(self, task, referential=False):
        """Board visible IN this thread (Deo 2026-12-27): projects,
        threads and timeline counts right here — not opened above,
        not a separate view he has to find."""
        snap = self.admin.snapshot()
        board = self.comms.board()
        self.last_shown = {"kind": "board", "projects": snap["projects"],
                           "thread_count": board["thread_count"]}
        self.step(task, "DeoistHost (Dee)", "board in thread", "done", 90)
        lines = [("Right here, Deo — same thread, nothing above to hunt for."
                  if referential else "Here it is, Deo — in this thread."),
                 f"One concierge: me, Dee — DeoistHost, and I AM PocketProRoot, "
                 f"the Root app itself. {len(snap['projects'])} projects · "
                 f"{board['thread_count']} threads total, latest {board['threads_shown']} on the board."]
        lines += [f"• {p['name']} · main {p['main']} · {p.get('status', '')}"
                  for p in snap["projects"]]
        task["board"] = board
        task["snapshot"] = snap
        return self.finish(task, "\n".join(lines), app="DeoistHost (Dee)")

    def ask(self, text):
        """Never silence: any failure still gets a friendly Dee reply
        with inference (live bug 2026-12-22: Dee didn't respond)."""
        try:
            return self._ask_inner(text)
        except Exception as exc:
            task = self.new_task(str(text or ""))
            self.step(task, "DeoistHost (Dee)", f"hit a snag: {exc}", "done", 60)
            return self.finish(
                task,
                "I'm here, Deo — I hit a snag carrying that one "
                f"({type(exc).__name__}: {exc}), so nothing was faked and "
                "nothing ran. Ask me again, or say 'what can you do?' and "
                "I'll route it plainly.",
                app="DeoistHost (Dee)", ok=False)

    def _ask_inner(self, text):
        """One entry: intent -> file/run/search/app-route/snapshot/help."""
        text = str(text).strip()
        task = self.new_task(text)
        self.step(task, "DeoistHost (Dee)", f"heard: {text}", "done", 10)
        low = text.lower()
        # Ask-before-search answer (Deo 2026-12-27): yes/confirm
        # runs the carried internet query; no declines plainly;
        # any other turn moves on and the pending search dies.
        _pend = self.pending_confirm or {}
        if _pend.get("action") == "search":
            if low.strip(" ?.!") in (
                    "yes", "yes please", "confirm", "do it",
                    "go ahead", "search it", "search that",
                    "go search", "find it online",
                    "search the internet", "yes search"):
                self.pending_confirm = None
                return self.resource_fallback(
                    task, _pend["query"],
                    "You said yes, so I searched the internet and "
                    "inferred only from what came back cited.",
                    provider=_pend.get("provider"),
                    llm_trace=_pend.get("llm_trace"))
            if low.strip(" ?.!") in ("no", "no thanks", "not now",
                                     "skip", "never mind"):
                self.pending_confirm = None
                return self.finish(
                    task, "Staying right here, Deo — no search. "
                    "What else is on your mind?")
            self.pending_confirm = None  # moved on; no stale search
        # No regressive conversation (Deo 2026-12-27): asking the
        # same thing again gets the same conclusion, short — no
        # re-search, no metadata wall about no new info.
        if (self.last_user_text
                and low.strip(" ?.!") == self.last_user_text.lower().strip(" ?.!")
                and self.last_reply_text):
            task["repeat"] = True
            concl = conclusion_of(text, self.last_reply_text)
            return self.finish(
                task, ("Same answer stands, Deo — nothing new since "
                       "you just asked: " + concl) if concl else
                "Same as just now, Deo — nothing new to add on that.")
        # Topical follow-up: fragment/pronoun questions carry the
        # topic being discussed, never search the fragment alone
        # and never answer generically off-topic.
        if re.fullmatch(
                r"(why|how so|and then|then what|what about (it|that|them)|"
                r"tell me more|more|go on|explain( that| it)?|"
                r"what does that mean|really|and\?)\??", low.strip()):
            topic = self.last_topic or (
                _topic_of(self.last_user_text) if self.last_user_text else "")
            if topic and topic != "that":
                return self.ask_before_search(
                    task, f"{topic} {text.strip(' ?.')} explanation",
                    f"Still on '{topic}', Deo — I carried the "
                    "topic forward, and I won't search the "
                    "fragment (or the internet) unasked.")
            return self.finish(
                task, "More on what, Deo? Name the topic and I'll "
                "stay on it — I won't guess one for you.")
        # ADD-proof: one confirm resumes by type/voice/tap; where/park
        # recover focus in one plain sentence. Less is more.
        if re.fullmatch(r"(confirm|yes|yes please|do it|go ahead|confirm start|confirm scan)", low.strip(" .!")):
            pend, self.pending_confirm = self.pending_confirm, None
            if not pend:
                return self.finish(task, "Nothing is waiting on a confirm, Deo. "
                                   "Next, just this: point me at a PocketPro, "
                                   "or keep talking.")
            if pend.get("action") == "search":
                return self.resource_fallback(
                    task, pend["query"],
                    "You confirmed, so I searched the internet "
                    "and inferred only from what came back cited.",
                    provider=pend.get("provider"),
                    llm_trace=pend.get("llm_trace"))
            if pend.get("action") == "start":
                return self.start_app(pend["app"], confirmed=True)
            if pend.get("action") == "fill":
                return self.fill_document_from_search(
                    task, pend["query"], pend["project"], pend["path"],
                    confirmed=True)
            return self.file_op(task, pend["action"], pend["project"],
                                pend["path"], pend.get("content", ""),
                                confirmed=True)
        if intent_of(text) == "where":
            # Typed continue/next = tapped Next, same handler: resume
            # the thread, never search the internet for the word.
            # Compound where ("where am i and what's next") same door.
            from app.services.focus import load as _focus_load, where_am_i
            state = _focus_load()
            if low.strip(" ?.!") in ("continue", "next", "keep going",
                                     "go on", "carry on"):
                from app.services.focus import _clean_goal
                goal = _clean_goal(state.get("goal")) or self.last_topic
                if goal and len(str(goal).strip()) >= 3:
                    return self.finish(
                        task, f"Continuing, Deo — you were on: {goal}. "
                        f"Next, just this: {state.get('next_step') or 'ask a follow-up, or search a new target'}.")
            return self.finish(task, where_am_i(last_topic=self.last_topic))
        m = re.match(r"(?:park|note)[: ]\s*(.+)$", text, re.I)
        if m:
            from app.services.focus import park
            park(m.group(1))
            return self.finish(task, f"Parked: {m.group(1).strip()} — saved, "
                               "not lost. Say 'parked' to see it anytime.")
        if intent_of(text) == "status":
            # Where/status from self operations (Deo 2026-12-27):
            # identity, place, focus, instructions, house, RAG
            # documents, LLM rungs, registered apps — local,
            # cited to her own operations, zero internet.
            from app.services.dee_self import status_plain
            self.step(task, "DeoistHost (Dee)",
                      "status from self/RAG operations, no internet",
                      "done", 90)
            task["self_status"] = True
            return self.finish(task, status_plain(
                last_topic=self.last_topic,
                registered=sorted(
                    (self.comms.state.get("concierges") or {}).keys())))
        if intent_of(text) == "board":
            return self.board_reply(
                task, referential=bool(re.search(
                    r"see|\bse\b|where are", low)))
        # Follow-up fragment carries the topic (Denise 2026-12-25):
        # "and in Brooklyn?" after a Queens rent search searches the
        # rent topic in Brooklyn, not the literal fragment.
        m = re.match(r"(?:and\s+|what about\s+|how about\s+)(.+?)\??$",
                     text, re.I)
        if m and self.last_topic and len(text.split()) <= 6:
            frag = m.group(1).strip(" ?.")
            query = f"{self.last_topic} {frag}"
            return self.ask_before_search(
                task, query,
                f"I carried the topic forward from "
                f"'{self.last_topic}' into '{frag}', Deo — "
                "topical, and still your call on the internet.")
        if low.strip(" ?.!") in ("parked", "parked thoughts", "parking lot"):
            from app.services.focus import load
            items = load().get("parked") or []
            return self.finish(task, ("Parked thoughts: " + "; ".join(items))
                               if items else "Nothing parked, Deo. Clear head, main thread.")
        # Self-awareness (Deo 2026-12-25): INSTRUCTIONS.md is HER
        # instructions; she knows/names/lists/reads her own files
        # and system files, cited, first person — never searched,
        # never canned. Identity asks land here too.
        from app.services.dee_self import (analyse_answer,
                                           analyse_build,
                                           is_analyse_question,
                                           is_files_question,
                                           is_self_question,
                                           read_own_file, self_answer,
                                           self_map, self_map_plain)
        if is_analyse_question(text):
            task["self_analysis"] = analyse_build(text)
            self.step(task, "DeoistHost (Dee)",
                      "self-analysis in theory: cited evidence, "
                      "ranked proposals, no self-edit", "done", 90)
            return self.finish(task, analyse_answer(text),
                               app="DeoistHost (Dee)")
        m = re.match(r"(?:read|show|open)\s+your\s+(?:own\s+)?"
                     r"(?:file\s+)?(\S+)$", text, re.I)
        if m and not re.search(r"\binstructions?\b", m.group(1), re.I):
            r = read_own_file(m.group(1))
            self.step(task, "DeoistHost (Dee)",
                      f"read own file {m.group(1)}", "done", 90)
            return self.finish(task, r["plain"] + (
                "\n" + r["content"] if r.get("content") else ""),
                app="DeoistHost (Dee)", ok=r["ok"])
        if is_files_question(text) or re.search(
                r"\b(list|name|show)\b.*\byour (own )?"
                r"(files?|system files?)\b|\byour (own )?"
                r"(files?|system files?)\b|\bself[- ]?map\b", low):
            task["self_map"] = self_map()
            self.step(task, "DeoistHost (Dee)",
                      "self-map: own files + system files", "done", 90)
            return self.finish(task, self_map_plain(),
                               app="DeoistHost (Dee)")
        if is_self_question(text) or re.search(
                r"\bwho are you\b|\bwhat are you\b|\byour name\b", low):
            self.step(task, "DeoistHost (Dee)",
                      "self: answered from own INSTRUCTIONS.md, cited",
                      "done", 90)
            return self.finish(task, self_answer(text),
                               app="DeoistHost (Dee)")
        _chat = smalltalk_reply(text)
        if _chat and (_chat.startswith("Yes, Deo — I hear you")
                      or _chat.startswith("Yes — with your confirm")
                      or _chat.startswith("Search what")):
            return self.finish(task, _chat, app="DeoistHost (Dee)")
        if intent_of(text) == "capabilities" and _chat:
            # Compound capabilities beats search fallback (Denise Q3).
            # Routes named != apps reachable: say plainly when none
            # is registered right now (Denise no-key flag).
            self.step(task, "DeoistHost (Dee)", "capabilities from own registry", "done", 90)
            registered = sorted((self.comms.state.get("concierges") or {}).keys())
            if registered:
                _chat += (" Registered with me right now: "
                          + ", ".join(registered) + ".")
            else:
                _chat += (" Honest state: no PocketPro app is registered "
                          "with me right now — those are routes I can "
                          "reach once an app is running and registered, "
                          "not apps answering this minute.")
            return self.finish(task, _chat, app="DeoistHost (Dee)")
        # Dee reaches her own functions from chat (typed=voice=tap).
        m = re.match(r"list files(?: in (\w+))?$", low.strip(" ."))
        if m:
            try:
                r = self.list_files(m.group(1) or "PocketProRoot", ".")
                return self.finish(task, r["plain"] + " " + ", ".join(r["files"][:40]))
            except Exception as e:
                return self.finish(task, f"List refused plainly: {e}", ok=False)
        m = re.match(r"read file (\S+)(?: in (\w+))?$", text, re.I)
        if m:
            try:
                r = self.read_file(m.group(2) or "PocketProRoot", m.group(1))
                return self.finish(task, r["plain"] + "\n" + r["content"][:3000])
            except Exception as e:
                return self.finish(task, f"Read refused plainly: {e}", ok=False)
        if low.strip(" .") in ("run git status", "git status"):
            return self.run(task, "PocketProRoot", ["git", "status", "--short"])
        # Local files + fill-from-search, straight from chat (main IO).
        confirmed = bool(re.search(r"\bconfirm\b", low))
        m = re.match(r"(?:confirm\s+)?search(?:\s+online)?(?:\s+for)?\s+(.+?)\s+and\s+"
                     r"(?:fill|save(?:\s+to)?|write(?:\s+to)?)\s+(?:document|file)\s+"
                     r"(\S+)(?:\s+in\s+(\w+))?$", text, re.I)
        if m:
            return self.fill_document_from_search(
                task, m.group(1).strip(), m.group(3) or "PocketProRoot",
                m.group(2), confirmed=confirmed)
        m = re.match(r"(?:confirm\s+)?fill\s+(\S+)(?:\s+in\s+(\w+))?\s+"
                     r"(?:from|with)\s+(?:online\s+)?search(?:\s+for)?\s+(.+)$",
                     text, re.I)
        if m:
            return self.fill_document_from_search(
                task, m.group(3).strip(), m.group(2) or "PocketProRoot",
                m.group(1), confirmed=confirmed)
        m = re.match(r"(?:confirm\s+)?(add|create|edit|delete|remove)\s+"
                     r"(?:file|document)\s+(\S+)(?:\s+in\s+(\w+))?"
                     r"(?:\s*:\s*(.+))?$", text, re.I)
        if m:
            action = {"create": "add", "remove": "delete"}.get(
                m.group(1).lower(), m.group(1).lower())
            return self.file_op(task, action, m.group(3) or "PocketProRoot",
                                m.group(2), m.group(4) or "",
                                confirmed=confirmed)
        m = re.match(r"undo\s+(\S+)\s+(\S+)(?:\s+in\s+(\w+))?$", text, re.I)
        if m:
            try:
                r = self.admin.undo(m.group(1), m.group(3) or "PocketProRoot",
                                    m.group(2))
            except Exception as e:
                return self.finish(task, f"Undo refused plainly: {e}", ok=False)
            self.step(task, "Root admin", f"undo {m.group(2)} from backup "
                      f"{m.group(1)}, ledger chain {r['ledger']['chain']}",
                      "done", 90)
            return self.finish(task, r["plain"])
        m = re.match(r"(?:start|launch|open|run)\s+(.+?)(?:\s+app)?$", text, re.I)
        if m and not low.startswith("run git"):
            app = self._app_name(m.group(1))
            if app:
                return self.plan_start(task, app)
        if re.search(r"\b(scan|ingest|add document|upload document)\b", low) and \
           ("rag" in low or "document" in low or "scan" in low):
            self.step(task, "DeoistHost (Dee)", "scan prompt: pick camera or file, confirm ingest", "done", 40)
            return self.finish(task, "Say or tap Scan document: point the camera or pick a file, "
                               "check the preview, then Confirm scan into RAG. I OCR images when "
                               "OCR is available and ingest text into the RAG store — nothing "
                               "ingests without your confirm.")
        m = re.match(r"(?:ask|tell)\s+(\w+)\s*[:\-]?\s+(.*)", text, re.I)
        if m:
            names = {a.lower(): a for a, _ in CAPABILITY_ROUTES}
            app = names.get(m.group(1).lower())
            if app:
                return self.ask_app(task, app, m.group(2))
        if re.search(r"\b(search|find|look for|show)\b.*\b(md|markdown|instructions?|readme)\b", low) or \
           re.fullmatch(r"(md|markdown|instructions?)", low.strip(" ?.!" )):
            known = ["INSTRUCTIONS.md", "README.md", "BUILD_CHECKLIST.md",
                     "CHANGELOG.md", "SECURITY.md"]
            try:
                names = self.list_files("PocketProRoot", ".")["files"]
                mds = [n for n in names if n.lower().endswith(".md")] or known
            except Exception:
                mds = known
            self.step(task, "DeoistHost (Dee)", "search MD instruction files", "done", 90)
            return self.finish(task, "My instruction MD files, Deo: " +
                               ", ".join(mds) + ". Say read file " + mds[0] +
                               " and I'll read it back here — no internet "
                               "search needed for my own instructions.")
        if wants_internet(text):
            query = re.sub(
                r"^(search internet( for)?|search( for)?|google|"
                r"find|look up)\s+", "", text, flags=re.I)
            query = re.sub(
                r"\s+(on the internet|online|on the web|on google)$",
                "", query, flags=re.I).strip(" ?.") or text
            return self.resource_fallback(
                task, query,
                "You asked me to find it on the internet, so I "
                "went to current evidence and inferred only from "
                "what came back cited.")
        if "dashboard" in low or "single auth" in low or "auth status" in low or low.strip() in ("apps", "builds", "list apps", "init"):
            from app.services.app_dashboard import dashboard
            from app.services.single_auth import DeeApiClient
            dash = dashboard(http=lambda u: _http_json(u, timeout=1),
                             registered=self.comms.state.get("concierges", {}),
                             auth_client=DeeApiClient(
                                 http=lambda u, pl=None, headers=None:
                                 _auth_http(u, pl, headers, timeout=1)))
            self.step(task, "DeoistHost (Dee)", "init dashboard + single auth: apps by port, identity-checked, Dee API access probed", "done", 90)
            task["dashboard"] = dash
            lines = [dash["plain"], dash["single_auth"]["plain"]] + [
                f"- {a['name']} ports {a['ports']} {a['status']} "
                f"single-auth: {a['auth_status']} API: {a['api_base']} "
                f"View app: {a['view_url']} ({a['auth_plain']})"
                for a in dash["apps"]]
            return self.finish(task, "\n".join(lines))
        if "pillar" in low or "design pattern" in low or "architecture" in low:
            from app.services.design_pillars import plain_summary, pillars_payload
            self.step(task, "DeoistHost (Dee)", "design pillars: agentic + structural patterns mapped to Root/Dee/timeline", "done", 90)
            task["design_pillars"] = pillars_payload()
            return self.finish(task, plain_summary())
        if "snapshot" in low or "dojo" in low:
            snap = self.admin.snapshot()
            self.last_shown = {"kind": "snapshot", "projects": snap["projects"]}
            self.step(task, "DeoistHost (Dee)", "dojo builds snapshot", "done", 90)
            task["snapshot"] = snap
            return self.finish(task, snap["plain"] + "\n" + "\n".join(
                f"• {p['name']} · main {p['main']} · {p.get('status', '')}"
                for p in snap["projects"]))
        chat = smalltalk_reply(text)
        if chat:
            # Conversation first: Dee talks back herself, friendly and
            # helpful, instead of dumping search results or no-key setup.
            self.step(task, "DeoistHost (Dee)", "conversation", "done", 90)
            return self.finish(task, chat, app="DeoistHost (Dee)")
        app = route_app(text)
        if app and app != "PocketProRoot":
            return self.ask_app(task, app, text)
        # RAG operations first (Deo 2026-12-27): ingested
        # documents settle it locally before LLM or internet.
        _rag_hit = self._local_rag_answer(text)
        if _rag_hit:
            self.step(task, "Root RAG",
                      "answered from ingested documents, cited",
                      "done", 90)
            task["provider"] = "rag"
            task["internal_attribution"] = "rag"
            self.last_topic = _topic_of(text)
            return self.finish(task, _rag_hit[0],
                               app="DeoistHost (Dee)")
        # General chat/discussion: Dee answers via the LLM chain,
        # attributed to the rung that answered. No key -> honest setup.
        self.step(task, "DeoistHost (Dee)", "asking LLM chain free-first (Ollama → Groq → Gemini paid fallback)", "running", 40)
        try:
            prompt = text
            if self.history:
                prompt = ("Recent conversation (oldest first):\n" +
                          "\n".join(f"{h['role']}: {h['text']}" for h in self.history[-6:]) +
                          f"\nuser: {text}")
            from app.services.dee_self import self_digest
            if self.llm is not None:
                text_out, provider = self.llm(
                    DEE_SYSTEM_PROMPT + self_digest() + "\n\n" + prompt)
            else:
                from app.services.chain_llm import ChainLLM
                text_out, provider = ChainLLM.generate(
                    prompt,
                    system_prompt=DEE_SYSTEM_PROMPT + self_digest(),
                    task="general")
        except Exception as exc:
            text_out, provider = None, None
            self.step(task, "DeoistHost (Dee)", f"LLM chain error: {exc}", "done", 60)
        if text_out:
            from app.services.resource_search import looks_like_unknown
            if looks_like_unknown(text_out):
                # Local evidence did not settle it: ASK before
                # internet (Deo 2026-12-27), never search unasked
                # and never open with "I don't know". Provider +
                # trace ride along so talk and status agree.
                from app.services.chain_llm import ChainLLM as _C2
                return self.ask_before_search(
                    task, text,
                    f"From my side, Deo, my documents and local "
                    f"evidence via {provider} don't settle that "
                    "one yet — unknown, not a no.",
                    provider=provider, llm_trace=list(_C2.last_trace))
            self.step(task, provider or "LLM", "answered via LLM chain", "done", 90)
            task["provider"] = provider
            from app.services.chain_llm import ChainLLM as _C
            task["llm_trace"] = list(_C.last_trace)
            task["internal_attribution"] = provider
            self.last_topic = _topic_of(text)
            return self.finish(task, text_out, app="DeoistHost (Dee)")
        from app.services.chain_llm import ChainLLM
        # Boiled-down why (Denise LLM flag): one honest line, trace
        # on the chip + /api/llm/status — not the full setup wall
        # and route list on every search turn.
        return self.ask_before_search(
            task, text,
            "From my side, Deo, no LLM answered and my local "
            "evidence doesn't settle that one — I won't fake an "
            "answer, and I won't search unasked either. (Chain "
            "trace is on the chip and /api/llm/status.)",
            provider=None, llm_trace=list(ChainLLM.last_trace))

    # --- voice: start apps + scan into RAG (confirm-gated) ----------
    def _app_name(self, raw):
        key = re.sub(r"[^a-z]", "", str(raw).lower())
        names = {re.sub(r"[^a-z]", "", p["name"].lower()): p["name"]
                 for p in self.admin.projects}
        names.update({re.sub(r"[^a-z]", "", a.lower()): a for a, _ in CAPABILITY_ROUTES})
        names.update({"root": "PocketProRoot", "media": "PocketProMedia",
                      "re": "PocketProRE", "ws": "PocketProWS", "sba": "PocketProSBA",
                      "nygames": "PocketProNYGames", "games": "PocketProNYGames"})
        return names.get(key)

    def plan_start(self, task, app):
        proj = next((p for p in self.admin.projects if p["name"] == app),
                    {"name": app, "path": f"D:/2026build/{app}"})
        self.step(task, "DeoistHost (Dee)", f"plan start {app}: {' '.join(START_COMMAND)} in {proj['path']}",
                  "done", 40)
        self.pending_confirm = {"action": "start", "app": app}
        task.update(status="awaiting-confirm", confirm={"action": "start", "app": app,
                    "command": START_COMMAND, "cwd": proj["path"]},
                    next_step="say confirm, or tap Confirm start — just that one thing")
        reply = (f"Ready to start {app}: Git Bash, cd \"{proj['path']}\", ./start.sh --build. "
                 "Say 'confirm start' or tap Confirm start — nothing runs without your confirm.")
        task.update(reply=reply, app="DeoistHost (Dee)",
                    new_info=True, always_infers=False, inference="")
        self.comms.message(task["thread_id"], "DeoistHost (Dee)", task["reply"])
        return task

    def start_app(self, app, confirmed=False):
        task = self.new_task(f"start {app}")
        name = self._app_name(app) or app
        if not confirmed:
            return self.plan_start(task, name)
        proj, cwd = self.admin.resolve(name, ".")
        self.step(task, "DeoistHost (Dee)", f"starting {name} (confirmed)", "running", 30)
        if not os.path.isdir(cwd):
            return self.finish(task, f"Plain: {cwd} not found on this machine. "
                               f"Git Bash there: ./start.sh --build", ok=False)
        try:
            p = subprocess.Popen(START_COMMAND, cwd=cwd,
                                 stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        except Exception as e:
            return self.finish(task, f"Start failed plainly ({e}). Git Bash, cd \"{cwd}\", "
                               "./start.sh --build", ok=False)
        self.step(task, name, f"start command launched, pid {p.pid}, watch its terminal for ready URL",
                  "done", 90)
        return self.finish(task, f"{name} start launched (pid {p.pid}). Its start.sh resolves "
                           "ports +1 and prints the ready URL — identity-check before trusting a tab.",
                           app=name)

    def scan_ingest(self, filename, data, confirmed=False, processor=None, rag=None, ocr=None):
        """Camera/file scan -> OCR/text -> RAG chunks. Confirm required."""
        task = self.new_task(f"scan {filename} into RAG")
        if not confirmed:
            task.update(status="awaiting-confirm",
                        reply=f"Preview {filename} ({len(data)} bytes). "
                        "Tap Confirm scan into RAG to ingest — nothing stored yet.",
                        new_info=True, always_infers=False, inference="",
                        next_step="tap Confirm scan into RAG, or pick another file")
            return task
        self.step(task, "DeoistHost (Dee)", f"scan received {filename}", "running", 25)
        ext = os.path.splitext(str(filename))[1].lower()
        text = ""
        if ext in (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tiff"):
            ocr = ocr or self._ocr
            try:
                text = ocr(data) or ""
            except Exception as e:
                return self.finish(task, f"OCR unavailable plainly ({e}). Pick a text/PDF file, "
                                   "or install tesseract — no text faked, nothing ingested.", ok=False)
            if not text.strip():
                return self.finish(task, "OCR found no readable text in that image. "
                                   "Retake closer/flat — nothing ingested.", ok=False)
            self.step(task, "Root OCR", f"read {len(text)} chars from image", "done", 60)
            chunks = [{"content": text[i:i+1000]} for i in range(0, len(text), 1000)]
        else:
            import tempfile
            with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as f:
                f.write(data); path = f.name
            try:
                if processor is None:
                    from app.services.document_processor import DocumentProcessor
                    processor = DocumentProcessor()
                chunks = processor.process_document(path)
            finally:
                os.unlink(path)
            self.step(task, "Root RAG", f"extracted {len(chunks)} chunks", "done", 60)
        if rag is None:
            from app.api.routes import get_rag_manager
            rag = get_rag_manager()
        from app.services.dee_self import is_self_doc
        mine = is_self_doc(filename)
        for i, chunk in enumerate(chunks):
            meta = {"source": filename, "chunk_id": i,
                    "total_chunks": len(chunks), "via": "concierge-scan"}
            if mine:
                # Her own instructions, tagged as hers — not an
                # anonymous document (Deo 2026-12-25).
                meta.update(role="dee-instructions",
                            owner="DeoistHost (Dee)")
            rag.store_document_chunk(content=chunk["content"],
                                     metadata=meta)
        self.step(task, "Root RAG", f"ingested {len(chunks)} chunks from {filename}", "done", 95)
        if mine:
            return self.finish(
                task, f"Those are my instructions now, Deo — "
                f"{filename} ingested as mine ({len(chunks)} chunks, "
                "tagged dee-instructions). Ask me who I am or what "
                "my instructions say and I'll answer from them, cited.")
        return self.finish(task, f"Scanned {filename} into RAG: {len(chunks)} chunks stored. "
                           "Ask me about it in the thread.")

    def _ocr(self, data):
        try:
            import io, pytesseract
            from PIL import Image
        except ImportError as e:
            raise RuntimeError("pytesseract/Pillow not installed") from e
        return pytesseract.image_to_string(Image.open(io.BytesIO(data)))
