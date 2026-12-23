"""DentaMate: the Streamlit user interface.

Run it with:  streamlit run app.py

HOW STREAMLIT WORKS: every click runs this whole file again from top to bottom.
Anything we want to remember between clicks is kept in st.session_state.

The website is one long page. main(), at the end, shows its order. All the
sentences are in src/texts.py, and t("name") returns one of them.
"""

import html

import streamlit as st

import config
from src import checklist, indexer, limits, pdf_loader, qa, quiz, ui
from src.llm import LLMError
from src.texts import error_text, is_arabic_site, t


# ---------------------------------------------------------------------------
# Remembered values
# ---------------------------------------------------------------------------
def reset_lecture() -> None:
    """Forget the current lecture and everything made from it."""
    st.session_state.lecture = None        # Details of the open lecture
    st.session_state.chat = []             # Questions and answers, newest first
    st.session_state.quiz = None           # The running quiz
    st.session_state.checklist = None      # The current checklist
    st.session_state.checklist_round = st.session_state.get("checklist_round", 0)
    st.session_state.upload_error = None
    # A file uploader keeps its file until its key changes. Counting up gives
    # it a new key, which empties it.
    st.session_state.upload_round = st.session_state.get("upload_round", 0) + 1


# ---------------------------------------------------------------------------
# Opening a lecture
# ---------------------------------------------------------------------------
def open_lecture(name: str, pdf_bytes: bytes) -> None:
    """Read and index a PDF, then remember it."""
    try:
        limits.count_request(st.session_state.my_requests)
        with ui.loading(t("reading")):
            pages, page_count = pdf_loader.load_pages(pdf_bytes)
            collection = indexer.index_lecture(pages)
    except (pdf_loader.PDFError, LLMError) as error:
        reset_lecture()
        st.session_state.upload_error = error
    else:
        reset_lecture()
        st.session_state.lecture = {
            "name": name,
            "page_count": page_count,
            "pages": pages,
            "collection": collection,
        }
    st.rerun()  # Draw the page again with the new state.


# ---------------------------------------------------------------------------
# Style and top bar
# ---------------------------------------------------------------------------
def load_style() -> None:
    """Add our CSS file and the moving background."""
    css = (config.PROJECT_DIR / "static" / "style.css").read_text(encoding="utf-8")
    st.html(f"<style>{css}</style>")
    # style.css turns the page right-to-left when it finds "dm-ar".
    language = "ar" if is_arabic_site() else "en"
    st.html(
        f'<div class="dm-{language}" hidden></div>'
        '<div class="dm-sky" aria-hidden="true"><i></i><i></i></div>'
    )
    # The only JavaScript of the site. Python cannot draw the circle that grows
    # from the moon.
    script = (config.PROJECT_DIR / "static" / "theme.js").read_text("utf-8")
    st.html(f"<script>{script}</script>", unsafe_allow_javascript=True)


def switch_language() -> None:
    """Runs when the language button is clicked."""
    st.query_params["lang"] = "en" if is_arabic_site() else "ar"
    # A visitor who reads Arabic probably wants the Arabic explanations too.
    st.session_state.explain_arabic = is_arabic_site()


def show_top_bar() -> None:
    """Logo, links to the sections, language button and dark mode button."""
    if st.session_state.lecture is None:
        sections = ["how", "about"]
    else:
        sections = ["ask", "quiz", "checklist", "about"]
    links = "".join(
        f'<a href="#{name}" target="_self">{t("nav_" + name)}</a>' for name in sections
    )
    with st.container(key="topbar", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="dm-logo">{ui.load_picture("logo.svg", "dm-mark")}'
            f"<div><strong>DentaMate</strong><small>{t('tagline')}</small></div></div>"
        )
        st.html(f'<nav class="dm-nav">{links}</nav>')
        st.button(t("other_language"), key="language", on_click=switch_language)
        # This button works with JavaScript only: see static/theme.js.
        st.html(
            f'<button id="dm-theme" class="dm-theme" type="button" title='
            f'"{t("theme_button")}" aria-label="{t("theme_button")}">'
            "<span></span></button>",
            width="content",
        )


