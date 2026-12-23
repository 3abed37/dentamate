"""Small helpers that turn data into safe HTML for the Streamlit page.

SECURITY NOTE: text from the PDF, the AI or the student always goes through
html.escape() first. Without it, a "<" in a lecture could break the page.
"""

import html
import re
from contextlib import contextmanager

import streamlit as st

# Arabic letters live in this Unicode range.
ARABIC_LETTER = re.compile(r"[\u0600-\u06FF]")
# A run of English words, for example "root canal" (starts and ends with a
# letter or a digit).
ENGLISH_RUN = re.compile(r"[A-Za-z][A-Za-z0-9 \-'/]*[A-Za-z0-9]|[A-Za-z]")


def is_arabic(text: str) -> bool:
    """True when at least 30% of the letters are Arabic.

    We do not ask for 100% because Arabic answers keep English dental terms.
    """
    arabic = len(ARABIC_LETTER.findall(text))
    english = len(re.findall(r"[A-Za-z]", text))
    return arabic > 0 and arabic / (arabic + english) >= 0.3


def text_to_html(text: str) -> str:
    """Convert plain text to paragraphs, right-to-left when it is Arabic."""
    whole_text_is_arabic = is_arabic(text)
    paragraphs = []
    for line in text.splitlines():
        line = line.strip().replace("**", "")  # Remove leftover Markdown.
        if not line:
            continue
        # A mostly English line inside an Arabic text still belongs to it.
        if whole_text_is_arabic or is_arabic(line):
            # <bdi> isolates the English words, so brackets and commas around
            # them do not jump to the wrong side in right-to-left text.
            parts = []
            position = 0
            for match in ENGLISH_RUN.finditer(line):
                parts.append(html.escape(line[position : match.start()]))
                parts.append(f'<bdi dir="ltr">{html.escape(match.group())}</bdi>')
                position = match.end()
            parts.append(html.escape(line[position:]))
            paragraphs.append(f'<p class="arabic" dir="rtl">{"".join(parts)}</p>')
        else:
            paragraphs.append(f"<p>{html.escape(line)}</p>")
    return "".join(paragraphs)


def page_badge(page: int, source_text: str) -> str:
    """A page badge that opens to show the text it came from.

    <details> is a normal HTML element that opens and closes without Python,
    so clicking it is instant.
    """
    return (
        '<details class="dm-source">'
        f"<summary>Page {page}<span>Show source text</span></summary>"
        f'<div class="dm-source-text" dir="auto">{html.escape(source_text)}</div>'
        "</details>"
    )


def find_page_text(pages: list[dict], page_number: int) -> str:
    """Return the text of one lecture page."""
    for page in pages:
        if page["page"] == page_number:
            return page["text"]
    return ""


def escape_markdown(text: str) -> str:
    """Show the text exactly as written in buttons and checkboxes.

    Streamlit reads their labels as Markdown, so "*" or "$" would disappear. A
    backslash before a symbol means "this is a normal character".
    """
    return re.sub(r"([\\`*_{}\[\]()#+\-.!|~$:<>])", r"\\\1", text)


def confetti() -> str:
    """A few falling pieces of paper. The movement is in static/style.css."""
    colors = ["#2A9D8F", "#F4A261", "#9ED8CF", "#F7C9A3"]
    pieces = "".join(
        f'<i style="left:{number * 4 + 1}%;background:{colors[number % 4]};'
        f'animation-delay:{number * 7 % 10 / 10}s"></i>'
        for number in range(25)
    )
    return f'<div class="dm-confetti" aria-hidden="true">{pieces}</div>'


def tab_header(title: str, helper: str) -> None:
    """The headline and the helper sentence at the top of every tab."""
    st.html(
        f'<div class="dm-header"><h2>{html.escape(title)}</h2>'
        f"<p>{html.escape(helper)}</p></div>"
    )


def message_card(title: str, message: str, kind: str) -> None:
    """A soft message box. kind is "error", "notfound" or "info"."""
    # role="alert" makes screen readers announce errors.
    role = "alert" if kind == "error" else "status"
    st.html(
        f'<div class="dm-card dm-{kind}" role="{role}">'
        f"<strong>{html.escape(title)}</strong>{text_to_html(message)}</div>"
    )


@contextmanager
def loading(message: str):
    """Show pulsing dots while the code inside the "with" block runs."""
    placeholder = st.empty()
    placeholder.html(
        '<div class="dm-loading" role="status">'
        "<span></span><span></span><span></span>"
        f"<p>{html.escape(message)}</p></div>"
    )
    try:
        yield
    finally:
        placeholder.empty()  # Always remove it, even after an error.
