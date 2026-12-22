"""Jarvis camera/audio talk interface tests.

The page is a self-contained template wired to the real POST /api/query
endpoint. Tests assert the route, the state-driven graphics contract,
honest permission/fallback copy, and that no answer is faked client-side.
They never call the LLM, Chroma, camera, or microphone.
"""


def test_jarvis_route_renders(app):
    client = app.test_client()
    resp = client.get("/jarvis")
    assert resp.status_code == 200
    assert b"Talk to Jarvis" in resp.data
    assert b'id="talkBtn"' in resp.data
    assert b'id="transcript"' in resp.data


def test_jarvis_route_registered(app):
    rules = {str(rule) for rule in app.url_map.iter_rules()}
    assert "/jarvis" in rules


def test_jarvis_wired_to_real_query_endpoint(app):
    client = app.test_client()
    resp = client.get("/jarvis")
    assert b'fetch("/api/query"' in resp.data
    assert b"rag_response" in resp.data
    # Honest failure copy instead of a faked answer.
    assert b"could not reach the answer service" in resp.data
    assert b"I heard you, Deo" in resp.data  # Dee answers, never a dead end
    assert b"Dee inference" in resp.data


def test_jarvis_state_graphics_contract(app):
    """Graphics are defined by UI state: idle/listening/thinking/speaking."""
    client = app.test_client()
    resp = client.get("/jarvis")
    for state in (b'idle', b'listening', b'thinking', b'speaking', b'error'):
        assert b'data-state="' + state + b'"' in resp.data or b"body[data-state=\"" + state + b"\"]" in resp.data
    assert b'class="orb"' in resp.data
    assert b"prefers-reduced-motion" in resp.data


def test_jarvis_camera_mic_only_on_tap_with_honest_fallbacks(app):
    client = app.test_client()
    resp = client.get("/jarvis")
    assert b"getUserMedia" in resp.data
    assert b"Camera and microphone turn on only when you tap" in resp.data
    assert b"SpeechRecognition" in resp.data
    assert b"speechSynthesis" in resp.data
    # Works without camera / without speech-to-text: typing fallback named.
    assert b"No camera? Jarvis still works with voice or typing" in resp.data
    assert b"Speech-to-text is not available in this browser" in resp.data
    # Push-to-talk + hands-free + voice toggle controls exist.
    assert b'id="handsFreeBtn"' in resp.data
    assert b'id="cameraBtn"' in resp.data
    assert b'id="voiceBtn"' in resp.data
    assert b'id="levelFill"' in resp.data  # microphone level meter


def test_home_links_to_jarvis(app):
    client = app.test_client()
    resp = client.get("/classic")  # concierge is home now; classic home moved
    assert resp.status_code == 200
    assert b'href="/jarvis"' in resp.data
    assert b"Talk to Jarvis" in resp.data
