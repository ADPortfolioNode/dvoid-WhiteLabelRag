"""Dee OS: many reports -> one answer, Dee only identity."""
from app.services.dee_os import DEE_IDENTITY, boil_down, strip_identity


def test_redundant_reports_boil_to_one_answer():
    out = boil_down([
        {"source": "Merge agent",
         "text": "Merge agent: PR merged once, main abc123. "
                 "Tests passed with zero regression."},
        {"source": "QA agent",
         "text": "QA agent: PR merged once on main abc123. "
                 "All tests passed, zero regression. "
                 "Live proof is still owed on Deo's machine."},
        {"source": "user",
         "text": "Tests passed with zero regression.\n\n— Dee via groq"},
    ])
    assert out["identity"] == DEE_IDENTITY and out["one_answer"]
    reply = out["reply"]
    assert "agent:" not in reply and "via groq" not in reply
    assert reply.lower().count("zero regression") == 1
    assert "Live proof is still owed" in reply  # unique fact survives
    internal = out["internal"]
    assert internal["report_count"] == 3
    assert internal["redundant_dropped"] >= 2
    assert internal["sources"] == ["Merge agent", "QA agent", "user"]


def test_richer_version_wins_cluster():
    out = boil_down([
        "The rent is due soon.",
        "The rent of $1,250 is due on December 31.",
    ])
    assert "$1,250" in out["reply"] and "December 31" in out["reply"]
    assert out["internal"]["units_kept"] == 1


def test_conflicting_numbers_named_not_merged():
    out = boil_down([
        {"source": "a", "text": "The balance due is $236 on Dec 26."},
        {"source": "b", "text": "The balance due is $871 on Dec 26."},
    ])
    assert "$236" in out["reply"] and "$871" in out["reply"]
    assert "disagreement" in out["reply"]
    assert out["internal"]["conflicts"]


def test_empty_reports_honest_no_fake():
    out = boil_down([{"source": "a", "text": "  "}, ""])
    assert "won't fake" in out["reply"]
    assert out["internal"]["report_count"] == 0


def test_strip_identity_labels_and_signatures():
    assert strip_identity("Root agent: done.\n\n— Dee via groq") == "done."
    assert "DeoShop: 53 products" in strip_identity("DeoShop: 53 products")


def test_orchestrator_report_to_dee_one_identity(tmp_path):
    from app.services.concierge_comms import ConciergeComms
    from app.services.concierge_orchestrator import Orchestrator
    from app.services.root_admin import RootAdmin
    admin = RootAdmin(registry=[], data_dir=str(tmp_path / "data"))
    o = Orchestrator(admin, ConciergeComms(data_dir=str(tmp_path / "data")))
    t = o.report_to_dee([
        {"source": "DeoShop", "text": "53 products loaded."},
        {"source": "clone-1", "text": "53 products are loaded."},
    ], title="shop status")
    assert t["app"] == DEE_IDENTITY and t["identity"] == DEE_IDENTITY
    assert t["reply"].count("53 products") == 1
    assert t["dee_os"]["report_count"] == 2
