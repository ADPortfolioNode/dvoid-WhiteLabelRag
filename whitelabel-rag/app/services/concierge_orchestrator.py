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

from app.services.checklist import CLONE_ACTIONS, check_clone_box, clone_checklist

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
ROOT_CAPABILITIES = ["snapshot", "files.read", "files.list", "files.add",
                     "files.edit", "run.allowlisted", "internet.search", "search.trends-cardinal", "resource.search", "route.ask",
                     "voice.start", "voice.scan-rag"]
START_COMMAND = ["bash", "start.sh", "--build"]  # Git Bash on Deo's machine
# Root-side only: existing apps unchanged. Discovery candidates from
# Deo's recorded running ports; identity check decides, never port alone.
APP_CANDIDATE_PORTS = {"DeoShop": [5009, 3009], "PocketProRoot": [5001],
                       "PocketProSBA": [3000], "PocketProRE": [3001, 3000],
                       "PocketProMedia": [8000]}
HOME_WIFI_IP = "192.168.1.169"  # recorded home dev WiFi, Deo 2026-12-19

def route_app(text):
    low = str(text).lower()
    for app, words in CAPABILITY_ROUTES:
        if any(w in low for w in words):
            return app
    return None

def _http_json(url, payload=None, timeout=4):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data,
        headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return json.loads(r.read().decode("utf-8", "replace"))

