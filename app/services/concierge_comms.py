"""DeoistHost (Dee) comms: transparent thread + step-agent tracking.

Yes, a comms port: one dedicated localhost port (port-standard +1)
where every PocketPro concierge registers, heartbeats, and dialogues.
DeoistHost (Dee), the PocketProRoot concierge, keeps thread management: thread id, step, agent, status, handoff.
Every event is shown plain in the user's DeoistHost (Dee) thread — no hidden
actions. Protocol: docs/CONCIERGE_COMMS.md.
"""
import json, os, re, time, uuid

HOST_NAME = "DeoistHost"
HOST_SHORT = "Dee"
HOST_LABEL = "DeoistHost (Dee)"
_DEE_ALIASES = {"dee", "deoisthost", "deoisthost dee", "pocketproroot",
                "localhost dee", "dee localhost", "root dee"}

def canonical_identity(name):
    """One Dee only: every alias (Dee / DeoistHost / localhost Dee /
    PocketProRoot) is the same concierge, never a second entry."""
    key = re.sub(r"[^a-z0-9 ]+", " ", str(name or "").lower())
    key = " ".join(key.split())
    return HOST_LABEL if key in _DEE_ALIASES else name

class ConciergeComms:
    def __init__(self, data_dir=None):
        self.data_dir = data_dir or os.environ.get("ROOT_ADMIN_DATA", os.path.join(os.getcwd(), "data", "root-admin"))
        os.makedirs(self.data_dir, exist_ok=True)
        self.path = os.path.join(self.data_dir, "concierge-threads.json")
        self.state = {"concierges": {}, "threads": {}}
        if os.path.exists(self.path):
            try:
                with open(self.path, encoding="utf-8") as f:
                    self.state = json.load(f)
            except Exception:
                pass

    def _save(self):
        with open(self.path, "w") as f:
            json.dump(self.state, f, indent=1)

    def register(self, name, port=None, app=None, base_url=None, capabilities=None):
        name = canonical_identity(name)
        app = "PocketProRoot" if name == HOST_LABEL else (app or name)
        self.state["concierges"][name] = {"name": name, "app": app, "port": port,
                                          "base_url": base_url, "capabilities": capabilities or [],
                                          "last_seen": time.time(), "status": "online"}
        self._save()
        return {"ok": True, "concierge": name, "plain": f"{name} concierge registered on the comms port."}

    def heartbeat(self, name):
        name = canonical_identity(name)
        c = self.state["concierges"].setdefault(name, {"name": name})
        c.update(last_seen=time.time(), status="online")
        self._save()
        return {"ok": True, "concierge": name}

    def open_thread(self, title, owner=HOST_LABEL):
        owner = canonical_identity(owner)
        tid = uuid.uuid4().hex[:12]
        self.state["threads"][tid] = {"thread_id": tid, "title": title, "owner": owner,
                                      "created": time.time(), "steps": [], "messages": []}
        self._save()
        return self.state["threads"][tid]

    def step(self, thread_id, agent, action, status="running", detail=""):
        agent = canonical_identity(agent)
        t = self.state["threads"][thread_id]
        entry = {"n": len(t["steps"]) + 1, "agent": agent, "action": action,
                 "status": status, "detail": detail, "ts": time.time(),
                 "plain": f"Step {len(t['steps']) + 1}: {agent} — {action} ({status})" + (f". {detail}" if detail else "")}
        t["steps"].append(entry)
        self._save()
        return entry

    def message(self, thread_id, sender, text, to=None):
        sender = canonical_identity(sender)
        to = canonical_identity(to) if to else to
        t = self.state["threads"][thread_id]
        msg = {"sender": sender, "to": to, "text": text, "ts": time.time(),
               "plain": f"{sender}" + (f" → {to}" if to else "") + f": {text}"}
        t["messages"].append(msg)
        self._save()
        return msg

    def handoff(self, thread_id, from_agent, to_agent, note=""):
        return self.step(thread_id, from_agent, f"handoff to {to_agent}", "handed-off", note)

    def thread(self, thread_id):
        return self.state["threads"].get(thread_id)

    def board(self, limit=12):
        # REDUCTION (Denise 2026-12-25): latest threads only, total
        # counted plainly — 126 thread rows is clutter, not a board.
        threads = sorted(self.state["threads"].values(),
                         key=lambda t: t.get("created", 0), reverse=True)
        # Deduplicate persisted aliases: Dee/DeoistHost/localhost Dee
        # collapse to one board entry, newest heartbeat wins.
        by_name = {}
        for c in self.state["concierges"].values():
            name = canonical_identity(c.get("name"))
            entry = dict(c, name=name,
                         app="PocketProRoot" if name == HOST_LABEL else c.get("app", name))
            if name not in by_name or entry.get("last_seen", 0) >= by_name[name].get("last_seen", 0):
                by_name[name] = entry
        return {"host": HOST_NAME, "host_short": HOST_SHORT, "host_label": HOST_LABEL,
                "app": "PocketProRoot", "concierges": list(by_name.values()),
                "thread_count": len(threads),
                "threads_shown": min(limit, len(threads)),
                "threads": [{"thread_id": t["thread_id"], "title": t["title"], "owner": canonical_identity(t["owner"]),
                             "steps": len(t["steps"]),
                             "last_step": t["steps"][-1]["plain"] if t["steps"] else "no steps yet"}
                            for t in threads[:limit]]}
