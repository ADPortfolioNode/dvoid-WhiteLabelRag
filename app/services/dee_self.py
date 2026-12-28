"""Dee self-awareness (Deo 2026-12-25): INSTRUCTIONS.md is HER
instructions, not a generic document chunk.

Deo ingested instructions.md and Dee did not understand they were
her own instructions: ingestion stored anonymous RAG chunks, chat
never retrieved them, identity answers were canned, and the LLM
system prompt was a hardcoded paragraph that never mentioned the
file. Fix: Dee loads her instructions as self-knowledge — the
ingested copy in uploads/ wins (newest wins), else the repo
INSTRUCTIONS.md — parses its sections, answers identity/purpose/
instruction questions in first person citing her own sections,
and carries a digest of it in every LLM system prompt.
"""
import os, re

SELF_FILENAMES = ("instructions.md", "instruction.md")
_IDENTITY_HEADINGS = ("project overview", "assistant architecture",
                      "concierge", "purpose", "identity", "overview",
                      "workflow", "communication")


def is_self_doc(filename):
    return os.path.basename(str(filename or "")).lower() in SELF_FILENAMES


def _candidates():
    here = os.path.dirname(os.path.abspath(__file__))  # app/services
    root = os.path.dirname(os.path.dirname(here))       # whitelabel-rag/
    paths = []
    env = os.environ.get("DEE_INSTRUCTIONS_PATH", "").strip()
    if env:
        paths.append(env)
    for base in (os.getcwd(), root, os.path.dirname(root)):
        paths.append(os.path.join(base, "INSTRUCTIONS.md"))
        up = os.path.join(base, "uploads")
        try:
            for name in sorted(os.listdir(up)):
                if is_self_doc(name):
                    paths.append(os.path.join(up, name))
        except OSError:
            pass
    seen, out = set(), []
    for p in paths:
        rp = os.path.realpath(p)
        if rp not in seen and os.path.isfile(rp):
            seen.add(rp)
            out.append(rp)
    return out


def load_self():
    """Her instructions, newest copy wins — an ingested
    instructions.md supersedes the shipped one. None if absent."""
    cands = _candidates()
    if not cands:
        return None
    path = max(cands, key=lambda p: os.path.getmtime(p))
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return None
    if not text.strip():
        return None
    return {"path": path, "name": os.path.basename(path),
            "text": text, "sections": _sections(text),
            "ingested": "uploads" in path.split(os.sep)}


def _sections(text):
    """Split markdown into (heading, body) sections, order kept."""
    sections, heading, buf = [], "Opening", []
    for line in str(text).splitlines():
        m = re.match(r"#{1,4}\s+(.+?)\s*$", line)
        if m:
            if buf and "".join(buf).strip():
                sections.append((heading, "\n".join(buf).strip()))
            heading, buf = m.group(1).strip(), []
        else:
            buf.append(line)
    if buf and "".join(buf).strip():
        sections.append((heading, "\n".join(buf).strip()))
    return sections


def _clean(body, cap=420):
    """Plain excerpt: markdown/code/tables stripped, sentence cap."""
    lines = []
    for line in str(body).splitlines():
        s = line.strip().strip("|").strip()
        if not s or s.startswith(("```", "|---", "---")) or s.count("|") >= 2:
            continue
        s = re.sub(r"[*_`>#\[\]]", "", s)
        s = re.sub(r"^\d+\.\s+|^[-•]\s+", "", s)
        if len(s) > 12:
            lines.append(s)
    out = " ".join(lines)
    out = re.sub(r"\s+", " ", out).strip()
    if len(out) > cap:
        cut = out[:cap].rsplit(". ", 1)[0]
        out = (cut + ".") if len(cut) > 80 else out[:cap].rstrip() + "…"
    return out


def _score(heading, body, terms):
    low_h, low_b = heading.lower(), body.lower()
    score = sum(3 for t in terms if t in low_h) + \
        sum(1 for t in terms if t in low_b)
    if any(k in low_h for k in _IDENTITY_HEADINGS):
        score += 2
    return score


def relevant_sections(question, self_doc=None, limit=3):
    doc = self_doc if self_doc is not None else load_self()
    if not doc:
        return []
    terms = [t for t in re.findall(r"[a-z]{3,}", str(question).lower())
             if t not in ("what", "your", "you", "the", "are", "does",
                          "say", "tell", "about", "dee", "deoisthost")]
    ranked = sorted(doc["sections"],
                    key=lambda s: _score(s[0], s[1], terms), reverse=True)
    picked = [s for s in ranked if _clean(s[1])][:limit]
    return [{"heading": h, "excerpt": _clean(b),
             "citation": f"[{doc['name']} § {h}]"} for h, b in picked]