# ---------------------------------------------------------------------------
# Before a lecture is open
# ---------------------------------------------------------------------------
def show_welcome() -> None:
    """The first screen: what the site does, and the upload area."""
    with st.container(key="hero"):
        text_side, picture_side = st.columns([6, 5], gap="large")
        with text_side:
            st.html(
                f'<div class="dm-hero"><h1>{ui.split_words(t("hero_title"))}</h1>'
                f"<p>{t('hero_text')}</p></div>"
            )
            if st.session_state.upload_error:
                message = error_text(st.session_state.upload_error)
                ui.message_card(t("upload_error"), message, "error")
            uploaded_file = st.file_uploader(
                t("upload_label"),
                type="pdf",
                key=f"upload_{st.session_state.upload_round}",
                help=t("upload_help", pages=config.MAX_PAGES),
            )
            if uploaded_file is not None:
                open_lecture(uploaded_file.name, uploaded_file.getvalue())
            # Visitors who have no PDF with them can still see how it works.
            if st.button(t("sample_button"), key="sample"):
                open_lecture(config.SAMPLE_PDF.name, config.SAMPLE_PDF.read_bytes())
        with picture_side:
            st.html(ui.load_picture("anatomy.svg", "dm-anatomy"))


def show_how_it_works() -> None:
    steps = "".join(
        f'<div class="dm-how"><b>{number}</b><h3>{t(f"how_{number}_title")}</h3>'
        f"<p>{t(f'how_{number}_text')}</p></div>"
        for number in (1, 2, 3)
    )
    with st.container(key="section_how"):
        ui.section_header("how", t("how_title"), t("how_text"))
        st.html(f'<div class="dm-steps">{steps}</div>')


def show_lecture_bar(lecture: dict) -> None:
    """A thin version of the first screen, with the name of the open lecture."""
    with st.container(key="lecturebar", horizontal=True, vertical_alignment="center"):
        st.html(
            f'<div class="dm-lecture"><small>{t("current_lecture")}</small>'
            f"<strong><bdi>{html.escape(lecture['name'])}</bdi></strong>"
            f"<small>{t('page_count', count=lecture['page_count'])}</small></div>"
        )
        if st.button(t("switch"), key="switch"):
            reset_lecture()
            st.rerun()
    missing = lecture["page_count"] - len(lecture["pages"])
    if missing:
        st.caption(t("missing_pages", count=missing))


# ---------------------------------------------------------------------------
# Section 1: Ask
# ---------------------------------------------------------------------------
def show_answer(item: dict) -> None:
    """Draw one question with its answer card."""
    result = item["result"]
    question_html = f'<div class="dm-question">{ui.text_to_html(item["question"])}</div>'

    if not result["found"]:
        st.html(
            f'{question_html}<div class="dm-card dm-notfound">'
            f"<strong>{t('not_found_title')}</strong>"
            f"{ui.text_to_html(t('not_found_text'))}</div>"
        )
        return

    arabic_html = ""
    if result["arabic_explanation"]:
        arabic_html = (
            f'<div class="dm-arabic-box"><small>{t("arabic_label")}</small>'
            f"{ui.text_to_html(result['arabic_explanation'])}</div>"
        )
    badges = "".join(
        ui.page_badge(source["page"], source["text"]) for source in result["sources"]
    )
    st.html(
        f'{question_html}<div class="dm-card">{ui.text_to_html(result["answer"])}'
        f'{arabic_html}<div class="dm-sources">{badges}</div></div>'
    )


