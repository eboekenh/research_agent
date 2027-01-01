# AI Research Agent

> An agentic research system built with **LangGraph** — combines tool use, memory, human-in-the-loop clarification, and local LLM inference to generate source-cited Markdown reports on any topic.

[![Python](https://img.shields.io/badge/Python-3.10+-1f6feb?logo=python&logoColor=white)](https://www.python.org/)
[![LangGraph](https://img.shields.io/badge/LangGraph-StateGraph-01696F)](https://github.com/langchain-ai/langgraph)
[![Ollama](https://img.shields.io/badge/Ollama-local%20LLM-28251D)](https://ollama.ai/)
[![Flask](https://img.shields.io/badge/Flask-REST%20%2B%20SSE-7A7974)](https://flask.palletsprojects.com/)
[![License](https://img.shields.io/badge/License-MIT-444444)](LICENSE)

---

**Live demo:** [ecems-research-agent.streamlit.app](https://ecems-research-agent.streamlit.app). It shows a saved example. For your own research you enter a Gemini key, which is used for your session only.

> **Demo asleep?** Streamlit puts the app to sleep after 12 hours without visitors. Click **"Yes, get this app back up!"** and it opens after a short wait.

## Why this project

Most "AI research" demos hallucinate confidently and call it done. This project takes the opposite stance: **the report is written from retrieved web sources, the model is asked to cite them, and the agent pauses to scope the question before it searches.** It is a small but honest implementation of the patterns real agentic systems need — tool use, orchestrated state, human-in-the-loop, and persistent memory — deliberately kept simple enough to read in one sitting.

Built as part of my applied agentic-AI work. A good companion piece alongside the rest of my portfolio at **[github.com/eboekenh](https://github.com/eboekenh)**.

---

## What it does

```
User enters topic
   ↓
Agent generates clarifying questions  ──  LangGraph  interrupt()
   ↓                                        (pauses the graph)
User answers
   ↓
Agent searches the web (10 results by default, via DuckDuckGo)
   ↓
Agent synthesizes findings through a local LLM (Ollama)
   ↓
Agent writes a structured Markdown report with inline citations
   ↓
Session state + report persisted to SQLite and /reports
```

**Core capabilities**

| | |
|---|---|
| **Human-in-the-loop** | The graph pauses with `interrupt()` / resumes with `Command(resume=...)` — the agent refuses to guess scope |
| **Tool use** | DuckDuckGo search; the results feed the research notes |
| **Local inference** | Runs entirely through Ollama — no API keys; only the search query leaves the host |
| **Memory / persistence** | Graph state is kept in memory during a session; finished reports are archived in SQLite |
| **Source-grounded output** | Retrieved sources are stored with each report; the model is asked for inline citations and a sources list |
| **Dual interface** | CLI for power users; Flask web app with SSE streaming for progress + rendered output |

---

## Architecture

```mermaid
flowchart TD
    UI[CLI or Flask web app] --> A
    subgraph LangGraph StateGraph
        A[clarify: asks 3 to 5 questions and pauses] --> B[research: web search and notes]
        B --> C[write_report: Markdown report]
        C --> D[save_report: file in reports/]
    end
    A -.-> LLM[Ollama, local model]
    B -.-> LLM
    C -.-> LLM
    B -.-> DDG[DuckDuckGo search]
    D --> DB[(SQLite history, saved by the CLI or web app)]
```

The agent is a LangGraph `StateGraph` with four nodes. Each node reads and writes a shared, typed state.

| Node | Responsibility | Key primitives |
|------|----------------|----------------|
| **1 · clarify** | Generate 3 to 5 scoping questions, pause for the user | `interrupt()` / `Command(resume=)` |
| **2 · research** | Search the web (10 results by default) and let the model turn them into notes with source numbers | `ddgs`, Ollama via `langchain-ollama` |
| **3 · write_report** | Write a structured Markdown report from the notes | Prompt template |
| **4 · save_report** | Save the report to `reports/` | File system |

After the graph has finished, the CLI or the web app stores the session in SQLite.

State shape:

```python
class ResearchState(TypedDict):
    topic: str
    clarifications: str
    research_notes: str
    sources: list[dict]          # url · title
    report: str
    report_path: str
```

---

## Quick start

### Prerequisites
- Python 3.10+
- [Ollama](https://ollama.ai/) installed and running locally

### Install

```bash
git clone https://github.com/eboekenh/research_agent.git
cd research_agent
pip install -r requirements.txt
ollama pull llama3.2:3b
```

### Run — CLI

```bash
python research_agent.py
```

You'll be prompted for a topic, then asked clarifying questions, then shown the final report path.

### Run — Web app

```bash
python web_app/app.py
# open http://localhost:5000
```

The web UI adds:
- Live SSE progress ("searching", "synthesizing", "writing")
- Rendered Markdown with copy + download
- Searchable history sidebar (all past sessions)

---

## Configuration

| Variable | Default | Description |
|---|---|---|
| `OLLAMA_MODEL` | `llama3.2:3b` | Any Ollama-available model (e.g. `llama3.1:8b`, `mistral`) |
| `DATABASE_URL` | `sqlite:///research_agent.db` | SQLAlchemy connection string |
| `SEARCH_MAX_RESULTS` | `10` | Maximum number of web results per run |
| `FLASK_HOST` | `127.0.0.1` | Address of the web app; only reachable from this computer by default |
| `FLASK_PORT` | `5000` | Port of the web app |
| `FLASK_DEBUG` | `False` | Flask debug mode |

Example:

```bash
OLLAMA_MODEL=llama3.1:8b python research_agent.py
```

Copy `.env.example` to `.env` for a project-local override.

---

## Project structure

```
├── graph.py                    # LangGraph StateGraph — orchestration core
├── research_agent.py           # CLI entry point
├── db.py                       # SQLAlchemy models + session helpers
├── web_app/
│   ├── app.py                  # Flask REST + SSE server
│   ├── templates/index.html    # Single-page UI
│   └── static/style.css
├── tests/
│   └── test_graph.py           # Graph-level tests
├── reports/                    # Generated Markdown reports
├── docs/
│   ├── TECHNICAL_DOCUMENTATION.md
│   └── BUSINESS_REPORT.md
├── .env.example
└── requirements.txt
```

---

## Design decisions worth calling out

- **Local LLM by default.** Using Ollama keeps the cost and privacy story clean — useful for anyone running this against sensitive topics. Swapping to a hosted model is a one-line change.
- **Human-in-the-loop is the *first* node, not an afterthought.** Most "research agent" demos skip clarification and pay for it in wasted retrieval. The `interrupt()`/`Command(resume=)` pattern is cheap to implement and dramatically improves output quality.
- **Typed state instead of a grab-bag dict.** The `ResearchState` TypedDict makes the graph readable and makes future nodes easy to plug in.
- **Separation of orchestration (graph.py), interface (CLI / Flask), and persistence (db.py).** Each layer is independently testable; `tests/test_graph.py` runs the whole graph with a fake model and a fake search.
- **Report artifacts are first-class.** Reports land in `reports/` as versioned Markdown *and* in SQLite — one for humans, one for programmatic retrieval.

---

## Limitations

- Citations are requested in the prompt but not checked automatically. The quality depends on the model: the sample report `reports/ai_in_education.md` lists its references without links.
- The agent reads search result snippets, not the full pages.
- LangGraph runs the `clarify` node again when the session resumes, so the questions are generated twice. Splitting the node would save one model call.
- A running session is lost when the process stops, because the graph state is kept in memory.

---

## Tests

```bash
pip install pytest
pytest -q
```

---

## Extending the agent

Common extension points and where to start:

| Goal | Change |
|---|---|
| Add a new tool (e.g. arXiv, internal wiki) | Add a node in `graph.py` next to `research` |
| Swap the LLM provider | Replace the `langchain-ollama` client in `graph.py` |
| Add evaluation / scoring | Add a `score` node after `write_report` and persist metrics in `db.py` |
| Add multi-agent critique | Add a `critique` subgraph between `write_report` and `save_report` |

---

## Tech stack

| Layer | Choice |
|---|---|
| Orchestration | [LangGraph](https://github.com/langchain-ai/langgraph) `StateGraph` with `interrupt()` / `Command(resume=)` |
| LLM runtime | [Ollama](https://ollama.ai/) (local) via [`langchain-ollama`](https://python.langchain.com/docs/integrations/llms/ollama/) |
| Retrieval tool | [DuckDuckGo Search](https://pypi.org/project/ddgs/) |
| Backend | [Flask](https://flask.palletsprojects.com/) + Server-Sent Events |
| Storage | [SQLite](https://www.sqlite.org/) + [SQLAlchemy](https://www.sqlalchemy.org/) |
| Frontend | Vanilla JS + [marked.js](https://marked.js.org/) |

---

## Further reading

- **[Technical documentation](docs/TECHNICAL_DOCUMENTATION.md)** — architecture deep-dive, API reference, design decisions
- **[Business report](docs/BUSINESS_REPORT.md)** — problem framing, use cases, ROI analysis
- **[Contributing](CONTRIBUTING.md)**  ·  **[Changelog](CHANGELOG.md)**

---

## License

MIT — see [LICENSE](LICENSE).

---

<p align="center">
  Built by <a href="https://github.com/eboekenh">Ecem Bökenheide</a>  ·  Berlin, Germany<br/>
  <sub>Part of a broader portfolio on applied agentic AI, evaluation, and prototype-to-product engineering.</sub>
</p>