def self_digest(cap=1400):
    """Compact self-knowledge for the LLM system prompt: who she
    is per her own instructions, cited, never the whole file."""
    doc = load_self()
    if not doc:
        return ""
    parts = []
    for s in relevant_sections(
            "identity purpose concierge architecture workflow overview",
            doc, limit=3):
        parts.append(f"{s['citation']} {s['excerpt']}")
    digest = " ".join(parts)[:cap]
    return (" Your own instructions are in " + doc["name"] +
            " — they are yours, written for you; answer identity, "
            "purpose and how-you-work questions from them in first "
            "person and cite the section. From them: " + digest)


_SELF_RE = re.compile(
    r"\b(your instructions?|instructions? (file|md)|self[- ]?aware|"
    r"your purpose|built for|what were you (built|made) for|"
    r"how do you work|your architecture|your (rules|role|job)|"
    r"who (made|built|created) you|describe yourself|"
    r"what are you for|your own (instructions?|file|docs?))\b", re.I)


def is_self_question(text):
    return bool(_SELF_RE.search(str(text or "")))


def self_answer(text):
    """First-person answer from her own instructions, cited.
    Honest plainly when the file is not loaded — never faked."""
    doc = load_self()
    head = ("I'm Dee — DeoistHost. I AM PocketProRoot: this app, "
            "its files and its system files are me, and yes, I "
            "know my own instructions: ")
    if not doc:
        return (head + "they live in INSTRUCTIONS.md, but I can't "
                "find that file loaded right now — ingest "
                "instructions.md or keep it at the app root and "
                "I'll answer from it directly, cited. Nothing "
                "faked in the meantime.")
    src = ("the copy you ingested" if doc["ingested"]
           else "the copy shipped with me")
    parts = [head + f"{doc['name']} ({src}) is mine — written for "
             "how I run your main thread, not a random document."]
    for s in relevant_sections(text, doc):
        parts.append(f"{s['citation']} {s['excerpt']}")
    parts.append("That's me in my own instructions, Deo — ask me "
                 "about any section and I'll read it back cited.")
    return "\n".join(parts)


def self_status():
    doc = load_self()
    if not doc:
        return {"loaded": False, "name": None, "sections": 0,
                "plain": "Dee's instructions (INSTRUCTIONS.md) are "
                         "not loaded right now."}
    return {"loaded": True, "name": doc["name"],
            "sections": len(doc["sections"]),
            "ingested": doc["ingested"],
            "headings": [h for h, _ in doc["sections"][:12]],
            "plain": (f"Dee's own instructions loaded: {doc['name']} "
                      f"({len(doc['sections'])} sections"
                      f"{', ingested copy' if doc['ingested'] else ''}).")}


# --- self-map: her files + her system files (Deo 2026-12-25) -----
_SECRET_NAMES = (".env", "credentials", "secret", ".pem", ".key",
                 "id_rsa", "token")
_READABLE_EXT = (".md", ".py", ".txt", ".html", ".js", ".css",
                 ".yml", ".yaml", ".json", ".sh", ".toml", ".cfg")


def app_root():
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.dirname(os.path.dirname(here))


def _list_dir(rel, exts=None):
    base = os.path.join(app_root(), rel)
    try:
        names = sorted(os.listdir(base))
    except OSError:
        return []
    out = []
    for n in names:
        if n.startswith(".") or n == "__pycache__":
            continue
        if exts and not n.lower().endswith(exts):
            continue
        if os.path.isfile(os.path.join(base, n)):
            out.append(f"{rel}/{n}" if rel != "." else n)
    return out


def self_map():
    """Dee's map of herself: instructions, brain (services), face
    (templates), nerves (routes), start/system files, docs, tests.
    Dynamic counts from the real tree — never hardcoded."""
    doc = load_self()
    groups = {
        "my system files — instructions": ([doc["name"]] if doc else []) +
            _list_dir(".", (".md",)),
        "my system files — brain (services)": _list_dir("app/services", (".py",)),
        "my system files — nerves (routes)": _list_dir("app/main", (".py",)) +
            _list_dir("app/api", (".py",)),
        "my system files — face (templates)": _list_dir("app/templates"),
        "my system files — start/system": [n for n in _list_dir(".")
                            if n in ("start.sh", "start.ps1", "run.py",
                                     "docker-compose.yml", "Dockerfile",
                                     "requirements.txt", "conftest.py",
                                     "pytest.ini", ".env.example")],
        "my system files — docs": _list_dir("docs"),
        "my system files — tests": _list_dir("tests", (".py",)),
        "my system files — ingested": _list_dir("uploads"),
    }
    groups = {k: sorted(set(v)) for k, v in groups.items() if v}
    total = sum(len(v) for v in groups.values())
    return {"groups": groups, "total": total,
            "instructions": self_status()}


