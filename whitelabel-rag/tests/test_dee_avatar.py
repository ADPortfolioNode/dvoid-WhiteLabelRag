"""Dee avatar: tasteful holographic face replaces O_O placeholder."""
from pathlib import Path

HTML = (Path(__file__).resolve().parents[1] / "app" / "templates" / "concierge.html").read_text()


def test_avatar_present_no_placeholder():
    assert 'id="deeAvatar"' in HTML
    assert "◉‿◉" not in HTML
    assert "DEOISTHOST" in HTML
    assert "Smart, sarcastic" in HTML


def test_avatar_emotion_speaking_blink_gaze():
    for marker in ("data-emotion", "deeFaceFor", "deeSpeak", "speaking",
                   "@keyframes blink", "@keyframes gaze", "@keyframes talk",
                   "mouthSmirk", "mouthSmile", "mouthOpen", "ringA"):
        assert marker in HTML, marker
    for emo in ("frustrated", "excited", "tired", "curious", "calm", "neutral"):
        assert emo in HTML


def test_avatar_accessible_reduced_motion():
    assert 'aria-label="Dee — DeoistHost holographic avatar' in HTML
    assert "prefers-reduced-motion" in HTML
