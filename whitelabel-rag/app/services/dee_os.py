"""Dee OS — one identity, one answer (Deo 2026-12-25).

Deo: "multiple user answer is one answer boil down redundancy -
dee os only identity - others report to her"

Every other agent, app, clone, provider, or user-facing worker
reports TO Dee. Dee is the only face/identity Deo ever hears from.
When several reports answer the same ask, they are boiled down:
redundant sentences collapse to the most complete version, unique
facts survive, disagreements are named plainly instead of papered
over, and speaker labels/signatures are stripped from the answer.
Who said what stays in internal attribution only — never in the
reply Deo reads or hears.
"""
import re

DEE_IDENTITY = "DeoistHost (Dee)"
DEE_SHORT = "Dee"

_STOP = set(
    "the a an and or of to in on for with is are was were be been it "
    "this that as at by from will would can could should i you we "
    "they he she my your our their me him her us them do does did "
    "have has had not no yes so if then than too very just".split())

_SPEAKER = re.compile(
    r"^\s*(?:[\w][\w .&/-]{1,40}?\s+agent|agent\s+[\w-]+|"
    r"[\w][\w .&/-]{1,40}?\s+clone(?:\s+[\w-]+)?)\s*:\s*", re.I)
_SIGNATURE = re.compile(
    r"\n*\s*[—–-]\s*(?:Dee\s+via\s+\S+|[\w][\w .&/-]{1,40}?\s+agent|"
    r"DeoistHost(?:\s*\(Dee\))?|Dee)\s*$", re.I)
_NUM = re.compile(r"\$?\d[\d,]*(?:\.\d+)?%?")


def strip_identity(text):
    """Remove other speakers' labels/signatures; Dee speaks alone."""
    out = []
    for line in str(text or "").splitlines():
        line = _SPEAKER.sub("", line)
        if re.fullmatch(r"\s*[—–-]\s*(Dee\s+via\s+\S+|[\w .&/-]+agent)\s*",
                        line, re.I):
            continue
        out.append(line)
    return _SIGNATURE.sub("", "\n".join(out)).strip()


def _units(text):
    """Sentence/line units, order preserved, blanks dropped."""
    units = []
    for block in strip_identity(text).split("\n"):
        block = block.strip(" \t")
        if not block:
            continue
        # Keep list/table-ish lines whole; split prose into sentences.
        if re.match(r"^([-*•#>]|\d+[.)])\s", block):
            units.append(block)
        else:
            units.extend(s.strip() for s in
                         re.split(r"(?<=[.!?])\s+(?=[A-Z0-9\"'])", block)
                         if s.strip())
    return units


def _tokens(unit):
    return {w.replace(",", "") for w in re.findall(r"\$?\d[\d,]*(?:\.\d+)?%?|[a-z]+", unit.lower())
            if w not in _STOP and len(w) > 1}


def _similar(a, b):
    ta, tb = _tokens(a), _tokens(b)
    if not ta or not tb:
        return 0.0
    inter = len(ta & tb)
    return max(inter / len(ta | tb), inter / min(len(ta), len(tb)) * 0.9)


def _richness(unit):
    """Most complete version wins a redundant cluster."""
    return (len(_tokens(unit)) + 3 * len(_NUM.findall(unit))
            + 2 * len(re.findall(r"\[\d+\]|https?://", unit)))


def _numbers(unit):
    return {n.replace(",", "").lstrip("$") for n in _NUM.findall(unit)}


def boil_down(reports):
    """Many reports in -> Dee's one answer out.

    reports: strings, or dicts with text/reply plus source/agent/
    app/user/provider attribution (kept internal only).
    Returns {identity, reply, internal:{...dynamic counts...}}.
    """
    norm = []
    for r in reports or []:
        if isinstance(r, dict):
            text = r.get("text") or r.get("reply") or r.get("answer") or ""
            source = (r.get("source") or r.get("from") or r.get("name")
                      or r.get("sender") or r.get("agent") or r.get("app")
                      or r.get("user") or r.get("provider") or "unknown")
        else:
            text, source = r, "unknown"
        if str(text).strip():
            norm.append({"source": str(source), "text": str(text)})

    kept, conflicts = [], []
    attribution = [{"source": r["source"], "kept": 0, "dropped": 0}
                   for r in norm]
    units_in = 0
    for idx, report in enumerate(norm):
        for unit in _units(report["text"]):
            units_in += 1
            match = None
            for k in kept:
                sim = _similar(unit, k["unit"])
                # Same subject, different numbers = disagreement,
                # never silently merged away.
                na, nb = _numbers(unit), _numbers(k["unit"])
                if sim >= 0.45 and (na - nb) and (nb - na):
                    conflicts.append({"kept": k["unit"], "other": unit,
                                      "sources": [k["source"],
                                                  report["source"]]})
                    continue
                if sim >= 0.58:
                    match = k
                    break
            if match is None:
                kept.append({"unit": unit, "source": report["source"],
                             "report": idx})
                attribution[idx]["kept"] += 1
            elif _richness(unit) > _richness(match["unit"]):
                # Richer version replaces, in the original slot so
                # reading order stays stable.
                attribution[match["report"]]["kept"] -= 1
                attribution[match["report"]]["dropped"] += 1
                match.update(unit=unit, source=report["source"],
                             report=idx)
                attribution[idx]["kept"] += 1
            else:
                attribution[idx]["dropped"] += 1

    reply = "\n".join(k["unit"] for k in kept).strip()
    # De-dupe identical conflict pairs from repeated comparisons.
    seen, uniq_conflicts = set(), []
    for c in conflicts:
        key = (c["kept"], c["other"])
        if key not in seen and c["kept"] != c["other"]:
            seen.add(key)
            uniq_conflicts.append(c)
    if uniq_conflicts and reply:
        reply += ("\n\nOne disagreement in the reports I received — "
                  "the numbers don't match, so verify before acting "
                  "on either figure.")
    if not reply:
        reply = ("I have nothing solid to report yet, Deo — no "
                 "report reached me with an answer in it, and I "
                 "won't fake one.")
    return {
        "identity": DEE_IDENTITY,
        "app": DEE_IDENTITY,
        "reply": reply,
        "one_answer": True,
        "internal": {
            "attribution": attribution,
            "report_count": len(norm),
            "sources": [r["source"] for r in norm],
            "units_in": units_in,
            "units_kept": len(kept),
            "redundant_dropped": units_in - len(kept),
            "conflicts": uniq_conflicts,
        },
    }
