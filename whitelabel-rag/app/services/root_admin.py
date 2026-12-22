"""PocketProRoot safe admin layer.

Root edits Deo's projects on D: only inside an allowlist registry.
Every write: backup snapshot first, pillars ledger entry with hash
before/after, undo restores the snapshot. Elevation is never silent:
named actions return UAC instructions for Deo to tap. System folders
are always refused. Git guard text is returned with every write plan.
"""
import hashlib, json, os, shutil, time

DEFAULT_PROJECTS = [
    {"name": "PocketProRoot", "repo": "ADPortfolioNode/dvoid-WhiteLabelRag", "path": "D:/2024 RESET/dvoid-WhiteLabelRag", "main": "83f4a2e7"},
    {"name": "DeoShop", "repo": "ADPortfolioNode/DeoShop", "path": "D:/2026build/DeoShop", "main": "8a4c171e"},
    {"name": "PocketProRE", "repo": "ADPortfolioNode/PocketProRE", "path": "D:/2026build/PocketProRE", "main": "8c28ce9f"},
    {"name": "PocketProMedia", "repo": "ADPortfolioNode/PocketProMedia", "path": "D:/2026build/PocketProMedia", "main": "913d1ee1"},
    {"name": "PocketProNYGames", "repo": "ADPortfolioNode/PocketProNYL", "path": "D:/2024 RESET/PocketProNYL", "main": "55144b35"},
    {"name": "PocketProWS", "repo": "ADPortfolioNode/PocketProWS", "path": "D:/2024 RESET/pocketprows", "main": "add14116"},
    {"name": "PocketProSBA", "repo": "ADPortfolioNode/PocketProSBA", "path": "D:/2024 RESET/PocketProSBA", "main": "9885a6f1"},
]
FORBIDDEN = ("c:/windows", "c:/program files", "/etc", "/usr", "/system")
# Windows system locations are refused wherever they appear, and any
# drive other than D: is outside the allowlist world (Deo 2026-12-22:
# add/edit/delete local files, not Windows system).
FORBIDDEN_SEGMENTS = ("/windows/", "/windows", "/system32", "/syswow64",
                      "/program files", "/programdata", "/appdata/")
ELEVATION_ACTIONS = {"install", "service", "firewall", "acl"}

def _norm(p):
    return os.path.normpath(str(p)).replace("\\", "/").rstrip("/")

def _hash(data):
    return hashlib.sha256(data).hexdigest()[:16]

