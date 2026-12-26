"""Magazine conversation (Deo 2026-12-25): streamline Root chat to a
conversation, magazine style — masthead/dateline, contents-line subnav,
serif article column, byline kickers, pull-quote inference, contents-link
chips, cards folded as sidebars. One clean chat; handlers unchanged."""
from pathlib import Path

HTML = (Path(__file__).parent.parent / "app/templates/concierge.html").read_text()


def test_masthead_and_contents_line():
    assert 'id="mastKicker"' in HTML
    assert "PocketProRoot · The Main Thread" in HTML
    assert "font-family:var(--serif)" in HTML
    assert "#subnav button[aria-selected=\"true\"]" in HTML


def test_turns_are_article_not_bubbles():
    assert '.msg.her::before{content:"Dee — DeoistHost"' in HTML
    assert '.msg.you::before{content:"Deo asks"' in HTML
    assert ".msg.inference" in HTML and "pull-quote" in HTML
    assert "max-width:72ch" in HTML  # article measure


def test_chips_contents_links_cards_sidebar():
    assert "#chips #searchChip" in HTML  # search stays prominent
    assert ".msg.cardMsg" in HTML and "3px double" in HTML
    assert 'id="cardsChip"' in HTML  # cards folded, not removed


def test_speaker_prefix_stripped_kicker_names_speaker():
    assert "DeoistHost \\(Dee\\)|Dee|You|Inference" in HTML
    assert '<div class="msg her">Hey Deo' in HTML
    assert "Continue —" in HTML


def test_one_clean_chat_handlers_kept():
    for marker in ('id="talk" autofocus', 'id="send"', 'id="micBtn"',
                   'id="speakToggle"', 'id="searchTarget"',
                   "data-view=\"board\"", "data-view=\"apps\"",
                   "data-view=\"timeline\"", "data-view=\"more\"",
                   "sayInChat", "openCardDeck"):
        assert marker in HTML, marker
