"""DentaMate: the Streamlit user interface.

Run it with:  streamlit run app.py

HOW STREAMLIT WORKS: every click runs this whole file again from top to bottom.
Anything we want to remember between clicks is kept in st.session_state.
"""

import html

import streamlit as st

import config
from src import indexer, pdf_loader, qa, ui
from src.llm import LLMError

EXAMPLE_QUESTIONS = [
    "Which instruments or materials are mentioned?",
    "What precautions should I remember?",
    "What are the main steps of the procedure?",
]


# ---------------------------------------------------------------------------
# Remembered values
# ---------------------------------------------------------------------------
def reset_lecture() -> None:
    """Forget the current lecture and everything made from it."""
    st.session_state.lecture = None        # Details of the open lecture
    st.session_state.chat = []             # Questions and answers, newest first
    st.session_state.upload_error = ""
    # A file uploader keeps its file until its key changes. Counting up gives
    # all uploaders a new key, which empties them.
    st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1


# ---------------------------------------------------------------------------
# Uploading a lecture
# ---------------------------------------------------------------------------
def open_lecture(uploaded_file) -> None:
    """Read and index an uploaded PDF, then remember it."""
    pdf_bytes = uploaded_file.getvalue()
    try:
        with ui.loading("Reading your lecture..."):
            pages, page_count = pdf_loader.load_pages(pdf_bytes)
            collection = indexer.index_lecture(pdf_bytes, pages)
    except (pdf_loader.PDFError, LLMError) as error:
        reset_lecture()
        st.session_state.upload_error = str(error)
    else:
        reset_lecture()
        st.session_state.lecture = {
            "name": uploaded_file.name,
            "page_count": page_count,
            "pages": pages,
            "collection": collection,
        }
    st.rerun()  # Draw the page again with the new state.


def upload_box(place: str) -> None:
    """Show an upload area. "place" makes the key of each one unique."""
    uploaded_file = st.file_uploader(
        "Upload a lecture PDF",
        type="pdf",
        key=f"upload_{place}_{st.session_state.upload_round}",
        help=f"Text PDFs only (not scans), up to {config.MAX_PAGES} pages.",
    )
    if uploaded_file is not None:
        open_lecture(uploaded_file)


def empty_state(place: str) -> None:
    """The friendly screen that every tab shows before a lecture is uploaded."""
    st.html(
        '<div class="dm-empty"><div class="dm-empty-icon">&#128214;</div>'
        "<h3>Upload a lecture PDF to get started</h3>"
        "<p>Your answers, quiz and checklist will all come from it.</p></div>"
    )
    if st.session_state.upload_error:
        ui.message_card(
            "We could not open this lecture", st.session_state.upload_error, "error"
        )
    upload_box(place)


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------
def show_sidebar() -> None:
    with st.sidebar:
        st.html(
            '<div class="dm-logo"><span>D</span><div><strong>DentaMate</strong>'
            "<small>Your lecture study partner</small></div></div>"
        )
        lecture = st.session_state.lecture
        if lecture is None:
            upload_box("sidebar")
        else:
            st.html(
                '<div class="dm-card dm-lecture"><small>Current lecture</small>'
                f"<strong>{html.escape(lecture['name'])}</strong>"
                f"<small>{lecture['page_count']} pages</small></div>"
            )
            missing = lecture["page_count"] - len(lecture["pages"])
            if missing:
                st.caption(
                    f"{missing} page(s) have no readable text (maybe pictures), "
                    "so DentaMate cannot use them."
                )
            if st.button("Switch lecture", width="stretch"):
                reset_lecture()
                st.rerun()
        st.html(f'<p class="dm-disclaimer">{config.DISCLAIMER}</p>')


