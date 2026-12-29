"""Interface language: English is the source text, German comes from the table below."""
import streamlit as st

GERMAN = {
    "Asks questions first, then searches the web and writes a report with sources.":
        "Stellt zuerst Fragen, sucht dann im Internet und schreibt einen Bericht mit Quellen.",
    "Start a research":
        "Recherche starten",
    "Saved example":
        "Gespeichertes Beispiel",
    "Report from an earlier run. Facts and sources were not checked by a person.":
        "Bericht aus einem früheren Lauf, auf Englisch. Fakten und Quellen hat kein Mensch geprüft.",
    "Your Gemini API key":
        "Dein Gemini API Schlüssel",
    "Used for this session only and not saved. Create one in [Google AI Studio](https://aistudio.google.com/app/apikey). Without a key you can read the saved example.":
        "Der Schlüssel gilt nur für diese Sitzung und wird nicht gespeichert. Erstellen kannst du ihn im [Google AI Studio](https://aistudio.google.com/app/apikey). Ohne Schlüssel kannst du das gespeicherte Beispiel lesen.",
    "Topic":
        "Thema",
    "For example: heat pumps in old buildings":
        "Zum Beispiel: Wärmepumpen im Altbau",
    "Ask me questions first":
        "Stell mir zuerst Fragen",
    "The agent is thinking about the scope...":
        "Der Agent überlegt, was er wissen muss ...",
    "The model did not answer. Please check the key and its limits.":
        "Das Modell hat nicht geantwortet. Bitte prüfe den Schlüssel und sein Limit.",
    "**The agent stops here and waits for you**":
        "**Hier hält der Agent an und wartet auf dich**",
    "Your answers":
        "Deine Antworten",
    "Search and write the report":
        "Suchen und Bericht schreiben",
    "Searching the web and writing. This can take a minute.":
        "Der Agent sucht im Internet und schreibt. Das kann eine Minute dauern.",
    "The search or the model failed. Please try again in a moment.":
        "Die Suche oder das Modell hat nicht funktioniert. Bitte versuche es gleich noch einmal.",
    "Sources found ({n})":
        "Gefundene Quellen ({n})",
    "Download as Markdown":
        "Als Markdown herunterladen",
    "New research":
        "Neue Recherche",
}


def choose_language(place=st) -> None:
    """Show the language switch. It starts in German for German browsers."""
    if "language_choice" not in st.session_state:
        locale = getattr(getattr(st, "context", None), "locale", None) or ""
        first = "Deutsch" if locale.lower().startswith("de") else "English"
        st.session_state.language_choice = st.session_state.get("language", first)
    # The widget key is dropped when a visitor changes the page, "language" stays.
    st.session_state.language = place.radio(
        "Language / Sprache", ["English", "Deutsch"], horizontal=True, key="language_choice"
    )


def is_german() -> bool:
    return st.session_state.get("language") == "Deutsch"


def t(text: str, **values) -> str:
    """Translate one interface text and fill in its values."""
    text = GERMAN.get(text, text) if is_german() else text
    return text.format(**values) if values else text
