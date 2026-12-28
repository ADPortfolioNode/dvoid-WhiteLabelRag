"""Chat is all pages, main IO, face of the app (Deo 2026-12-22):
"Chat is all pages its the main io to the app / Concierge ad[ds] the
function of the app / The face of the app is the chat / Its the whole
point of pocketpro". Classic Basic RAG is not a separate dead page:
Dee answers conversation herself there, RAG is a function she adds,
inference metadata on every reply, every routed page opens with Dee.
"""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).parent.parent
PAGES = ["/", "/classic", "/chat", "/assistants", "/jarvis"]


def test_every_routed_page_carries_dee_chat_face(app):
    client = app.test_client()
    for page in PAGES:
        html = client.get(page).get_data(as_text=True)
        assert "dee-chat-shell.js" in html, page
        assert "Chat with Dee" in html, page


def test_shell_is_dee_first_with_inference_and_never_silence():
    js = (ROOT / "app/static/js/dee-chat-shell.js").read_text()
    assert "insertBefore(shell, document.body.firstChild)" in js
    assert "main IO on every page" in js and "add(data.inference" not in js
    assert "Dee is thinking" in js and "90000" in js
    assert "did not reach me cleanly" in js and "btn.disabled = false" in js
    # voice = same send handler; honest unsupported-browser message
    assert "SpeechRecognition" in js and "voice is not supported" in js
    # no duplicate Dee where native chat already is her
    assert "getElementById('deeChat')" in js
    assert "getElementById('chatForm')" in js


def test_classic_chat_is_dee_not_basic_rag_dead_end(app):
    html = app.test_client().get("/classic").get_data(as_text=True)
    assert "◉ Chat with Dee" in html
    assert "Talk to Dee — ask anything" in html
    assert "Dee function:" in html
    assert "message-inference" not in html  # fluid: no dump
    assert "Dee is thinking" in html and "AbortController" in html


def test_dee_question_on_classic_answered_by_dee_with_inference(app):
    # Deo's screenshot: "dee?" -> "couldn't find relevant documents".
    client = app.test_client()
    with patch("app.api.routes.get_rag_manager",
               side_effect=AssertionError("RAG must not run for Dee talk")):
        j = client.post("/api/query", json={"query": "dee?",
                                            "workflow_type": "basic",
                                            "page": "/classic"}).get_json()
    rag = j["rag_response"]
    assert "Right here, Deo" in rag["text"]
    assert "couldn't find any relevant documents" not in rag["text"]
    assert rag["workflow"] == "dee" and j["dee"]["function"] == "conversation"
    assert j["new_info"] is False and j["inference"] == ""


def test_document_question_rag_is_function_dee_adds_with_inference(app):
    class Stub:
        def query_documents(self, query, n_results=3, workflow_type="basic",
                            force_internet_search=False):
            return {"rag_response": {"text": "stub answer",
                                     "sources": ["doc.txt"],
                                     "workflow": workflow_type,
                                     "context_used": True},
                    "internet_search_response": None}
    with patch("app.api.routes.get_rag_manager", return_value=Stub()):
        j = app.test_client().post(
            "/api/query", json={"query": "what does the document say",
                                "workflow_type": "advanced"}).get_json()
    assert j["rag_response"]["workflow"] == "advanced"
    assert j["dee"] == {"app": "DeoistHost (Dee)", "function": "advanced RAG"}
    assert j["inference"] == "stub answer"  # conclusion in reply


def test_no_documents_asks_before_internet(app):
    # Deo 2026-12-27: RAG first, local miss -> Dee ASKS, waits
    # for his word; explicit use_internet_search is that word.
    class Stub:
        def query_documents(self, query, n_results=3, workflow_type="basic",
                            force_internet_search=False):
            return {"rag_response": {"text": "I couldn't find any relevant "
                                             "documents to answer your question.",
                                     "sources": [], "workflow": workflow_type},
                    "internet_search_response": None}
    from app.services.resource_search import resource_search as real_rs
    ddg = ('<a class="result__a" href="https://example.com/doc">Document guide</a>'
           '<a class="result__snippet" href="https://example.com/doc">'
           'What the document say guide explains the document.</a>')
    with patch("app.api.routes.get_rag_manager", return_value=Stub()), \
         patch("app.services.resource_search.resource_search",
               side_effect=lambda q: real_rs(q, fetcher=lambda u: ddg, env={})):
        j = app.test_client().post(
            "/api/query", json={"query": "what does the document say"}).get_json()
        # Default: no unasked internet — conversational ask.
        assert j["awaiting_search"] is True
        assert "Want me to find" in j["rag_response"]["text"]
        assert j["internet_search_response"] is None
        j = app.test_client().post(
            "/api/query", json={"query": "what does the document say",
                                "use_internet_search": True}).get_json()
    text = j["rag_response"]["text"]
    assert text.startswith("Here's what I found")
    assert not text.lower().startswith("i don't know")
    assert "couldn't find" not in text and "[1]" in text
    assert j["inference"] and j["inference"] in text
    assert j["internet_search_response"]["quantified"]["results_relevant"] >= 1


def test_talk_every_branch_always_infers(app):
    client = app.test_client()
    for text in ("hi", "snapshot", "admin elevation", "init scan"):
        j = client.post("/api/concierge/talk",
                        json={"text": text, "page": "/jarvis"}).get_json()
        assert j["reply"], text
        assert j["always_infers"] is bool(j["inference"]), text
        if j["inference"]:
            assert j["inference"] in j["reply"], text
