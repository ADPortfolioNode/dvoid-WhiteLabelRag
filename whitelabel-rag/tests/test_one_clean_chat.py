from pathlib import Path
HTML=(Path(__file__).parent.parent/"app/templates/concierge.html").read_text()
def test_one_interface_subnav_choices():
    for v in ("chat","board","apps","timeline","more"):
        assert f'data-view="{v}"' in HTML
    assert 'id="boardPanel"' in HTML and "loadBoard" in HTML
    assert HTML.count('id="boardBtn"')==1  # board integrated, not a second interface
def test_industry_composer_and_chips():
    assert '<textarea id="talk"' in HTML and "!e.shiftKey" in HTML
    assert 'id="composer"' in HTML and 'id="chips"' in HTML
    for chip in ("Where am I?","What can you do?","Snapshot","Confirm"):
        assert chip in HTML
    assert "choiceRow" in HTML  # decision choices inside dialogue
def test_avatar_speaks_replies_toggle():
    assert 'id="speakToggle"' in HTML and "aria-pressed" in HTML
    assert "speechSynthesis" in HTML and "deeSpeakReplies" in HTML
    assert "speak(r.reply" in HTML and "classList.add('speaking')" in HTML
def test_dialogue_prominence():
    assert ".msg.you{align-self:flex-end" in HTML
    assert "#thread{flex:1" in HTML
