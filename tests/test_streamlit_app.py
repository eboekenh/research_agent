"""The hosted demo, with a fake model and a fake web search."""

from types import SimpleNamespace

from streamlit.testing.v1 import AppTest


def test_demo_asks_first_and_then_writes_the_report(monkeypatch):
    import graph
    import langchain_google_genai

    used_keys = []

    class FakeModel:
        def __init__(self, **kwargs):
            used_keys.append(kwargs["google_api_key"])

        def invoke(self, prompt):
            if "clarifying questions" in prompt:
                return SimpleNamespace(content="1. Which country?")
            return SimpleNamespace(content="# Fake report")

    class FakeSearch:
        def text(self, query, max_results):
            return [{"href": "https://example.com", "title": "Example", "body": "Text"}]

    monkeypatch.setattr(langchain_google_genai, "ChatGoogleGenerativeAI", FakeModel)
    monkeypatch.setattr(graph, "DDGS", FakeSearch)

    app = AppTest.from_file("../streamlit_app.py", default_timeout=30).run()
    assert not app.exception
    app.text_input[0].set_value("visitor-key")
    app.text_input[1].set_value("Heat pumps").run()
    app.button[0].click().run()
    assert any("Which country?" in m.value for m in app.markdown)
    assert "result" not in app.session_state

    app.text_area[0].set_value("Germany").run()
    app.button[1].click().run()
    assert not app.exception
    assert any("# Fake report" in m.value for m in app.markdown)
    assert used_keys == ["visitor-key"]


def test_demo_in_german():
    app = AppTest.from_file("../streamlit_app.py", default_timeout=30).run()
    app.radio[0].set_value("Deutsch").run()
    assert not app.exception
    assert app.button[0].label == "Stell mir zuerst Fragen"
