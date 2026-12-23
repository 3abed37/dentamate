"""Open the real app.py with Streamlit's test tool and click through it."""

import pytest
from streamlit.testing.v1 import AppTest

from src import pdf_loader

EMPTY_MESSAGE = "Upload a lecture PDF to get started"


def page_html(app: AppTest) -> str:
    """All the HTML pieces on the page, joined into one text."""
    return " ".join(element.proto.body for element in app.get("html"))


def click(app: AppTest, label: str) -> None:
    """Click the button that has this label."""
    next(button for button in app.button if button.label == label).click().run()
    assert not app.exception


@pytest.fixture
def app(fake_ai) -> AppTest:
    test_app = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not test_app.exception
    return test_app


@pytest.fixture
def app_with_lecture(app, collection, sample_pdf) -> AppTest:
    """The app as it looks after uploading the sample lecture."""
    pages, page_count = pdf_loader.load_pages(sample_pdf)
    app.session_state["lecture"] = {
        "name": "sample_lecture.pdf",
        "page_count": page_count,
        "pages": pages,
        "collection": collection,
    }
    return app.run()


def test_every_tab_shows_the_empty_state_first(app):
    assert page_html(app).count(EMPTY_MESSAGE) == len(app.tabs)


def test_ask_shows_answer_page_and_arabic(app_with_lecture):
    app = app_with_lecture
    app.toggle(key="explain_arabic").set_value(True).run()
    app.chat_input[0].set_value("clamp forceps kit punch frame").run()
    assert not app.exception
    page = page_html(app)
    assert "Page 2" in page and "Show source text" in page
    assert 'dir="rtl"' in page


def test_ask_shows_the_not_found_state(app_with_lecture):
    app_with_lecture.chat_input[0].set_value("football championship").run()
    assert "Not found in your lecture" in page_html(app_with_lecture)


def test_full_quiz_with_all_answers_correct(app_with_lecture):
    app = app_with_lecture
    app.slider[0].set_value(3).run()
    click(app, "Generate quiz")
    for number in range(3):
        click(app, "Right one")
        assert "Correct, well done!" in page_html(app)
        click(app, "Next question" if number < 2 else "See my score")
    assert "3 / 3" in page_html(app)
    assert "dm-confetti" in page_html(app)
    click(app, "Try again")
    click(app, "Wrong A")
    assert "Not quite." in page_html(app)


def test_checklist_ticks_update_the_progress(app_with_lecture):
    app = app_with_lecture
    click(app, "Generate checklist")
    assert len(app.checkbox) == 4
    app.checkbox[0].check().run()
    assert not app.exception
    assert app.session_state["checklist"]["steps"][0]["page"] == 3
    # A new checklist must start with nothing ticked.
    click(app, "Generate checklist")
    assert not any(box.value for box in app.checkbox)


def test_errors_are_friendly(app_with_lecture, monkeypatch):
    from src import llm

    def fail(*args):
        raise llm.LLMError("Gemini is busy right now.")

    monkeypatch.setattr(llm, "generate_raw_json", fail)
    click(app_with_lecture, "Generate quiz")
    assert "Gemini is busy right now." in page_html(app_with_lecture)


def test_sample_lecture_button_opens_a_lecture(app):
    click(app, "No PDF? Try the sample lecture")
    assert app.session_state["lecture"]["page_count"] == 4


def test_visitor_limit_is_friendly(app_with_lecture, monkeypatch):
    monkeypatch.setattr("config.VISITOR_LIMIT", 0)
    click(app_with_lecture, "Generate quiz")
    assert "Take a short break" in page_html(app_with_lecture)


def test_switch_lecture_goes_back_to_the_start(app_with_lecture):
    click(app_with_lecture, "Switch lecture")
    assert EMPTY_MESSAGE in page_html(app_with_lecture)


def test_dark_mode_changes_only_the_theme_element(app):
    """The number of elements must stay equal, or the open tab would reset."""
    before = len(app.get("html"))
    app.toggle(key="dark_mode").set_value(True).run()
    assert "dm-dark\" hidden" in page_html(app)
    assert len(app.get("html")) == before
