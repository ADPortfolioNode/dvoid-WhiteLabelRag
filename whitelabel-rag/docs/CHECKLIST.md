# PocketPro Checklist — the completion litmus (Deo, 2026-12-21)

**Call it a checklist. Every action requested gets a checkbox. Actions taken
check the box. The list is completed only at 100% — every box checked.
Denise uses this checklist as the litmus for completion: under 100% there is
no Denise HAPPY and no merge. No exceptions, no "mostly done."**

## How it works

1. When work is requested, write the checklist first: one checkbox per
   requested action, in the order requested. Nothing requested is left off.
2. As each action is taken and verified, check its box — with the evidence
   (test count, screenshot, blob SHA, live output) next to it.
3. Percent = checked / total. Report the percent with every status.
4. **100% is the only completed state.** Denise HAPPY requires 100%.
   Merge requires 100% + Denise HAPPY + zero regression.
5. An unchecked box names exactly what is missing. A blocked box says why
   and whose move it is (e.g. live proof on Deo's machine, approval card).
6. New request mid-build = new boxes added; percent drops until they check.

## Standard boxes (every PocketPro build)

### Request
- [ ] Every requested action listed as its own checkbox, nothing dropped
- [ ] Repo named and locked (one repo at a time, repo noun used)

### Start from main
- [ ] Main pulled fresh first; dojo synced to main (divergence = stop)
- [ ] Little updates accumulated in dojo batch, not piecemeal push/PR

### Build
- [ ] Each requested feature built in dojo
- [ ] Honest states: needs-key / open-by-hand / no-data named, never faked

### Start / port / identity (Deo's real machine path)
- [ ] `./start.sh --build` boots from Deo's starting state (busy machine,
      leftover servers, other apps running)
- [ ] Busy port: wildcard+loopback probe, plain "Port X is busy — using
      X+1 instead", bounded +1 retry, holder untouched
- [ ] Identity check: answering server is THIS app (name in /health),
      foreign holder on the port never claimed as ready
- [ ] Bounded waits; one command; persistent data

### Tests
- [ ] Targeted tests for new + affected areas pass
- [ ] Full suite once on final build: counts reported, zero regression
- [ ] Known environmental failures named plainly, never hidden

### Denise litmus
- [ ] Denise clicked every checkbox/toggle/button/tab/filter/form control
- [ ] Visible effect verified for each control; titles/labels contrast read
- [ ] Denise opinionated/verbal: brand inconsistencies called out
- [ ] Denise verdict against THIS checklist: 100% = HAPPY, else not done

### Merge once
- [ ] Push/PR/merge ONCE on Deo's go, one approval batch
- [ ] Files verified on main by blob SHA; tracker updated
- [ ] Main demoable after merge

### Live proof + reclaim
- [ ] Live proof commands given: repo, exact folder, Git Bash, pull, build
- [ ] Live proof confirmed on Deo's machine (his screen is the verdict)
- [ ] Dojo resources reclaimed after verified merge (servers stopped,
      copy deleted, disk freed); held stacks/main/shared venvs untouched

## Reporting format

```
Checklist: 14/17 = 82% — NOT complete. Unchecked: live proof (Deo),
reclaim dojo, tracker update. Denise: not HAPPY until 100%.
```

At 100%: `Checklist: 17/17 = 100% — completed. Denise HAPPY.`

## Concierge clone checklist (Deo 2026-12-21)

When the concierge clones an assistant for a step, it populates a
checklist for that clone to follow, alongside the usual instruction.
Every concierge thread/clone carries checklist content + metadata
(clone id, specialty, instruction, task/thread) visible on the
timeline. Boxes check as the clone completes them; resources are
reclaimed only at checklist 100% as the last step (cleanup; keep system resources low, do not compromise environmental resources), then steps rearrange to present
the completed task. Blocked/under-100% clones stay active, plainly.
PocketPro standard: template `backend/checklist.py` `clone_checklist`.
