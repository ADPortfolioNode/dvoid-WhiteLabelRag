from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "app" / "templates" / "concierge.html").read_text(encoding="utf-8")
NOTES = (Path(__file__).resolve().parents[1] / "docs" / "DEOISTHOST_DEE_NOTES.md").read_text(encoding="utf-8")


def test_forking_timeline_chart_present():
    assert "Forking timeline" in HTML
    assert 'id="forkChart"' in HTML
    assert "forkReplay" in HTML
    assert "renderFork" in HTML
    assert "DeoistHost (Dee)" in HTML


def test_main_thread_left_to_right_always_running():
    # Deo correction 2026-12-20: left-to-right linear flow following main thread;
    # main = Root concierge Dee, always running, never stops.
    assert "Left → right, linear, following the main thread" in HTML
    assert "MAIN — Dee (Root concierge), always running" in HTML
    assert "main continues → never stops" in HTML
    assert "task starts: fork from main" in HTML
    assert "branches run alongside main (parallel)" in HTML
    assert "done: returns to main as complete" in HTML
    assert "mainline" in HTML and "mainflow" in HTML  # continuous animated main line
    assert "always running" in NOTES and "forking off main" in NOTES
    assert "returns to main as complete" in NOTES


def test_segment_progress_bars_between_action_nodes():
    # Deo: between action nodes timeline renders as progress bar to next node
    assert "segfill" in HTML and "pathLength" in HTML
    assert "stroke-dashoffset" in HTML  # animated fill
    assert "main segment progress bars, action node -> action node" in HTML
    assert "bp*2" in HTML  # fork segment fills, then return segment
