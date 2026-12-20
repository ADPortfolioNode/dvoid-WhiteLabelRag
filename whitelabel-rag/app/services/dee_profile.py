"""Dee startup profile prompt: last step after init scan.

Dee prompts Deo for birthday and blood type. Answers live only in the
local app data store (never in the repo), are editable anytime, and
the prompt can be skipped. Nothing is hardcoded.
"""
import json, os, re, time

BLOOD_TYPES = ["A+", "A-", "B+", "B-", "AB+", "AB-", "O+", "O-", "unknown"]


class DeeProfile:
    def __init__(self, admin, data_dir=None):
        self.data_dir = data_dir or admin.data_dir
        os.makedirs(self.data_dir, exist_ok=True)
        self.path = os.path.join(self.data_dir, "dee-profile.json")

    def get(self):
        if os.path.exists(self.path):
            try:
                p = json.load(open(self.path))
                return {"exists": True, "birthday": p.get("birthday"),
                        "blood_type": p.get("blood_type"),
                        "skipped": bool(p.get("skipped")), "complete": bool(p.get("complete")),
                        "store": "local app only"}
            except Exception:
                pass
        return {"exists": False, "birthday": None, "blood_type": None,
                "skipped": False, "complete": False, "store": "local app only"}

    def prompt(self):
        p = self.get()
        if p["complete"] or p["skipped"]:
            return {"ask": False, "profile": p,
                    "plain": "Dee profile saved locally — edit it anytime below." if p["complete"]
                             else "Dee profile skipped — add birthday and blood type anytime below."}
        return {"ask": True, "profile": p, "blood_types": BLOOD_TYPES,
                "question": "Last startup step: what's your birthday and blood type?",
                "plain": ("Dee: last startup step — your birthday and blood type, so I remember "
                          "what matters. Stored in this local app only, never in the repo. "
                          "Edit anytime, or skip.")}

    def save(self, birthday=None, blood_type=None, skip=False):
        if skip:
            data = {"skipped": True, "complete": False, "updated_at": time.time()}
        else:
            if birthday and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(birthday)):
                raise ValueError("Birthday must be YYYY-MM-DD, or skip.")
            if blood_type and blood_type not in BLOOD_TYPES:
                raise ValueError("Blood type must be one of: " + ", ".join(BLOOD_TYPES))
            if not birthday and not blood_type:
                raise ValueError("Add a birthday or blood type, or skip.")
            prev = self.get()
            data = {"birthday": birthday or prev["birthday"],
                    "blood_type": blood_type or prev["blood_type"],
                    "skipped": False, "complete": True, "updated_at": time.time()}
        with open(self.path, "w") as f:
            json.dump(data, f, indent=1)
        return {"ok": True, "profile": self.get(),
                "plain": "Saved locally in this app only. Edit anytime." if not skip
                         else "Skipped — Dee won't nag; add it anytime."}
