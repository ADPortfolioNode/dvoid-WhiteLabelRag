"""Dee init scan: learn the D: drive, read-only, allowlist only.

Dee asks to run the init scan when ready (first run / D: not learned).
The scan only reads allowlisted D: project folders: no C:, no Windows
system files, Jarvis never touches system folders. It catalogs apps,
docs, media and code with sizes and duplicates, proposes an optimized
structure, and moves NOTHING: any move needs Deo's approval of the map
first, then backup snapshot + pillars ledger + undo before it happens.
Results persist in Dee's memory store so she remembers across restarts.
"""
import json, os, time
from collections import Counter, defaultdict

FORBIDDEN = ("c:/", "c:\\", "c:/windows", "c:/program files", "/etc", "/usr", "/system", "/windows")
SKIP_DIRS = {".git", "node_modules", "__pycache__", ".venv", "venv", "chromadb_data"}
CATEGORIES = {
    "docs": {".md", ".txt", ".pdf", ".docx", ".doc", ".xlsx", ".csv", ".pptx"},
    "media": {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".mp3", ".wav", ".svg"},
    "code": {".py", ".js", ".html", ".css", ".json", ".sh", ".yml", ".yaml", ".toml"},
    "apps": {"start.sh", "docker-compose.yml", "package.json", "requirements.txt"},
}
MAX_FILES = 20000


def _category(name):
    if name in CATEGORIES["apps"]:
        return "apps"
    ext = os.path.splitext(name)[1].lower()
    for cat, exts in CATEGORIES.items():
        if cat != "apps" and ext in exts:
            return cat
    return "other"


class DeeInitScan:
    def __init__(self, admin, data_dir=None):
        self.admin = admin
        self.data_dir = data_dir or admin.data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.memory_path = os.path.join(self.data_dir, "dee-memory.json")

    # --- persistent memory store status ---------------------------------
    def memory_status(self):
        if os.path.exists(self.memory_path):
            try:
                mem = json.load(open(self.memory_path))
                return {"store": self.memory_path, "exists": True,
                        "learned": bool(mem.get("learned_at")),
                        "learned_at": mem.get("learned_at"),
                        "projects_learned": len(mem.get("projects", [])),
                        "files_cataloged": mem.get("totals", {}).get("files", 0),
                        "plain": "Dee memory store is on disk and learned — she remembers the drive across restarts."}
            except Exception:
                pass
        return {"store": self.memory_path, "exists": False, "learned": False,
                "learned_at": None, "projects_learned": 0, "files_cataloged": 0,
                "plain": "Dee memory store not learned yet — run the init Dee scan and she will remember."}

    def prompt(self):
        """Dee asks to run the init scan when ready."""
        st = self.memory_status()
        if st["learned"]:
            return {"ask": False, "ready": True, "memory": st,
                    "plain": "Dee has learned the drive. Re-run the init scan anytime to refresh her memory."}
        return {"ask": True, "ready": True, "memory": st,
                "question": "Ready when you are — shall I run the init Dee scan?",
                "plain": ("Dee: I haven't learned your D: drive yet. When you're ready, run the init Dee scan: "
                          "read-only inventory of allowlisted D: project folders only — no C:, no Windows "
                          "system files. I catalog apps, docs, media and sizes, spot duplicates, and propose "
                          "an optimized structure. Nothing moves without your approval of the map, and any "
                          "move gets a backup snapshot, ledger entry and undo first.")}

    def _check_root(self, path):
        low = str(path).replace("\\", "/").lower()
        if any(low.startswith(f) for f in FORBIDDEN):
            raise PermissionError(f"'{path}' is refused: no C:, no Windows system files. Nothing touched.")
        # Production roots live on D:; local dojo/test roots are allowed only
        # when they are not a Windows drive at all.
        if len(low) >= 2 and low[1] == ":" and not low.startswith("d:/"):
            raise PermissionError(f"'{path}' is not on D:. Dee learns D: only. Nothing touched.")

    def scan(self, confirmed=False):
        """Read-only inventory. Requires the user's yes to Dee's ask."""
        if not confirmed:
            return {"ok": False, "confirm_required": True, **self.prompt()}
        projects, totals = [], Counter()
        dup_index = defaultdict(list)
        for proj in self.admin.projects:
            root = proj["path"]
            self._check_root(root)
            row = {"name": proj["name"], "path": root, "exists": os.path.isdir(root),
                   "files": 0, "bytes": 0, "categories": Counter(), "largest": []}
            if row["exists"]:
                for dirpath, dirnames, filenames in os.walk(root):
                    dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
                    for name in filenames:
                        if name.startswith(".env") or totals["files"] >= MAX_FILES:
                            continue
                        fp = os.path.join(dirpath, name)
                        try:
                            size = os.path.getsize(fp)
                        except OSError:
                            continue
                        cat = _category(name)
                        row["files"] += 1; row["bytes"] += size; row["categories"][cat] += 1
                        totals["files"] += 1; totals["bytes"] += size; totals[cat] += 1
                        dup_index[(name.lower(), size)].append(fp)
                        row["largest"].append((size, fp))
            row["largest"] = [{"path": p, "bytes": s} for s, p in sorted(row["largest"], reverse=True)[:5]]
            row["categories"] = dict(row["categories"])
            projects.append(row)
        duplicates = [{"name": k[0], "bytes_each": k[1], "copies": v}
                      for k, v in dup_index.items() if len(v) > 1 and k[1] > 0]
        duplicates.sort(key=lambda d: -d["bytes_each"] * len(d["copies"]))
        proposal = self._propose(projects, duplicates)
        mem = {"learned_at": time.time(), "projects": projects,
               "totals": dict(totals), "duplicates": duplicates[:50], "proposal": proposal}
        with open(self.memory_path, "w") as f:
            json.dump(mem, f, indent=1)
        self.admin._ledger({"action": "dee_init_scan", "files": totals["files"],
                            "bytes": totals["bytes"], "duplicates": len(duplicates),
                            "moves": 0})
        return {"ok": True, "read_only": True, "moves": 0, "projects": projects,
                "totals": dict(totals), "duplicates": duplicates[:50],
                "proposal": proposal, "memory": self.memory_status(),
                "plain": (f"Init Dee scan complete: {totals['files']} files cataloged across "
                          f"{len(projects)} allowlisted D: projects, {len(duplicates)} duplicate sets spotted. "
                          "Nothing moved. Approve the proposed structure map before any move; every move "
                          "gets a backup snapshot, ledger entry and undo first.")}

    def _propose(self, projects, duplicates):
        steps = [
            "Keep one folder per PocketPro under D:/2026build (new) and D:/2024 RESET (existing) — Dee's allowlist is the map.",
            "Each project keeps docs/ for documents, media stays beside the app that uses it, uploads/data stay in the app's persistent data folder.",
            "Dee memory store + pillars ledger live with Root's data so she remembers catalog, duplicates and every approved move.",
        ]
        if duplicates:
            steps.append(f"{len(duplicates)} duplicate sets found — review the list; duplicates are only removed on your approval, backup first.")
        missing = [p["name"] for p in projects if not p["exists"]]
        if missing:
            steps.append("Not found on this machine yet: " + ", ".join(missing) + " — clone or correct the allowlist path.")
        return {"steps": steps, "approval_required": True,
                "plain": "Proposed optimized structure — approve the map before anything moves. No data loss: backup snapshot + ledger + undo on every move."}