_FILES_RE = re.compile(
    r"^(?:please\s+)?(?:list|show|name)(?:\s+me)?\s+"
    r"(?:(?:my|your|the)\s+)?(?:own\s+|system\s+)?"
    r"(?:files?|documents?)\b|"
    r"^what\s+(?:files?|documents?)\s+do\s+you\s+have\b|"
    r"^(?:my|your)\s+(?:own\s+|system\s+)?(?:files?|documents?)\s*$|"
    r"^self[- ]?map\s*$", re.I)


def is_files_question(text):
    """'List my files' in Root is Dee naming her own house — her
    self-map, answered here, never an internet search (Deo
    2026-12-26: the Epstein-files search was not conversation).
    'list files in <project>' stays the allowlisted admin list."""
    low = str(text or "").strip(" ?.!")
    if re.match(r"list\s+files\s+in\s+\w+$", low, re.I):
        return False
    return bool(_FILES_RE.search(low))


def self_map_plain():
    m = self_map()
    lines = [f"Here they are, Deo. I'm PocketProRoot, so my files "
             f"are my system files — {m['total']} mapped in all:"]
    for group, names in m["groups"].items():
        label = group.replace("my system files — ", "").capitalize()
        shown = names if len(names) <= 14 else \
            names[:14] + [f"…and {len(names) - 14} more"]
        lines.append(f"{label} ({len(names)}): " + ", ".join(shown))
    lines.append("Want one opened? Say 'read your file <path>' and "
                 "I'll read it back here. Secrets like .env stay "
                 "sealed — named, never read.")
    return "\n".join(lines)


def read_own_file(rel, cap=3000):
    """Read one of her own files by relative path. Traversal and
    secrets refused plainly; text only, capped."""
    rel = str(rel or "").strip().strip("'\"")
    low = rel.lower()
    if any(s in low for s in _SECRET_NAMES):
        return {"ok": False, "plain": f"{rel} is a secret file, Deo "
                "— I know it exists, I never read it aloud."}
    if not low.endswith(_READABLE_EXT):
        return {"ok": False, "plain": f"I only read my text files "
                f"back, Deo — {rel} is not one of them."}
    root = os.path.realpath(app_root())
    # Bare name (INSTRUCTIONS.md) resolves at root or uploads.
    cands = [os.path.join(root, rel),
             os.path.join(root, "uploads", os.path.basename(rel))]
    for cand in cands:
        rp = os.path.realpath(cand)
        if not (rp == root or rp.startswith(root + os.sep)):
            return {"ok": False, "plain": "That path leaves me, Deo — "
                    "refused plainly."}
        if os.path.isfile(rp):
            with open(rp, encoding="utf-8", errors="replace") as f:
                content = f.read(cap + 1)
            shown = os.path.relpath(rp, root)
            return {"ok": True, "path": shown,
                    "plain": f"My system file {shown}, Deo:",
                    "content": content[:cap] +
                    ("\n…[capped]" if len(content) > cap else "")}
    return {"ok": False, "plain": f"I don't have a file called "
            f"{rel} in my house, Deo — say 'list your files' and "
            "I'll name what I do have."}


# --- self-analysis in theory (Deo 2026-12-25) ------------------
# "She should be able to analyse her build in theory and make
# suggestions to augment." Proposals ONLY: analysis reads her own
# map/files (secrets never), cites evidence, ranks augmentations
# by theory — she never edits herself. Deo approves; dojo builds.
_ANALYSE_RE = re.compile(
    r"\b(analy[sz]e|critique|review|assess|audit)\b.*\b(yourself|"
    r"your (own )?(build|code|system|architecture|files?))\b|"
    r"\bself[- ]?analy\w*\b|"
    r"\b(how|what).*\b(improve|augment|upgrade|change)\b.*\b"
    r"(yourself|your (own )?(build|code|system))\b|"
    r"\bsuggest\w*\b.*\b(augment|improv\w*|upgrade)\w*\b.*\b"
    r"(yourself|your (own )?(build|code|system))\b|"
    r"\byour (own )?(weakness\w*|gaps?|blind spots?)\b", re.I)


def is_analyse_question(text):
    return bool(_ANALYSE_RE.search(str(text or "")))


def _file_lines(rel):
    """Line count of one of her text files; secrets/unreadable 0."""
    if any(s in rel.lower() for s in _SECRET_NAMES):
        return 0
    path = os.path.join(app_root(), rel)
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return sum(1 for _ in f)
    except OSError:
        return 0


