from pathlib import Path

from app.services.concierge_orchestrator import DEE_SYSTEM_PROMPT, smalltalk_reply

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()


def test_dee_holds_friendly_conversation_without_llm():
    for text in ("hi", "Hello Dee", "how are you?", "who are you?",
                 "what can you do?", "thanks", "tell me a joke",
                 "I'm tired"):
        reply = smalltalk_reply(text)
        assert reply and len(reply) > 30, text
    assert "Dee" in smalltalk_reply("hi")
    assert "DeoShop" in smalltalk_reply("what can you do?")


def test_real_asks_still_route_not_smalltalk():
    for text in ("flip products status", "search nasa",
                 "find me a house in Queens", "snapshot"):
        assert smalltalk_reply(text) is None, text


def test_dee_instructions_helpful_friendly():
    low = DEE_SYSTEM_PROMPT.lower()
    for word in ("helpful", "friendly", "witty", "sarcastic", "honest"):
        assert word in low


def test_face_visible_in_chat_first_viewport():
    # Face lives inside the chat card, before Goal cards/profile/init,
    # with Dee's greeting already in the thread.
    assert HTML.index('id="deeChat"') < HTML.index('id="deeFace"')
    assert HTML.index('id="deeFace"') < HTML.index("Goal cards")
    assert HTML.index('id="deeFace"') < HTML.index('id="profilePrompt"')
    assert 'id="deePortrait"' in HTML and 'id="deeVideo"' in HTML
    assert "Hey Deo" in HTML