class RootAdmin:
    def __init__(self, registry=None, data_dir=None):
        self.projects = registry or [dict(p) for p in DEFAULT_PROJECTS]
        self.data_dir = data_dir or os.environ.get("ROOT_ADMIN_DATA", os.path.join(os.getcwd(), "data", "root-admin"))
        os.makedirs(os.path.join(self.data_dir, "backups"), exist_ok=True)
        self.ledger_path = os.path.join(self.data_dir, "pillars-ledger.jsonl")

    def _ledger(self, entry):
        entry = {"ts": time.time(), **entry}
        prev = ""
        if os.path.exists(self.ledger_path):
            lines = open(self.ledger_path).read().strip().splitlines()
            if lines:
                prev = json.loads(lines[-1]).get("chain", "")
        entry["chain"] = _hash((prev + json.dumps(entry, sort_keys=True)).encode())
        with open(self.ledger_path, "a") as f:
            f.write(json.dumps(entry) + "\n")
        return entry

    def resolve(self, project, rel_path):
        """Return absolute path only if inside the named allowlisted project."""
        proj = next((p for p in self.projects if p["name"].lower() == str(project).lower()), None)
        if not proj:
            raise PermissionError(f"Project '{project}' is not in the allowlist registry. Nothing touched.")
        root = _norm(proj["path"])
        target = _norm(os.path.join(root, str(rel_path)))
        low = target.lower()
        if any(low.startswith(f) for f in FORBIDDEN) or \
           any(seg in low for seg in FORBIDDEN_SEGMENTS) or \
           (len(low) > 1 and low[1] == ":" and not low.startswith("d:")):
            raise PermissionError("Windows system / non-D: locations are always refused. Nothing touched.")
        if target != root and not (target + "/").startswith(root + "/"):
            raise PermissionError(f"'{rel_path}' escapes {proj['name']} ({root}). Nothing touched.")
        if os.path.basename(target).startswith(".env"):
            raise PermissionError(".env files are never edited by Root. Nothing touched.")
        return proj, target

    def plan_write(self, project, rel_path, content):
        proj, target = self.resolve(project, rel_path)
        before = open(target, "rb").read() if os.path.exists(target) else b""
        return {"project": proj["name"], "path": target, "exists": bool(before),
                "hash_before": _hash(before), "hash_after": _hash(str(content).encode()),
                "confirm_required": True,
                "git_guard": "Fresh pull main first, branch from main, tests + Denise HAPPY, merge only on Deo's go.",
                "plain": f"Ready to write {rel_path} in {proj['name']}. Backup snapshot first, ledger entry, undo available. Confirm to proceed."}

    def write(self, project, rel_path, content, confirmed=False):
        if not confirmed:
            return {"ok": False, **self.plan_write(project, rel_path, content)}
        proj, target = self.resolve(project, rel_path)
        before = open(target, "rb").read() if os.path.exists(target) else b""
        backup_id = f"{int(time.time()*1000)}-{_hash(before)}"
        backup = os.path.join(self.data_dir, "backups", backup_id)
        with open(backup, "wb") as f:
            f.write(before)
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "w") as f:
            f.write(str(content))
        entry = self._ledger({"action": "write", "project": proj["name"], "path": target,
                              "hash_before": _hash(before), "hash_after": _hash(str(content).encode()),
                              "backup_id": backup_id})
        return {"ok": True, "path": target, "backup_id": backup_id, "ledger": entry,
                "plain": f"Wrote {rel_path} in {proj['name']}. Backup {backup_id} saved — say undo to restore."}

    def plan_delete(self, project, rel_path):
        proj, target = self.resolve(project, rel_path)
        if os.path.isdir(target):
            raise PermissionError("Folders are never deleted by Root — one named file only. Nothing touched.")
        before = open(target, "rb").read() if os.path.exists(target) else None
        return {"project": proj["name"], "path": target,
                "exists": before is not None,
                "hash_before": _hash(before or b""),
                "confirm_required": True,
                "git_guard": "Fresh pull main first, branch from main, tests + Denise HAPPY, merge only on Deo's go.",
                "plain": f"Ready to delete {rel_path} in {proj['name']}. Backup snapshot first, "
                         "ledger entry, undo restores it. Confirm to proceed."}

    def delete(self, project, rel_path, confirmed=False):
        if not confirmed:
            return {"ok": False, **self.plan_delete(project, rel_path)}
        proj, target = self.resolve(project, rel_path)
        if os.path.isdir(target):
            raise PermissionError("Folders are never deleted by Root — one named file only. Nothing touched.")
        if not os.path.exists(target):
            raise FileNotFoundError(f"No file {rel_path} in {proj['name']}. Nothing touched.")
        before = open(target, "rb").read()
        backup_id = f"{int(time.time()*1000)}-{_hash(before)}"
        with open(os.path.join(self.data_dir, "backups", backup_id), "wb") as f:
            f.write(before)
        os.remove(target)
        entry = self._ledger({"action": "delete", "project": proj["name"], "path": target,
                              "hash_before": _hash(before), "backup_id": backup_id})
        return {"ok": True, "path": target, "backup_id": backup_id, "ledger": entry,
                "plain": f"Deleted {rel_path} in {proj['name']}. Backup {backup_id} saved — say undo to restore."}

    def undo(self, backup_id, project, rel_path):
        proj, target = self.resolve(project, rel_path)
        backup = os.path.join(self.data_dir, "backups", os.path.basename(str(backup_id)))
        if not os.path.exists(backup):
            raise FileNotFoundError(f"No backup {backup_id}. Nothing touched.")
        data = open(backup, "rb").read()
        os.makedirs(os.path.dirname(target) or ".", exist_ok=True)
        with open(target, "wb") as f:
            f.write(data)
        entry = self._ledger({"action": "undo", "project": proj["name"], "path": target,
                              "hash_after": _hash(data), "backup_id": backup_id})
        return {"ok": True, "path": target, "ledger": entry, "plain": f"Restored {rel_path} in {proj['name']} from backup {backup_id}."}

    def elevation(self, action):
        if action not in ELEVATION_ACTIONS:
            return {"ok": False, "plain": f"'{action}' is not a named elevation action. No admin requested."}
        return {"ok": True, "action": action, "silent_admin": False,
                "plain": f"Elevation for {action} needs your tap: Windows will show a UAC prompt — approve only if you asked for this. Root never elevates silently."}

    def snapshot(self):
        """Dojo builds PM snapshot: repo, main, branch, tests, Denise, status."""
        rows = []
        for p in self.projects:
            rows.append({**p, "branch": "main", "tests": "see tracker", "denise": "HAPPY at last merge",
                         "status": "allowlisted", "exists_locally": os.path.isdir(p["path"])})
        return {"projects": rows, "plain": f"{len(rows)} projects in the allowlist registry."}
