"""Concierge clone checklist (Deo 2026-12-21): cloning populates a
checklist for the clone to follow with the usual instruction; content
+ metadata on timeline; reclaim only at 100%; rearrange present."""
from app.services.checklist import clone_checklist, check_clone_box, CLONE_ACTIONS
from tests.test_concierge_orchestrator import orch


def test_clone_checklist_populated_with_instruction_and_metadata():
    cl = clone_checklist("dee-clone-x", "DeoShop: flip", "find flip",
                         {"task_id": "t1", "thread_id": "th1"})
    assert cl["instruction"] == "find flip"
    assert cl["metadata"]["clone_id"] == "dee-clone-x"
    assert cl["total"] == len(CLONE_ACTIONS) and cl["percent"] == 0
    assert not cl["complete"] and not cl["reclaim_allowed"]


def test_reclaim_only_at_100():
    cl = clone_checklist("c", "s", "do it")
    for box in CLONE_ACTIONS[:-1]:
        check_clone_box(cl, box)
    assert cl["percent"] == 80 and not cl["reclaim_allowed"]
    check_clone_box(cl, CLONE_ACTIONS[-1])
    assert cl["percent"] == 100 and cl["complete"] and cl["reclaim_allowed"]


def test_step_clone_carries_checklist_timeline(tmp_path):
    o, _ = orch(tmp_path)
    task = o.new_task("demo")
    a = o.step(task, "DeoShop", "find flip", "running", 30)
    assert a["checklist"]["instruction"] == "find flip"
    assert a["checklist"]["metadata"]["clone_id"] == a["clone_id"]
    assert a["checklist_percent"] == 60 and a["resources"] == "active"
    assert task["clones"][0]["checklist"]["percent"] == 60
    b = o.step(task, "PocketProRE", "check home", "done", 100)
    assert b["checklist_percent"] == 100 and b["reclaimed"]
    # Rearranged: completed 100% clone presented first.
    assert task["presentation_steps"][0]["clone_id"] == b["clone_id"]


def test_finish_checks_boxes_reclaims_blocked_stays_active(tmp_path):
    o, _ = orch(tmp_path)
    task = o.new_task("ok")
    o.step(task, "DeoShop", "find flip", "running", 30)
    o.finish(task, "done")
    s = task["steps"][0]
    assert s["checklist_percent"] == 100 and s["reclaimed"]
    task2 = o.new_task("blocked")
    o.step(task2, "DeoShop", "find flip", "running", 30)
    o.finish(task2, "blocked plainly", ok=False)
    s2 = task2["steps"][0]
    assert s2["checklist_percent"] < 100
    assert not s2["reclaimed"] and s2["resources"] == "active"