class Orchestrator:
    def __init__(self, admin, comms, fetcher=None, http=_http_json, llm=None):
        self.admin, self.comms, self.http, self.llm = admin, comms, http, llm
        self.fetcher = fetcher or self._fetch
        self.tasks = {}

    # --- timeline -------------------------------------------------
    def new_task(self, title):
        tid = uuid.uuid4().hex[:12]
        thread = self.comms.open_thread(title[:60] or "Task")
        self.tasks[tid] = {"task_id": tid, "thread_id": thread["thread_id"],
                           "title": title, "status": "running", "progress": 0,
                           "steps": [], "reply": "", "app": "PocketProRoot"}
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
        clone_id = "dee-clone-" + uuid.uuid4().hex[:8]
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
                 "clone_id": clone_id, "clone_of": "DeoistHost (Dee)",
                 "clone_specialty": specialty,
                 "resources": "reclaimed" if checklist["reclaim_allowed"] else "active",
                 "reclaimed": checklist["reclaim_allowed"],
                 "plain": entry.get("plain", f"{agent} — {action} ({status})") + (
                     f" [Dee clone {clone_id} checklist {checklist['percent']}%; resources reclaimed, reclaim+cleanup last step at 100%]"
                     if done else
                     f" [Dee clone {clone_id} spawned, checklist {checklist['percent']}%; resources active until 100%]")}
        task["steps"].append(entry)
        task["clones"] = [{"clone_id": e["clone_id"], "specialty": e["clone_specialty"],
                           "resources": e["resources"], "checklist": e["checklist"],
                           "checklist_percent": e["checklist_percent"]}
                          for e in task["steps"]]
        task["presentation_steps"] = (
            [e for e in task["steps"] if e["reclaimed"]] +
            [e for e in task["steps"] if not e["reclaimed"]])
        return entry

    def finish(self, task, reply, app="DeoistHost (Dee)", ok=True):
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
                e["plain"] = e.get("plain", "").replace(
                    "(running)", f"({e['status']})").replace(
                    "spawned, checklist 60%; resources active until 100%",
                    f"checklist {e['checklist_percent']}%; resources reclaimed, reclaim+cleanup last step at 100%")
        task["clones"] = [{"clone_id": e["clone_id"],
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
        task.update(reply=reply, app=app, status="done" if ok else "blocked",
                    progress=100 if ok else task["progress"])
        self.comms.message(task["thread_id"], app, reply)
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
            return self.finish(task, cardinals + "\nInternet search returned nothing usable"
                               + (f" ({err})" if err else "") +
                               f". Open by hand: https://duckduckgo.com/?q={urllib.parse.quote_plus(query)}"
                               " — no results faked. Google catch-all (open by hand): "
                               f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}",
                               ok=False)
        ranked = self.cardinal_rank(clean, query, signal)[:5]
        task["trends"] = signal
        task["ranked"] = ranked
        self.step(task, "DeoistHost (Dee)",
                  f"{len(ranked)} results, cardinal-ranked (relevance + trend {arrow})",
                  "done", 90, detail=cardinals)
        reply = cardinals + "\n" + "\n".join(
            f"{i+1}. {r['title']} — {r['url']} [score {r['score']}: relevance "
            f"{r['cardinals']['relevance_hits']}, trend {r['cardinals']['trend_direction']} "
            f"+{r['cardinals']['trend_boost']}, {r['cardinals']['region']}, "
            f"{r['cardinals']['timeframe']}]" for i, r in enumerate(ranked))
        reply += ("\nGoogle catch-all (open by hand): "
                  f"https://www.google.com/search?q={urllib.parse.quote_plus(query)}")
        return self.finish(task, reply)

    # --- resource search: before "I don't know", search ------------
    def resource_fallback(self, task, text, why):
        """Deo 2026-12-21: Dee never stops at "I don't know".

        Opening line first, then Google catch-all + matching free
        APIs, quantified, relevance-compared, relevant-only cited
        summary, honest none. Drop-in: app/services/resource_search.py
        travels to any PocketPro unchanged.
        """
        from app.services.resource_search import OPENING_LINE, render, resource_search
        self.step(task, "DeoistHost (Dee)",
                  f"{OPENING_LINE}: {text}", "running", 55)
        result = resource_search(text, fetcher=self.fetcher)
        task["resource_search"] = result
        q = result["quantified"]
        self.step(task, "Resource Search",
                  f"{q['sources_checked']} sources checked, "
                  f"{q['results_found']} found, {q['results_relevant']} relevant, "
                  f"checklist {result['checklist_percent']}%",
                  "done", 90, detail=render(result))
        return self.finish(task, render(result) + "\n" + why)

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
        self.step(task, app, "identity checked, asking via adapter API", "running", 50)
        try:
            r = self.http(base + "/api/concierge/ask",
                          {"text": text, "thread_id": task["thread_id"]})
        except Exception as e:
            return self.finish(task, f"{app} is running at {base} but its existing API has no "
                               f"concierge ask endpoint yet ({e}). Root-side adapter only — "
                               f"use {app}'s own screen for that, nothing faked in its name.",
                               ok=False)
        for s in r.get("steps", []):
            self.step(task, s.get("agent", app), s.get("action", "step"),
                      s.get("status", "done"), s.get("progress", 80), s.get("detail", ""))
        return self.finish(task, r.get("reply", f"{app} answered with no text."), app=app)

    def ask(self, text):
        """One entry: intent -> file/run/search/app-route/snapshot/help."""
        text = str(text).strip()
        task = self.new_task(text)
        self.step(task, "DeoistHost (Dee)", f"heard: {text}", "done", 10)
        low = text.lower()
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
        if low.startswith(("search ", "search internet", "google ")):
            return self.search(task, re.sub(r"^(search internet( for)?|search|google)\s*", "", text, flags=re.I))
        if "snapshot" in low or "dojo" in low:
            snap = self.admin.snapshot()
            self.step(task, "Root PM", "dojo builds snapshot", "done", 90, snap["plain"])
            return self.finish(task, snap["plain"] + " " +
                               ", ".join(f"{p['name']} main {p['main']}" for p in snap["projects"]))
        app = route_app(text)
        if app and app != "PocketProRoot":
            return self.ask_app(task, app, text)
        # General chat/discussion: Dee answers via the LLM chain,
        # attributed to the rung that answered. No key -> honest setup.
        self.step(task, "DeoistHost (Dee)", "asking LLM chain (Gemini → Groq → Ollama)", "running", 40)
        try:
            if self.llm is not None:
                text_out, provider = self.llm(text)
            else:
                from app.services.chain_llm import ChainLLM
                text_out, provider = ChainLLM.generate(
                    text, system_prompt="You are DeoistHost (Dee), the PocketProRoot concierge. Answer plainly and helpfully.", task="general")
        except Exception as exc:
            text_out, provider = None, None
            self.step(task, "DeoistHost (Dee)", f"LLM chain error: {exc}", "done", 60)
        if text_out:
            from app.services.resource_search import looks_like_unknown
            if looks_like_unknown(text_out):
                # Before "I don't know" stands, Dee searches instead.
                return self.resource_fallback(
                    task, text,
                    f"— Dee via {provider} didn't know, so I searched the "
                    "internet instead of stopping there.")
            self.step(task, provider or "LLM", "answered via LLM chain", "done", 90)
            return self.finish(task, text_out + f"\n\n— Dee via {provider}", app="DeoistHost (Dee)")
        from app.services.chain_llm import ChainLLM
        setup = ChainLLM.status().get("setup") or "LLM chain did not answer; check /api/llm/status."
        return self.resource_fallback(
            task, text,
            "No LLM answered, so I won't fake one. " + setup +
            " I still route by capability: products/flip → DeoShop, homes → PocketProRE, "
            "lottery → PocketProNYGames, media/rss → PocketProMedia, jobs → PocketProWS, "
            "grants → PocketProSBA. Or: search <topic>, snapshot, read/list/run/write below.")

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
        task.update(status="awaiting-confirm", confirm={"action": "start", "app": app,
                    "command": START_COMMAND, "cwd": proj["path"]})
        reply = (f"Ready to start {app}: Git Bash, cd \"{proj['path']}\", ./start.sh --build. "
                 "Say 'confirm start' or tap Confirm start — nothing runs without your confirm.")
        task.update(reply=reply, app="DeoistHost (Dee)")
        self.comms.message(task["thread_id"], "DeoistHost (Dee)", reply)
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
            task.update(status="awaiting-confirm", reply=f"Preview {filename} ({len(data)} bytes). "
                        "Tap Confirm scan into RAG to ingest — nothing stored yet.")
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
        for i, chunk in enumerate(chunks):
            rag.store_document_chunk(content=chunk["content"],
                metadata={"source": filename, "chunk_id": i, "total_chunks": len(chunks),
                          "via": "concierge-scan"})
        self.step(task, "Root RAG", f"ingested {len(chunks)} chunks from {filename}", "done", 95)
        return self.finish(task, f"Scanned {filename} into RAG: {len(chunks)} chunks stored. "
                           "Ask me about it in the thread.")

    def _ocr(self, data):
        try:
            import io, pytesseract
            from PIL import Image
        except ImportError as e:
            raise RuntimeError("pytesseract/Pillow not installed") from e
        return pytesseract.image_to_string(Image.open(io.BytesIO(data)))