# ---------------------------------------------------------------------------
# Tab 1: Ask
# ---------------------------------------------------------------------------
def show_answer(item: dict) -> None:
    """Draw one question with its answer card."""
    result = item["result"]
    question_html = ui.text_to_html(item["question"])

    if not result["found"]:
        st.html(
            f'<div class="dm-question">{question_html}</div>'
            '<div class="dm-card dm-notfound"><strong>Not found in your lecture'
            f"</strong>{ui.text_to_html(result['answer'])}</div>"
        )
        return

    arabic_html = ""
    if result["arabic_explanation"]:
        arabic_html = (
            '<div class="dm-arabic-box"><small>In simple Egyptian Arabic</small>'
            f"{ui.text_to_html(result['arabic_explanation'])}</div>"
        )
    badges = "".join(
        ui.page_badge(source["page"], source["text"]) for source in result["sources"]
    )
    st.html(
        f'<div class="dm-question">{question_html}</div>'
        f'<div class="dm-card">{ui.text_to_html(result["answer"])}{arabic_html}'
        f'<div class="dm-sources">{badges}</div></div>'
    )


def show_ask_tab() -> None:
    ui.tab_header(
        "Ask your lecture",
        "Ask anything. Answers come only from your lecture, with the page number.",
    )
    lecture = st.session_state.lecture
    if lecture is None:
        empty_state("ask")
        return

    explain_arabic = st.toggle(
        "Explain in simple Egyptian Arabic (keep English terms)",
        key="explain_arabic",
    )
    st.caption("Adds a short explanation of the hard terms under each answer.")

    # Example questions: clicking one asks it immediately.
    question = None
    with st.container(key="chips", horizontal=True):
        for example in EXAMPLE_QUESTIONS:
            if st.button(example):
                question = example

    typed_question = st.chat_input("Ask in English or Arabic...", max_chars=500)
    question = typed_question or question

    if question and question.strip():
        try:
            with ui.loading("Looking through your lecture..."):
                result = qa.answer_question(
                    lecture["collection"], question.strip(), explain_arabic
                )
            # insert(0, ...) puts the newest answer at the top.
            st.session_state.chat.insert(0, {"question": question, "result": result})
        except LLMError as error:
            ui.message_card("We could not answer this time", str(error), "error")

    # Each answer has its own keyed box, so only the new one is animated.
    total = len(st.session_state.chat)
    for position, item in enumerate(st.session_state.chat):
        with st.container(key=f"answer_{total - position}"):
            show_answer(item)


# ---------------------------------------------------------------------------
# Tab 4: About
# ---------------------------------------------------------------------------
def show_about_tab() -> None:
    ui.tab_header(
        "About DentaMate",
        "What it does, and why you can check every answer yourself.",
    )
    if st.session_state.lecture is None:
        empty_state("about")
    st.html(
        f"""
        <div class="dm-card"><h3>What it does</h3>
        <p>DentaMate helps dentistry students study one lecture at a time. It
        answers questions, explains hard terms in simple Egyptian Arabic, makes
        quizzes and turns procedures into checklists.</p></div>

        <div class="dm-card"><h3>How it avoids made-up answers</h3>
        <p>Answers come only from your lecture, always with page numbers. If the
        lecture does not cover your question, DentaMate says so instead of
        guessing. AI can still make mistakes, so open the page badge and check
        the source text.</p></div>

        <div class="dm-card"><h3>Your lecture and privacy</h3>
        <p>The text of your lecture is sent to Google Gemini to create the
        answers, and a searchable copy is kept on the computer that runs
        DentaMate. Do not upload patient information.</p></div>

        <div class="dm-card dm-notfound"><h3>Please remember</h3>
        <p>{config.DISCLAIMER}</p></div>

        <div class="dm-card"><h3>Credits</h3>
        <p>CS100x project, MSA University.</p>
        <p>Team: Student Name 1, Student Name 2, Student Name 3</p></div>
        """
    )


# ---------------------------------------------------------------------------
# The page itself
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(page_title="DentaMate", page_icon="🦷", layout="centered")
    if "lecture" not in st.session_state:
        reset_lecture()

    show_sidebar()
    ask_tab, about_tab = st.tabs(["Ask", "About"])
    with ask_tab:
        show_ask_tab()
    with about_tab:
        show_about_tab()


main()
