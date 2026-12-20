"""Dee avatar: hyperreal game-grade portrait + holographic HUD overlays."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
HTML = (ROOT / "app" / "templates" / "concierge.html").read_text()
PORTRAIT_JS = (ROOT / "app" / "static" / "js" / "dee-portrait.js").read_text()


def test_hyperreal_portrait_asset_no_placeholder():
    assert 'id="deeAvatar"' in HTML
    assert 'id="deePortrait"' in HTML
    assert "/static/js/dee-portrait.js" in HTML
    assert PORTRAIT_JS.startswith("/* Dee hyperreal portrait asset")
    assert "data:image/webp;base64," in PORTRAIT_JS
    assert len(PORTRAIT_JS) > 200_000  # real detailed asset, not a flat icon
    assert "◉‿◉" not in HTML
    assert "DEOISTHOST" in HTML
    assert "Smart, sarcastic" in HTML


def test_hud_overlays_blink_glow_scanline_speaking_emotion():
    for marker in ("data-emotion", "deeFaceFor", "deeSpeak", "speaking",
                   "@keyframes blink", "@keyframes holoSweep", "@keyframes speakPulse",
                   "scanlines", "holoBand", "speakGlow", "ringA", "deeVideo",
                   "video-ready", "HOLOGRAPHIC"):
        assert marker in HTML, marker
    for emo in ("frustrated", "excited", "tired", "curious", "calm", "neutral"):
        assert emo in HTML


def test_avatar_accessible_reduced_motion():
    assert 'alt="Dee — DeoistHost hyperreal holographic avatar' in HTML
    assert "prefers-reduced-motion" in HTML


def test_animated_video_loop_asset():
    video_js = (ROOT / "app" / "static" / "js" / "dee-video.js").read_text()
    assert "data:video/mp4;base64," in video_js
    assert len(video_js) > 400_000
    assert "/static/js/dee-video.js" in HTML
    assert "autoplay muted loop playsinline" in HTML
