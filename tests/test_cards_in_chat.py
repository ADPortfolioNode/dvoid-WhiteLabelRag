from pathlib import Path
HTML=(Path(__file__).parent.parent/"app/templates/concierge.html").read_text()

def test_cards_chip_opens_deck_in_thread():
    assert 'id="cardsChip"' in HTML and "openCardDeck" in HTML
    assert "addCard('▦ Cards" in HTML and "msg cardMsg" in HTML

def test_every_card_area_reachable_from_chat():
    for fn in ("goalsCard","appsCard","timelineCard","pillarsCard",
               "searchFilesCard","adminCard","profileCard"):
        assert f"function {fn}" in HTML or f"async function {fn}" in HTML
    # snapshot + board results render as in-thread cards too
    assert "addCard('📸 Dojo builds PM snapshot'" in HTML
    assert "addCard('▦ Dee board'" in HTML

def test_card_actions_same_handlers_as_views():
    # shared handlers, not copies: views and in-thread cards call these
    for fn in ("planWrite","confirmWrite","undoWrite","listFiles","readFile"):
        assert f"async function {fn}" in HTML
    assert "document.getElementById('planBtn').onclick=()=>planWrite()" in HTML
    assert "mk('Plan write',planWrite)" in HTML
    assert "taskCall('/api/concierge/search'" in HTML
    assert "sayInChat" in HTML  # choices = typed = tapped, one send path

def test_subnav_views_kept_nothing_removed():
    for v in ("chat","board","apps","timeline","more"):
        assert f'data-view="{v}"' in HTML
    for cid in ("boardPanel","appDashboard","designPillars","goalCard"):
        assert cid in HTML
