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


def test_chronological_icon_labels_click_for_detail():
    # Deo 2026-12-20: labels relative to Dee thread chronologically;
    # labels are icons to click for more detail of each task.
    assert "Chronological, relative to Dee thread" in HTML
    assert "T+0s" in HTML and "relTime" in HTML
    assert "iconNode" in HTML and 'role="button"' in HTML and 'tabindex="0"' in HTML
    assert "showDetail" in HTML and 'id="forkDetail"' in HTML
    assert "click for task detail" in HTML
    assert "keydown" in HTML and "Enter" in HTML  # keyboard accessible
    for field in ("<b>Task:</b>", "<b>Agent:</b>", "<b>App:</b>", "<b>Status:</b>", "<b>Ledger:</b>"):
        assert field in HTML
    assert "sort(" in HTML  # chronological ordering of fork labels


def test_marvel_hud_render_readable():
    # Marvel-styled: Jarvis HUD rings, arc-reactor Dee node, holographic glass,
    # LCARS + Afrocentric palette, reduced-motion respected.
    assert "reactorGrad" in HTML and 'class="reactor' in HTML
    assert 'class="ring' in HTML and "halo" in HTML and "hud" in HTML
    assert "lcars" in HTML
    assert "prefers-reduced-motion" in HTML
    assert "#f5eeda" in HTML  # readable light labels on dark HUD


def test_arc_branch_graph_lanes_hover_dim_arrows():
    # Deo chose Option 2 Arc branch graph style 2026-12-20; own code,
    # no Pro source copied: colored lanes draw in, hover/arrow detail,
    # other branches dim on focus, merge curves home.
    for lane in ("lane0", "lane1", "lane2", "lane3", "drawin", "branchGroup"):
        assert lane in HTML
    assert "focusBranch" in HTML and "dim" in HTML
    assert "mouseenter" in HTML  # hover detail
    assert "ArrowRight" in HTML and "ArrowLeft" in HTML  # arrow-key browsing
    assert "Escape" in HTML
    assert "other branches dim" in HTML


def test_horizontal_commit_graph_lanes_rows():
    # Deo: horizontal commit graph, time left->right, lanes horizontal rows,
    # Dee main lane continuous, forks branch lanes, merge curves back.
    assert "horizontal commit graph" in HTML
    assert "time left → right, lanes are horizontal rows" in HTML
    assert "main lane — Dee, continuous" in HTML
    assert "branch lane (horizontal row)" in HTML and "laneRow" in HTML
    assert "merge curves back to main" in HTML


def test_deo_sketch_root_task_steps_complete():
    # Deo sketch 2026-12-20: ROOT bottom, TASK forks up, Step1/2/3, COMPLETE down
    assert "ROOT main line along the bottom" in HTML
    assert "TASK forks up from Root" in HTML
    assert "Step 1 / Step 2 / Step 3 parallel lanes" in HTML
    assert "steps converge at COMPLETE" in HTML
    assert "complete returns down to Root main" in HTML
    assert "rootlbl" in HTML and "tasklbl" in HTML and "steplbl" in HTML
    assert "Step ${i+1}" in HTML


def test_responsive_collapse_to_node():
    # Deo: minimize when space limited to a node; tap expands; Root stays visible
    assert "forkIsCollapsed" in HTML and "collapsedNode" in HTML
    assert "minimized to a node" in HTML and "tap node to expand" in HTML
    assert "Minimize to node" in HTML and "Expand task graph" in HTML
    assert "clientWidth<560" in HTML and "resize" in HTML
    assert "Root main stays visible" in HTML


def test_chronological_scope_zoom():
    # Deo: scope timeline chronologically now/hour/day/all, nodes by offset,
    # collapsed node when scoped out
    for scope in ('data-scope="now"', 'data-scope="hour"', 'data-scope="day"', 'data-scope="all"'):
        assert scope in HTML
    assert "SCOPE_SECS" in HTML and "stepOffset" in HTML
    assert "nodes by chronological offset" in HTML
    assert "outside ${forkScope} scope" in HTML and "scopedout" in HTML


def test_dee_discussion_attached_to_nodes():
    # Deo: concierge can discuss with user, attached to timeline nodes, transparent
    assert "Discuss with Dee" in HTML and "discussNode" not in HTML  # wireDiscuss is the hook
    assert "wireDiscuss" in HTML and "discussInput" in HTML
    for b in ("discussAsk", "discussOptions", "discussConfirm", "discussRedirect"):
        assert b in HTML
    assert "attached to this timeline node, transparent in the thread" in HTML
    assert "Options:" in HTML and "Confirm" in HTML and "Redirect" in HTML
