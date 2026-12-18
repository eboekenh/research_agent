"""
Unit tests for the AI Research Agent graph module.

Run with:
    pytest tests/ -v
"""

import pytest
from unittest.mock import MagicMock


# ---------------------------------------------------------------------------
# ResearchState tests
# ---------------------------------------------------------------------------

def test_research_state_fields():
    """ResearchState TypedDict should accept all expected fields."""
    from graph import ResearchState

    state: ResearchState = {
        "topic": "Quantum computing",
        "clarifications": "Focus on hardware advances",
        "research_notes": "Some notes here",
        "sources": [{"title": "Example", "url": "https://example.com", "snippet": "..."}],
        "report": "# Report\nContent here",
        "report_path": "reports/quantum_computing.md",
    }

    assert state["topic"] == "Quantum computing"
    assert isinstance(state["sources"], list)
    assert len(state["sources"]) == 1


# ---------------------------------------------------------------------------
# build_graph tests
# ---------------------------------------------------------------------------

def test_build_graph_returns_graph():
    """build_graph() should return a compiled LangGraph StateGraph."""
    from graph import build_graph

    graph = build_graph()
    assert graph is not None


def test_build_graph_accepts_progress_callback():
    """build_graph() should accept an optional on_progress callback."""
    from graph import build_graph

    callback = MagicMock()
    graph = build_graph(on_progress=callback)
    assert graph is not None


# ---------------------------------------------------------------------------
# Full workflow, with a fake model and a fake web search
# ---------------------------------------------------------------------------

def test_workflow_pauses_then_writes_report(tmp_path, monkeypatch):
    """The graph should stop for the user's answers, then search, write and save."""
    import graph as graph_module
    from langgraph.types import Command

    monkeypatch.chdir(tmp_path)
    prompts, searches = [], []

    class FakeModel:
        def invoke(self, prompt):
            prompts.append(prompt)
            return MagicMock(content=f"# Answer {len(prompts)}")

    class FakeSearch:
        def text(self, query, max_results):
            searches.append((query, max_results))
            return [{"title": "Example", "href": "https://example.com", "body": "A fact"}]

    monkeypatch.setattr(graph_module, "ChatOllama", lambda **kwargs: FakeModel())
    monkeypatch.setattr(graph_module, "DDGS", FakeSearch)
    monkeypatch.setattr(graph_module, "SEARCH_MAX_RESULTS", 3)

    graph = graph_module.build_graph()
    config = {"configurable": {"thread_id": "test"}}

    paused = graph.invoke({"topic": "Heat pumps"}, config)
    assert paused["__interrupt__"][0].value == "# Answer 1"
    assert searches == []

    result = graph.invoke(Command(resume="Focus on costs"), config)
    assert searches == [("Heat pumps Focus on costs", 3)]
    assert "https://example.com" in prompts[-2]  # the notes prompt, before the report prompt
    assert result["sources"] == [{"url": "https://example.com", "title": "Example"}]
    assert (tmp_path / "reports" / "heat_pumps.md").read_text(encoding="utf-8") == result["report"]


# ---------------------------------------------------------------------------
# db module tests
# ---------------------------------------------------------------------------

@pytest.fixture
def temp_db(tmp_path, monkeypatch):
    """Point the db module to a temporary database, so that real history stays untouched."""
    import db
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker

    engine = create_engine(f"sqlite:///{tmp_path / 'test.db'}")
    monkeypatch.setattr(db, "engine", engine)
    monkeypatch.setattr(db, "SessionLocal", sessionmaker(bind=engine))
    db.init_db()
    yield db
    engine.dispose()


def test_init_db_creates_tables(temp_db):
    """init_db() should create the research table."""
    from sqlalchemy import inspect

    assert "researches" in inspect(temp_db.engine).get_table_names()


def test_save_research_stores_record(temp_db):
    """save_research() should persist a record that can be queried back."""
    research_id = temp_db.save_research(
        topic="Test Topic",
        clarifications="No clarifications",
        report="# Test Report",
        report_path="reports/test.md",
        sources=[{"title": "Src", "url": "https://src.com"}],
    )

    assert [r["topic"] for r in temp_db.get_all_researches()] == ["Test Topic"]
    assert temp_db.get_research(research_id)["report"] == "# Test Report"


# ---------------------------------------------------------------------------
# CLI progress helper tests
# ---------------------------------------------------------------------------

def test_cli_progress_prints(capsys):
    """cli_progress() should print a message to stdout."""
    from research_agent import cli_progress

    cli_progress("research", "Searching the web...")
    captured = capsys.readouterr()
    assert "Searching the web..." in captured.out


def test_cli_progress_unknown_step(capsys):
    """cli_progress() should handle unknown step keys gracefully."""
    from research_agent import cli_progress

    cli_progress("unknown_step", "Some message")
    captured = capsys.readouterr()
    assert "Some message" in captured.out
