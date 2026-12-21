from pathlib import Path

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()


def test_chat_is_first_card_before_goal_profile_init():
    assert HTML.index('id="deeChat"') < HTML.index("Goal cards")
    assert HTML.index('id="deeChat"') < HTML.index('id="profilePrompt"')
    assert HTML.index('id="deeChat"') < HTML.index('id="initScan"')
    assert "Chat with Dee" in HTML


def test_chat_composer_prominent():
    assert 'id="talk" autofocus' in HTML
    assert 'id="send"' in HTML
    assert "e.key==='Enter'" in HTML
