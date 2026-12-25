"""ADD-proof pillar logic (Deo 2026-12-23): ease of use priority,
less is more, form follows function. Not a separate card: Dee embeds
one next step, resume and park-a-thought in the chat itself.
State persists in data/root-admin (named volume) so distraction,
reload or reboot loses nothing. Goal completion = completed/started,
dynamic counts, honest unknown when none started."""
import json, os, time

def _path(data_dir=None):
    d = data_dir or os.environ.get("ROOT_ADMIN_DATA", os.path.join(os.getcwd(), "data", "root-admin"))
    return os.path.join(d, "dee-focus.json")

def load(data_dir=None):
    try:
        with open(_path(data_dir), encoding="utf-8") as f:
            s = json.load(f)
        if isinstance(s, dict):
            return {**blank(), **s}
    except Exception:
        pass
    return blank()

def blank():
    return {"goal": "", "last_action": "", "next_step": "", "parked": [],
            "goals_started": 0, "goals_completed": 0, "updated_at": None}

def save(state, data_dir=None):
    path = _path(data_dir)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    state["updated_at"] = time.time()
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f)
    os.replace(tmp, path)
    return state

META_GOALS = {"where am i", "what was i doing", "continue", "next",
              "keep going", "hi", "hello", "hey", "who are you",
              "what can you do", "confirm", "yes", "parked",
              "parked thoughts", "thanks", "thank you"}

def _is_meta(goal):
    g = str(goal or "").strip().lower().strip(" ?.!:")
    return g in META_GOALS or g.startswith(("park:", "note:"))

def record(goal, last_action, next_step, completed=False, data_dir=None):
    # Talking to Dee is not a goal (Denise 2026-12-25): meta/chat
    # turns never inflate goals_started or overwrite the real goal.
    if _is_meta(goal):
        return load(data_dir)
    s = load(data_dir)
    if goal and goal != s.get("goal"):
        s["goals_started"] = int(s.get("goals_started") or 0) + 1
    if completed and goal and s.get("goal") == goal and s.get("next_step"):
        s["goals_completed"] = int(s.get("goals_completed") or 0) + 1
    s.update(goal=goal or s.get("goal", ""), last_action=last_action or "",
             next_step=next_step or "")  # specific next survives completion
    return save(s, data_dir)

def park(thought, data_dir=None):
    s = load(data_dir)
    thought = str(thought or "").strip()
    if thought:
        s["parked"] = (s.get("parked") or []) + [thought]
    return save(s, data_dir)

def goal_completion(state=None, data_dir=None):
    s = state or load(data_dir)
    started, done = int(s.get("goals_started") or 0), int(s.get("goals_completed") or 0)
    return {"goals_started": started, "goals_completed": done,
            "percent": round(100 * done / started) if started else None,
            "plain": (f"{done} of {started} goals completed ({round(100*done/started)}%)."
                      if started else "No goals started yet — completion unknown, not faked.")}

STALE_DUMP_MARKERS = ("trends", "cardinal", "google catch-all",
                      "quantified", "sources checked", "checklist ")

def _clean_last(text):
    t = str(text or "").strip()
    for _ in range(3):  # un-nest yesterday's welcome-back quoting itself
        for pre in ("Welcome back. ", "Welcome back ", "Last thing: "):
            if t.startswith(pre):
                t = t[len(pre):].strip()
    # Raw dumps are not a last thing (Denise Q2 stale Trends dump).
    if len(t) < 3 or any(m in t.lower() for m in STALE_DUMP_MARKERS):
        return ""
    if len(t) > 140:
        t = t[:140].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return t

def _clean_goal(goal):
    """Where-state sanitizer: drop sub-3-char/meta/dump goals —
    "You were on: s." is never his place (Denise Q2)."""
    g = str(goal or "").strip()
    if len(g) < 3 or _is_meta(g) or \
            any(m in g.lower() for m in STALE_DUMP_MARKERS):
        return ""
    if len(g) > 80:
        g = g[:80].rsplit(" ", 1)[0].rstrip(" ,;:") + "…"
    return g

def where_am_i(data_dir=None, last_topic=""):
    s = load(data_dir)
    parked = s.get("parked") or []
    place = "You're in Chat with Dee, PocketProRoot main thread"
    goal = _clean_goal(s.get("goal"))
    if not goal:
        topic = _clean_goal(last_topic)
        if parked or topic:
            bits = []
            if topic:
                bits.append(f"Last topic: {topic}.")
            if parked:
                bits.append(f"{len(parked)} thought(s) parked, not lost: "
                            + "; ".join(str(p) for p in parked[-3:]) + ".")
            nxt = ("say continue to carry on with the last topic"
                   if topic else "say parked to see them, or tell me one goal")
            return (f"{place}, Deo. No goal is half-finished. "
                    + " ".join(bits) + f" Next, just this: {nxt}.")
        return (f"{place}, Deo. Nothing is half-finished. "
                "Next, just this: tell me one goal.")
    last = _clean_last(s.get("last_action"))
    last = f" Last thing: {last}." if last else ""
    nxt = s.get("next_step") or "say continue to carry on, or tell me a new goal"
    return (f"Welcome back. {place}. You were on: {goal}."
            f"{last} Next, just this: {nxt}. "
            f"{goal_completion(s)['plain']}")
