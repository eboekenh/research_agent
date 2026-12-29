"""Hosted demo of the research agent.

The workflow is the same as in the command line version. Visitors use their own
Gemini key, because a hosted app cannot reach a local Ollama model.

Run with:
    streamlit run streamlit_app.py
"""

import tempfile
import uuid
from pathlib import Path

import streamlit as st
from langgraph.types import Command

from graph import build_graph
from language import choose_language, t

MODEL = "gemini-3.6-flash"
EXAMPLE = Path(__file__).parent / "reports" / "ai_in_healthcare.md"
EMPTY = {"clarifications": "", "research_notes": "", "sources": [], "report": "", "report_path": ""}

st.set_page_config(page_title="AI Research Agent", page_icon="🔎")
choose_language()
st.title("AI Research Agent")
st.write(t("Asks questions first, then searches the web and writes a report with sources."))


def make_llm(key: str):
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(model=MODEL, google_api_key=key, temperature=0.7)


def reset() -> None:
    for name in ("graph", "config", "questions", "result"):
        st.session_state.pop(name, None)


run_tab, example_tab = st.tabs([t("Start a research"), t("Saved example")])

with example_tab:
    st.info(t("Report from an earlier run. Facts and sources were not checked by a person."))
    st.markdown(EXAMPLE.read_text(encoding="utf-8"))

with run_tab:
    key = st.text_input(t("Your Gemini API key"), type="password")
    st.caption(t(
        "Used for this session only and not saved. Create one in "
        "[Google AI Studio](https://aistudio.google.com/app/apikey). "
        "Without a key you can read the saved example."
    ))
    topic = st.text_input(t("Topic"), placeholder=t("For example: heat pumps in old buildings"))

    if st.button(t("Ask me questions first"), type="primary", disabled=not (key and topic.strip())):
        reset()
        graph = build_graph(llm=make_llm(key), reports_dir=tempfile.mkdtemp())
        config = {"configurable": {"thread_id": str(uuid.uuid4())}}
        try:
            with st.spinner(t("The agent is thinking about the scope...")):
                graph.invoke({"topic": topic.strip(), **EMPTY}, config)
            task = graph.get_state(config).tasks[0]
            st.session_state.update(
                graph=graph, config=config, questions=task.interrupts[0].value
            )
        except Exception:
            st.error(t("The model did not answer. Please check the key and its limits."))

    if "questions" in st.session_state and "result" not in st.session_state:
        st.markdown(t("**The agent stops here and waits for you**"))
        st.markdown(st.session_state.questions)
        answers = st.text_area(t("Your answers"))
        if st.button(t("Search and write the report"), disabled=not answers.strip()):
            try:
                with st.spinner(t("Searching the web and writing. This can take a minute.")):
                    st.session_state.result = st.session_state.graph.invoke(
                        Command(resume=answers), st.session_state.config
                    )
                st.rerun()
            except Exception:
                st.error(t("The search or the model failed. Please try again in a moment."))

    if "result" in st.session_state:
        result = st.session_state.result
        st.markdown(result["report"])
        with st.expander(t("Sources found ({n})", n=len(result["sources"]))):
            for source in result["sources"]:
                st.markdown(f"- [{source['title']}]({source['url']})")
        st.download_button(t("Download as Markdown"), result["report"], "report.md")
        st.button(t("New research"), on_click=reset)