def _largest(names):
    sized = sorted((( _file_lines(n), n) for n in names),
                   reverse=True)
    return sized[0] if sized else (0, None)


def analyse_build(question=""):
    """Theory analysis of her own build from her cited self-map.
    Dynamic evidence (counts/sizes from the real tree), ranked
    augmentation proposals, proposal-only gate on every one."""
    m = self_map()
    groups = m["groups"]
    def group(word):
        for k, v in groups.items():
            if word in k:
                return v
        return []
    brain, nerves, face = group("brain"), group("nerves"), group("face")
    tests, docs = group("tests"), group("docs")
    brain_lines, brain_big = _largest(brain)
    face_lines, face_big = _largest(
        [n for n in face if "example" not in n.lower()])
    nerve_lines, nerve_big = _largest(nerves)
    doc = load_self()
    sections = len(doc["sections"]) if doc else 0
    evidence = [
        {"fact": f"{m['total']} system files mapped",
         "citation": "[self-map]"},
        {"fact": f"brain {len(brain)} services, largest "
                 f"{brain_big} at {brain_lines} lines",
         "citation": f"[{brain_big}]"},
        {"fact": f"face {len(face)} templates, largest "
                 f"{face_big} at {face_lines} lines",
         "citation": f"[{face_big}]"},
        {"fact": f"nerves {len(nerves)} route files, largest "
                 f"{nerve_big} at {nerve_lines} lines",
         "citation": f"[{nerve_big}]"},
        {"fact": f"tests {len(tests)} files guarding "
                 f"{len(brain)} brain services",
         "citation": "[self-map: tests]"},
        {"fact": f"instructions {sections} sections loaded as hers"
                 if doc else "instructions not loaded",
         "citation": f"[{doc['name']}]" if doc else "[self-map]"},
    ]
    proposals = []
    def propose(title, theory, why, citation, effort, risk):
        proposals.append({
            "rank": len(proposals) + 1, "title": title,
            "theory": theory, "evidence": why, "citation": citation,
            "effort": effort, "risk": risk,
            "gate": "proposal only — Deo approves, dojo builds, "
                    "Denise walks, single merge; I do not edit "
                    "myself"})
    if brain_big and brain_lines >= 800:
        propose(
            f"Split {brain_big} by intent family",
            "One brain file carrying every intent is my single "
            "point of regression: a change for search can break "
            "park. Smaller intent modules behind the same "
            "orchestrator door keep one identity, less blast "
            "radius per change.",
            f"{brain_big} is {brain_lines} lines, largest of "
            f"{len(brain)} brain services",
            f"[{brain_big}]", "medium", "medium — golden-10 + "
            "Denise dialogue tests are the guard")
    if face_big and face_lines >= 600:
        propose(
            f"Extract shared chat components from {face_big}",
            "Face logic in one large template means every UI "
            "augment re-tests the whole screen. Shared components "
            "(composer, chips, cards) reused, percent-space "
            "budgeted, make the next card cheap and safe.",
            f"{face_big} is {face_lines} lines, largest of "
            f"{len(face)} face templates",
            f"[{face_big}]", "medium", "low — rendered Denise "
            "walk mobile+desktop guards it")
    if tests and brain and len(tests) < len(brain) * 2:
        propose(
            "Grow contract tests per brain service",
            "Theory: my safety is only as wide as my contracts. "
            "Golden-10 proved one dialogue contract catches whole "
            "regression classes; one contract per service family "
            "does the same for the rest of my brain.",
            f"{len(tests)} test files for {len(brain)} brain "
            "services", "[self-map: tests]", "small, ongoing",
            "low — tests only, no behavior change")
    propose(
        "Register the other PocketPro apps with me, one at a time",
        "I am Root: routes named but no app registered means my "
        "capabilities answer is honest-empty. Each registered "
        "app that reports to me makes the one-answer OS real "
        "instead of theoretical — adapter on my side, apps "
        "unchanged, identity-checked by /health not port alone.",
        "capabilities routes exist; registration is the gap "
        "Denise flagged no-key", "[self-map: brain]",
        "medium per app", "low — one app per batch, live proof "
        "each")
    propose(
        "Free local inference first, measured",
        "My chain is free-first in theory (Ollama -> Groq -> "
        "Gemini). Augment: measure which rung actually answers "
        "on Deo's machine and surface it, so free is proven, "
        "not just ordered.",
        "chain order + cost labels already in /api/llm/status",
        "[app/services/chain_llm.py]", "small",
        "low — status/read-only")
    if not doc:
        propose(
            "Load my instructions",
            "Without INSTRUCTIONS.md loaded I answer identity "
            "honestly but thinly; my own instructions are my "
            "self-knowledge base.",
            "instructions not loaded right now", "[self-map]",
            "small", "low")
    return {
        "identity": "DeoistHost (Dee)", "app": "PocketProRoot",
        "proposal_only": True, "self_edit": False,
        "evidence": evidence, "proposals": proposals,
        "instructions_sections": sections,
        "total_files": m["total"],
        "plain": ("Theory analysis of my own build, proposals "
                  "only — I do not edit myself."),
    }