def show_ask(lecture: dict) -> None:
    ui.section_header("ask", t("ask_title"), t("ask_text"))

    # Example questions: clicking one asks it immediately.
    question = None
    with st.container(key="chips", horizontal=True):
        for name in ("example_1", "example_2", "example_3"):
            if st.button(t(name), key=name):
                question = t(name)

    typed_question = st.chat_input(t("ask_placeholder"), max_chars=500, key="question")
    question = typed_question or question
    explain_arabic = st.toggle(t("explain_toggle"), key="explain_arabic")

    if question and question.strip():
        try:
            limits.count_request(st.session_state.my_requests)
            with ui.loading(t("searching")):
                result = qa.answer_question(
                    lecture["collection"], question.strip(), explain_arabic
                )
            # insert(0, ...) puts the newest answer at the top.
            st.session_state.chat.insert(0, {"question": question, "result": result})
        except LLMError as error:
            ui.message_card(t("ask_error"), error_text(error), "error")

    # Each answer has its own keyed box, so only the new one is animated.
    total = len(st.session_state.chat)
    for position, item in enumerate(st.session_state.chat):
        with st.container(key=f"answer_{total - position}"):
            show_answer(item)


# ---------------------------------------------------------------------------
# Section 2: Quiz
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
        t("quiz_count"), config.MIN_QUESTIONS, config.MAX_QUESTIONS, 5, key="count"
    )
    if st.button(t("quiz_button"), type="primary", key="make_quiz"):
        try:
            limits.count_request(st.session_state.my_requests)
            with ui.loading(t("quiz_loading")):
                questions = quiz.generate_quiz(lecture["pages"], count)
        except LLMError as error:
            ui.message_card(t("quiz_error"), error_text(error), "error")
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
        (position + answered) / total,
        text=t("quiz_progress", number=position + 1, total=total),
    )
    st.html(
        f'<div class="dm-quiz-question">{ui.text_to_html(question["question"])}</div>'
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
            css_class, note = "correct", t("correct_answer")
        elif number == chosen:
            css_class, note = "wrong", t("your_answer")
        rows.append(
            f'<div class="dm-option {css_class}" dir="auto"><b>{note}</b>'
            f"{html.escape(option)}</div>"
        )
    verdict = t("right") if chosen == question["correct_index"] else t("wrong")
    page_text = ui.find_page_text(st.session_state.lecture["pages"], question["page"])
    st.html(
        f'{"".join(rows)}<div class="dm-card dm-info" role="status">'
        f"<strong>{verdict}</strong>{ui.text_to_html(question['explanation'])}"
        f'<div class="dm-sources">{ui.page_badge(question["page"], page_text)}</div>'
        "</div>"
    )
    is_last = position == total - 1
    if st.button(t("see_score") if is_last else t("next"), type="primary", key="next"):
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
    st.html(
        f'{ui.confetti() if good else ""}<div class="dm-card dm-score">'
        f'<div class="dm-ring" style="--score:{score / total * 100:.0f}">'
        f'<small>{t("your_score")}</small><strong dir="ltr">{score} / {total}</strong>'
        f"</div><p>{t('score_good') if good else t('score_low')}</p></div>"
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
            t("review_pages"), ", ".join(str(page) for page in missed_pages), "info"
        )
    with st.container(horizontal=True):
        if st.button(t("try_again"), type="primary", key="try_again"):
            start_quiz(state["questions"])
            st.rerun()
        if st.button(t("new_quiz"), key="new_quiz"):
            st.session_state.quiz = None
            st.rerun()


def show_quiz(lecture: dict) -> None:
    # Two columns: the title stays beside the quiz while it changes.
    title_side, quiz_side = st.columns([4, 7], gap="large")
    with title_side:
        ui.section_header("quiz", t("quiz_title"), t("quiz_text"))
    state = st.session_state.quiz
    with quiz_side:
        if state is None:
            show_quiz_setup(lecture)
        elif state["position"] < len(state["questions"]):
            show_quiz_question(state)
        else:
            show_quiz_score(state)


# ---------------------------------------------------------------------------
# Section 3: Checklist
# ---------------------------------------------------------------------------
def show_steps(checklist_data: dict, lecture: dict) -> None:
    """Draw the steps, the progress bar and the download button."""
    steps = checklist_data["steps"]
    # The round number is part of each key, so a new checklist starts unticked.
    round_number = st.session_state.checklist_round
    keys = [f"tick_{round_number}_{number}" for number in range(len(steps))]
    # Streamlit saves a tick before it runs this file again, so we can count
    # the ticks here, above the checkboxes themselves.
    done = sum(st.session_state.get(key, False) for key in keys)
    finished = done == len(steps)

    st.subheader(ui.escape_markdown(checklist_data["title"]), anchor=False)
    progress_text = t("list_progress", done=done, total=len(steps))
    if finished:
        progress_text += " " + t("all_done")
    st.progress(done / len(steps), text=progress_text)
    # Always draw this element (sometimes empty), so the steps never move.
    st.html(ui.confetti() if finished else "<div hidden></div>")

    with st.container(key="timeline"):
        for number, step in enumerate(steps):
            with st.container(key=f"step_{round_number}_{number}"):
                label = ui.escape_markdown(step["text"])
                st.checkbox(f"**{number + 1}\\.** {label}", key=keys[number])
                page_text = ui.find_page_text(lecture["pages"], step["page"])
                st.html(ui.page_badge(step["page"], page_text))

    st.download_button(
        t("download"),
        data=checklist.checklist_to_text(checklist_data, lecture["name"]),
        file_name="dentamate_checklist.txt",
        mime="text/plain",
        key="download",
    )


def show_checklist(lecture: dict) -> None:
    ui.section_header("checklist", t("list_title"), t("list_text"))

    # Inside a form, pressing Enter works like clicking the button.
    with st.form("checklist_form", border=False):
        procedure = st.text_input(
            t("list_name"), placeholder=t("list_example"), max_chars=150, key="procedure"
        )
        st.caption(t("list_hint"))
        submitted = st.form_submit_button(
            t("list_button"), type="primary", key="make_list"
        )

    if submitted:
        st.session_state.checklist = None
        try:
            limits.count_request(st.session_state.my_requests)
            with ui.loading(t("list_loading")):
                st.session_state.checklist = checklist.generate_checklist(
                    lecture["pages"], procedure
                )
            st.session_state.checklist_round += 1
        except LLMError as error:
            ui.message_card(t("list_error"), error_text(error), "error")

    result = st.session_state.checklist
    if result is None:
        return
    if result["found"]:
        show_steps(result, lecture)
    else:
        ui.message_card(t("not_found_title"), t("list_not_found"), "notfound")


# ---------------------------------------------------------------------------
# Section 4: About
# ---------------------------------------------------------------------------
def show_about() -> None:
    with st.container(key="section_about"):
        ui.section_header("about", t("about_title"), t("about_text"))
        st.html(
            f"""
            <div class="dm-about">
            <div><h3>{t("about_1_title")}</h3><p>{t("about_1_text")}</p></div>
            <div><h3>{t("about_2_title")}</h3><p>{t("about_2_text")}</p></div>
            <div><h3>{t("about_3_title")}</h3><p>{t("disclaimer")}</p>
            <h3>{t("team")}</h3>
            <p dir="ltr">Abdalla Hamada Abdelazim<br>Youssef Mohamed Hamada<br>Khaled Osama Abdelfattah</p></div>
            </div>
            """
        )


# ---------------------------------------------------------------------------
# The page itself
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="DentaMate",
        page_icon=str(config.PROJECT_DIR / "static" / "logo.svg"),
        layout="wide",
    )
    if "lecture" not in st.session_state:
        reset_lecture()
        st.session_state.my_requests = []  # When this visitor used the AI
        st.session_state.explain_arabic = is_arabic_site()

    load_style()
    show_top_bar()
    lecture = st.session_state.lecture
    if lecture is None:
        show_welcome()
        show_how_it_works()
    else:
        show_lecture_bar(lecture)
        # The keys let style.css give each section its own background.
        with st.container(key="section_ask"):
            show_ask(lecture)
        with st.container(key="section_quiz"):
            show_quiz(lecture)
        with st.container(key="section_checklist"):
            show_checklist(lecture)
    show_about()


main()
