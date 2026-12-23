"""DentaMate: the Streamlit user interface.

Run it with:  streamlit run app.py

HOW STREAMLIT WORKS: every click runs this whole file again from top to bottom.
Anything we want to remember between clicks is kept in st.session_state.
"""

import html

import streamlit as st

import config
from src import indexer, pdf_loader, qa, quiz, ui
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
    st.session_state.quiz = None           # The running quiz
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
# Tab 2: Quiz
# ---------------------------------------------------------------------------
def start_quiz(questions: list[dict]) -> None:
    """Begin at the first question with no answers."""
    st.session_state.quiz = {
        "questions": questions,
        "position": 0,                       # Which question is on the screen
        "answers": [None] * len(questions),  # The option chosen for each one
    }


def show_quiz_setup(lecture: dict) -> None:
    """Screen 1: choose the number of questions and generate them."""
    count = st.slider(
        "How many questions?", config.MIN_QUESTIONS, config.MAX_QUESTIONS, 5
    )
    st.caption("Each question comes from a page of your lecture.")
    if st.button("Generate quiz", type="primary"):
        try:
            with ui.loading("Writing questions from your lecture..."):
                questions = quiz.generate_quiz(lecture["pages"], count)
        except LLMError as error:
            ui.message_card("We could not make the quiz", str(error), "error")
        else:
            start_quiz(questions)
            st.rerun()


def show_quiz_question(state: dict) -> None:
    """Screen 2: one question. After an answer, show the feedback."""
    position = state["position"]
    total = len(state["questions"])
    question = state["questions"][position]
    chosen = state["answers"][position]
    answered = chosen is not None

    st.progress(
        (position + answered) / total, text=f"Question {position + 1} of {total}"
    )
    st.html(
        f'<div class="dm-card dm-quiz-question">'
        f"{ui.text_to_html(question['question'])}</div>"
    )

    if not answered:
        with st.container(key=f"options_{position}"):
            for number, option in enumerate(question["options"]):
                if st.button(
                    ui.escape_markdown(option),
                    key=f"option_{position}_{number}",
                    width="stretch",
                ):
                    state["answers"][position] = number
                    st.rerun()
        return

    # The student answered: show the options again, now with colors. The words
    # matter too, because some people cannot see the color difference.
    rows = []
    for number, option in enumerate(question["options"]):
        css_class, note = "", ""
        if number == question["correct_index"]:
            css_class, note = "correct", "Correct answer"
        elif number == chosen:
            css_class, note = "wrong", "Your answer"
        rows.append(
            f'<div class="dm-option {css_class}" dir="auto"><b>{note}</b>'
            f"{html.escape(option)}</div>"
        )
    is_correct = chosen == question["correct_index"]
    verdict = "Correct, well done!" if is_correct else "Not quite."
    page_text = ui.find_page_text(st.session_state.lecture["pages"], question["page"])
    st.html(
        f'{"".join(rows)}<div class="dm-card dm-info" role="status">'
        f"<strong>{verdict}</strong>{ui.text_to_html(question['explanation'])}"
        f'<div class="dm-sources">{ui.page_badge(question["page"], page_text)}</div>'
        "</div>"
    )
    is_last = position == total - 1
    if st.button("See my score" if is_last else "Next question", type="primary"):
        state["position"] += 1
        st.rerun()


def show_quiz_score(state: dict) -> None:
    """Screen 3: the final score."""
    total = len(state["questions"])
    score = sum(
        answer == question["correct_index"]
        for answer, question in zip(state["answers"], state["questions"])
    )
    good = score / total >= config.GOOD_SCORE
    message = (
        "Great work. You know this lecture well."
        if good
        else "Good practice. Read the pages you missed, then try again."
    )
    st.html(
        f'{ui.confetti() if good else ""}<div class="dm-card dm-score">'
        f"<small>Your score</small><strong>{score} / {total}</strong>"
        f"<p>{message}</p></div>"
    )
    missed_pages = sorted(
        {
            question["page"]
            for answer, question in zip(state["answers"], state["questions"])
            if answer != question["correct_index"]
        }
    )
    if missed_pages:
        ui.message_card(
            "Pages to review", ", ".join(str(page) for page in missed_pages), "info"
        )
    with st.container(horizontal=True):
        if st.button("Try again", type="primary"):
            start_quiz(state["questions"])
            st.rerun()
        if st.button("New quiz"):
            st.session_state.quiz = None
            st.rerun()


def show_quiz_tab() -> None:
    ui.tab_header(
        "Test yourself",
        "Pick how many questions, then answer them one at a time.",
    )
    lecture = st.session_state.lecture
    state = st.session_state.quiz
    if lecture is None:
        empty_state("quiz")
    elif state is None:
        show_quiz_setup(lecture)
    elif state["position"] < len(state["questions"]):
        show_quiz_question(state)
    else:
        show_quiz_score(state)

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
    ask_tab, quiz_tab, about_tab = st.tabs(["Ask", "Quiz", "About"])
    with ask_tab:
        show_ask_tab()
    with quiz_tab:
        show_quiz_tab()
    with about_tab:
        show_about_tab()


main()
