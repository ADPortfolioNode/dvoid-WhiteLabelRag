"""Chat is all pages, main IO, face of the app (Deo 2026-12-22):
"Chat is all pages its the main io to the app / Concierge ad[ds] the
function of the app / The face of the app is the chat / Its the whole
point of pocketpro". Classic Basic RAG is not a separate dead page:
Dee answers conversation herself there, RAG is a function she adds,
inference visible on every reply, every routed page opens with Dee.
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
    assert "main IO on every page" in js and "deeInference" in js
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
    assert "message-inference" in html and "rag.inference" in html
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
    assert j["always_infers"] is True and "I infer" in j["inference"]
    assert "I infer" in rag["inference"]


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
    assert j["always_infers"] is True and "added the advanced RAG function" in j["inference"]


def test_no_documents_inference_unknown_not_no(app):
    class Stub:
        def query_documents(self, query, n_results=3, workflow_type="basic",
                            force_internet_search=False):
            return {"rag_response": {"text": "I couldn't find any relevant "
                                             "documents to answer your question.",
                                     "sources": [], "workflow": workflow_type},
                    "internet_search_response": None}
    with patch("app.api.routes.get_rag_manager", return_value=Stub()):
        j = app.test_client().post(
            "/api/query", json={"query": "what does the document say"}).get_json()
    assert "unknown, not a no" in j["inference"]
    assert "upload/scan" in j["inference"]


def test_talk_every_branch_always_infers(app):
    client = app.test_client()
    for text in ("hi", "snapshot", "admin elevation", "init scan"):
        j = client.post("/api/concierge/talk",
                        json={"text": text, "page": "/jarvis"}).get_json()
        assert j["reply"], text
        assert j["always_infers"] is True and "I infer" in j["inference"], text
