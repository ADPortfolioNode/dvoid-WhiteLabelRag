from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "app" / "templates" / "concierge.html").read_text(encoding="utf-8")


def test_forking_timeline_chart_present():
    assert "Forking timeline" in HTML
    assert 'id="forkChart"' in HTML
    assert "forkReplay" in HTML
    assert "renderFork" in HTML
    assert "completed task returns to parent as complete" in HTML
    assert "MERGE" in HTML and "FORK" in HTML
    assert "DeoistHost (Dee)" in HTML
