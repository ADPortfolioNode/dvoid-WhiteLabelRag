import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.services.checklist import Checklist, standard_checklist, STANDARD_ACTIONS


def test_under_100_not_complete_no_happy_no_merge():
    cl = standard_checklist()
    for a in STANDARD_ACTIONS[:-1]:
        cl.check(a, "evidence")
    assert cl.percent < 100 and not cl.complete
    assert not cl.denise_happy and not cl.merge_allowed
    assert "NOT complete" in cl.report()


def test_100_only_completed():
    cl = standard_checklist()
    for a in STANDARD_ACTIONS:
        cl.check(a, "evidence")
    assert cl.percent == 100 and cl.complete and cl.denise_happy
    assert "100%" in cl.report()


def test_new_request_drops_percent():
    cl = Checklist("t"); cl.add("a"); cl.check("a")
    assert cl.complete
    cl.add("new request")
    assert not cl.complete and cl.percent == 50


def test_standard_covers_port_identity_denise_reclaim():
    text = " ".join(STANDARD_ACTIONS)
    for word in ("busy port", "identity", "Denise", "reclaimed", "live proof", "merge once"):
        assert word in text
