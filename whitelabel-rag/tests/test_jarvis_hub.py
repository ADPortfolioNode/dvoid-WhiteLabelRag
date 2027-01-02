"""Jarvis hub tests: PocketPro builds discovery, screen view, LCARS palette.

The hub probes localhost from the user's browser only; "Running" requires
the app to name itself. Tests assert the catalog, honest states/limits copy,
screen-share wiring, voice commands, and palette tokens. No network, no
camera/microphone/screen is touched.
"""


def _jarvis(app):
    resp = app.test_client().get("/jarvis")
    assert resp.status_code == 200
    return resp.data


def test_hub_catalog_lists_pocketpro_builds(app):
    data = _jarvis(app)
    for name in (b"PocketProRoot", b"PocketProNYGames", b"PocketProRE",
                 b"DeoShop", b"PocketProWS", b"PocketProFSA", b"PocketProSBA"):
        assert name in data
    assert b'id="appGrid"' in data
    assert b"Check again" in data


def test_hub_honest_states_and_localhost_only(app):
    data = _jarvis(app)
    # Identity-confirmed vs weaker states, never a faked "running".
    assert b"Something is answering" in data
    assert b"Not running" in data
    assert b"names itself" in data or b"name itself" in data
    assert b"this laptop only" in data
    assert b"no outside scanning" in data
    # Probing targets this laptop only: same host as the page on a
    # private-LAN WiFi origin, 127.0.0.1 otherwise — never localhost
    # (on the phone that is the phone itself; Deo 2027-01-01).
    assert b"hubHost()" in data and b"http://localhost:" not in data
    assert b"Jarvis cannot start apps for you" in data


def test_hub_voice_commands(app):
    data = _jarvis(app)
    assert b"hubCommand" in data
    assert b"what" in data and b"running" in data
    assert b"open DeoShop" in data


def test_screen_view_wiring_and_limits(app):
    data = _jarvis(app)
    assert b"getDisplayMedia" in data
    assert b'id="screenBtn"' in data
    assert b"Show my screen" in data
    assert b"cannot click" in data
    assert b"jarvis-screen.png" in data  # local capture download


def test_lcars_palette_tokens(app):
    data = _jarvis(app)
    for token in (b"--orange:#ff9c00", b"--gold:#ffcc66",
                  b"--lavender:#cc99cc", b"--blue:#9999ff", b"--bg:#000000"):
        assert token in data
    assert b"segbar" in data
    assert b"prefers-reduced-motion" in data


def test_root_ui_links_lcars_palette(app):
    resp = app.test_client().get("/classic")  # concierge is home now; classic home moved
    assert resp.status_code == 200
    assert b"pocketpro-lcars.css" in resp.data


def test_afrocentric_jarvis_design(app):
    data = _jarvis(app)
    assert b"kente-band" in data
    assert b"kente-ring" in data
    assert b"--amber:#ffb347" in data
    assert b"--bronze:#c98a4b" in data
    assert b'class="mark"' in data
