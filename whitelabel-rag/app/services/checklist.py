"""PocketPro Checklist gate (Deo 2026-12-21).

Every requested action is a checkbox; the list is completed only at 100%.
Denise uses the checklist as the litmus: under 100% no HAPPY, no merge.
"""
from dataclasses import dataclass, field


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
