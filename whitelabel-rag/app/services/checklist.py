"""PocketPro Checklist gate (Deo 2026-12-21).

Every requested action is a checkbox; the list is completed only at 100%.
Denise uses the checklist as the litmus: under 100% no HAPPY, no merge.
"""
from dataclasses import dataclass, field
import re


@dataclass
class ChecklistItem:
    action: str
    done: bool = False
    evidence: str = ""


@dataclass
class Checklist:
    title: str
    items: list = field(default_factory=list)

    def add(self, action):
        self.items.append(ChecklistItem(action))
        return self

    def check(self, action, evidence=""):
        for item in self.items:
            if item.action == action:
                item.done = True
                item.evidence = evidence
                return item
        raise KeyError(f"not on checklist: {action}")

    @property
    def total(self):
        return len(self.items)

    @property
    def checked(self):
        return sum(1 for i in self.items if i.done)

    @property
    def percent(self):
        return 100 if not self.items else round(100 * self.checked / self.total)

    @property
    def complete(self):
        return bool(self.items) and self.checked == self.total

    @property
    def denise_happy(self):
        """Litmus: HAPPY only at 100%."""
        return self.complete

    @property
    def merge_allowed(self):
        return self.complete

    def unchecked(self):
        return [i.action for i in self.items if not i.done]

    def report(self):
        state = "completed. Denise HAPPY." if self.complete else \
            f"NOT complete. Unchecked: {'; '.join(self.unchecked())}. " \
            "Denise: not HAPPY until 100%."
        return f"Checklist: {self.checked}/{self.total} = {self.percent}% — {state}"


STANDARD_ACTIONS = [
    "every requested action listed as its own checkbox",
    "repo named and locked",
    "main pulled fresh first, dojo synced",
    "updates accumulated in dojo batch",
    "each requested feature built in dojo",
    "honest needs-key/open-by-hand states, never faked",
    "start.sh --build boots from Deo's starting state",
    "busy port plain message, +1 retry, holder untouched",
    "identity check: answering server is this app",
    "targeted tests pass",
    "full suite zero regression, counts reported",
    "Denise clicked every control, effect verified, contrast read",
    "Denise verdict against checklist at 100%",
    "push/PR/merge once on Deo's go",
    "files verified on main by blob SHA, tracker updated",
    "live proof commands given (repo, folder, Git Bash)",
    "live proof confirmed on Deo's machine",
    "dojo resources reclaimed after verified merge",
]


def standard_checklist(title="PocketPro build"):
    cl = Checklist(title)
    for action in STANDARD_ACTIONS:
        cl.add(action)
    return cl


# --- Concierge clone checklist (Deo 2026-12-21) -------------------
# When the concierge clones an assistant for a step, it populates a
# checklist for that clone to follow, alongside the usual instruction.
# Every clone thread carries checklist content + metadata on the
# timeline; boxes check as the clone completes them; resources are
# reclaimed ONLY at 100% (Denise litmus), never before.
CLONE_ACTIONS = [
    "usual instruction received from concierge",
    "clone spawned with step specialty",
    "step work started",
    "step complete and confirmed by concierge",
    "last step: reclaim resources + cleanup, keep system resources low, do not compromise environmental resources",
]


def clone_name(task, existing=()):
    """Standard 10 (Deo 2026-12-25): clone name = task, exactly 5 chars.

    Derived from the task words (first letters, then consonants of the
    first word), uppercase; same-task clones disambiguate with a
    trailing digit inside the 5 chars, never by growing the name.
    Full task text stays in checklist metadata/instruction.
    """
    words = re.findall(r"[A-Za-z0-9]+", str(task or ""))
    base = "".join(w[0] for w in words).upper()
    if len(base) < 5 and words:
        base += re.sub(r"[^A-Za-z0-9]", "", words[0][1:]).upper()
    if len(base) < 5:
        base = (base + "DEE12")[:5]
    base = base[:5]
    taken = {str(e).upper() for e in (existing or ())}
    if base not in taken:
        return base
    for d in "123456789":
        cand = base[:4] + d
        if cand not in taken:
            return cand
    return base[:4] + "0"


def clone_checklist(clone_id, specialty, instruction, metadata=None):
    """Populate the checklist a fresh concierge clone must follow."""
    cl = Checklist(f"Clone {clone_id}: {specialty}")
    for action in CLONE_ACTIONS:
        cl.add(action)
    return {
        "title": cl.title,
        "instruction": instruction,
        "metadata": {"clone_id": clone_id, "clone_name": clone_id, "specialty": specialty,
                     **(metadata or {})},
        "items": [{"action": i.action, "done": i.done,
                   "evidence": i.evidence} for i in cl.items],
        "checked": 0, "total": cl.total, "percent": 0,
        "complete": False, "reclaim_allowed": False,
    }


def check_clone_box(checklist, action, evidence=""):
    """Check one clone box; reclaim allowed only at 100%."""
    for item in checklist["items"]:
        if item["action"] == action:
            item["done"] = True
            item["evidence"] = evidence
            break
    else:
        raise KeyError(f"not on clone checklist: {action}")
    total = len(checklist["items"])
    checked = sum(1 for i in checklist["items"] if i["done"])
    checklist.update(checked=checked, total=total,
                     percent=round(100 * checked / total) if total else 100,
                     complete=bool(total) and checked == total)
    checklist["reclaim_allowed"] = checklist["complete"]
    return checklist