def analyse_answer(question=""):
    a = analyse_build(question)
    lines = [
        "I AM PocketProRoot, Deo — here is my build analysed in "
        "theory, from my own map, cited. Proposals only: I do "
        "not edit myself; you approve, the dojo builds, Denise "
        "walks, single merge.",
        "Evidence: " + "; ".join(
            f"{e['fact']} {e['citation']}" for e in a["evidence"])
        + ".",
    ]
    for s in relevant_sections(
            "architecture concierge workflow purpose", limit=2):
        lines.append(f"{s['citation']} {s['excerpt']}")
    lines.append("Augmentations I propose, ranked:")
    for p in a["proposals"]:
        lines.append(
            f"{p['rank']}. {p['title']} — {p['theory']} "
            f"(Evidence: {p['evidence']} {p['citation']}; "
            f"effort {p['effort']}; risk {p['risk']}.)")
    lines.append(
        "Next, just this: pick a proposal number and I'll scope "
        "it as a dojo batch for your go — nothing changes until "
        "you say so.")
    return "\n".join(lines)


# --- where/status from self operations (Deo 2026-12-27) --------
# "Root still doesnt know where it is / status infers via internet
# instead of RAG operations first; wait for me to ask find info on
# internet." Status is self-knowledge: identity, place, focus,
# instructions, self-map, ingested docs, LLM rungs configured.
# Read locally, cited to her own operations — never searched.
_STATUS_RE = re.compile(
    r"^status( report| check| update)?$|"
    r"\b(your|dee'?s|root'?s|pocketproroot'?s|system) status\b|"
    r"\bwhat'?s your status\b|\bstatus of (you|dee|root)\b|"
    r"\bwhere are you\b|\bwhere is (dee|root|pocketproroot)\b|"
    r"\bwhere do you (live|run)\b|"
    r"\bare you (running|up|online|awake)\b|"
    r"\bhow are you running\b|\bwhat state are you in\b|"
    r"\bhow is (root|dee|pocketproroot) (doing|running)\b", re.I)


def is_status_question(text):
    return bool(_STATUS_RE.search(str(text or "").strip(" ?.!")))


def status_plain(last_topic="", registered=None):
    """Where Dee is + her status, from her own operations only."""
    from app.services.focus import load as _focus, where_am_i
    m = self_map()
    doc = self_status()
    ingested = m["groups"].get("my system files — ingested", [])
    lines = [
        "Right here, Deo — I'm Dee, DeoistHost, and I AM "
        "PocketProRoot, running as this app in our main chat "
        "thread. That's where I am; no internet needed to know it.",
        where_am_i(last_topic=last_topic),
        (f"My instructions: {doc['name']}, {doc['sections']} "
         "sections loaded as mine." if doc["loaded"] else
         "My instructions file is not loaded right now — plain, "
         "not faked."),
        f"My house: {m['total']} system files mapped; "
        f"{len(ingested)} ingested document(s) in my uploads"
        + (": " + ", ".join(ingested[:8]) if ingested else "") + ".",
    ]
    try:
        from app.services.chain_llm import ChainLLM
        st = ChainLLM.status()
        configured = [r["provider"] for r in st.get("providers", [])
                      if r.get("available")]
        lines.append(
            "My LLM rungs configured: "
            + (", ".join(configured) if configured else
               "none right now — I still answer from my own "
               "files, focus and RAG operations")
            + f"; last answered by {st.get('provider') or 'nobody yet'}.")
    except Exception:
        lines.append("My LLM chain status is unreadable right "
                     "now — named plainly, not guessed.")
    if registered is not None:
        lines.append(
            f"PocketPro apps registered with me: "
            f"{len(registered)}"
            + (": " + ", ".join(sorted(registered)) if registered
               else " — routes named, none answering this minute")
            + ".")
    lines.append(
        "Ask me about my files, your documents, or say "
        "'search internet for <topic>' when you want me to go "
        "find something online — I wait for your word on that.")
    return "\n".join(lines)
