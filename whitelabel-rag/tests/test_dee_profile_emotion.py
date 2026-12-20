import os
import pytest
from app.services.root_admin import RootAdmin
from app.services.dee_profile import DeeProfile
from app.services.dee_emotion import DeeEmotion


def _admin(tmp_path):
    return RootAdmin(registry=[], data_dir=str(tmp_path / "data"))


def test_profile_prompt_skip_and_edit(tmp_path):
    p = DeeProfile(_admin(tmp_path))
    assert p.prompt()["ask"] is True
    assert "birthday and blood type" in p.prompt()["plain"]
    assert p.save(skip=True)["profile"]["skipped"] is True
    assert p.prompt()["ask"] is False
    out = p.save(birthday="2000-01-01", blood_type="unknown")  # generic fixture, not Deo's
    assert out["profile"]["complete"] is True
    assert p.save(blood_type="O+")["profile"]["birthday"] == "2000-01-01"  # editable, keeps rest
    with pytest.raises(ValueError):
        p.save(blood_type="Z+")


def test_emotion_analysis_and_opt_out(tmp_path):
    e = DeeEmotion(_admin(tmp_path))
    assert e.analyze("This is broken?!?! regression!!")["emotion"] == "frustrated"
    assert e.analyze("Yes! Great, let's go!")["emotion"] == "excited"
    reply, a = e.adapt("broken?!?!", "Fixing now.")
    assert reply.startswith("Steady") and a["face"]
    e.set_enabled(False)
    assert e.analyze("broken?!?!")["enabled"] is False
    assert e.adapt("broken?!?!", "Fixing now.")[0] == "Fixing now."


def test_home_face_profile_optout():
    html = open(os.path.join(os.path.dirname(__file__), "..", "app", "templates", "concierge.html")).read()
    for marker in ("deeFace", "Birthday", "Blood type", "profileSkip", "emotionToggle", "opt out"):
        assert marker in html
