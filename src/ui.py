"""Small helpers that turn data into safe HTML for the Streamlit page.

SECURITY NOTE: text from the PDF, the AI or the student always goes through
html.escape() first. Without it, a "<" in a lecture could break the page.
"""

import base64
import html
import re
from contextlib import contextmanager

import streamlit as st

import config
from src.texts import t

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
            # On the Arabic site, English text still needs its own direction.
            paragraphs.append(f'<p dir="ltr">{html.escape(line)}</p>')
    return "".join(paragraphs)


def page_badge(page: int, source_text: str) -> str:
    """A page badge that opens to show the text it came from.

    <details> is a normal HTML element that opens and closes without Python,
    so clicking it is instant.
    """
    return (
        '<details class="dm-source">'
        f"<summary>{t('page', number=page)}<span>{t('show_source')}</span></summary>"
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


def load_picture(name: str, css_class: str) -> str:
    """Turn a file of the static folder into an <img> element.

    st.html() removes <svg> for security, but it allows images. Base64 writes
    the file as plain letters, so the picture fits inside the HTML itself.
    """
    picture = (config.PROJECT_DIR / "static" / name).read_bytes()
    data = base64.b64encode(picture).decode()
    return (
        f'<img class="{css_class}" alt="" src="data:image/svg+xml;base64,{data}">'
    )


def split_words(title: str) -> str:
    """Put every word in its own <span>, so the words can appear one by one."""
    return " ".join(
        f'<span style="animation-delay:{0.1 + number * 0.09:.2f}s">'
        f"{html.escape(word)}</span>"
        for number, word in enumerate(title.split())
    )


def confetti() -> str:
    """Falling pieces of paper for a good final score."""
    colors = ["#0F766E", "#7FD6C8", "#E8795A", "#F6C9A8"]
    pieces = "".join(
        f'<i style="left:{number * 41 % 100}%;background:{colors[number % 4]};'
        f'animation-delay:{number * 7 % 20 / 10}s"></i>'
        for number in range(50)
    )
    return f'<div class="dm-confetti" aria-hidden="true">{pieces}</div>'


def section_header(anchor: str, title: str, helper: str) -> None:
    """The title of a section. The links of the top bar jump to "anchor"."""
    st.html(
        f'<div class="dm-header" id="{anchor}"><h2>{html.escape(title)}</h2>'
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
    """Show a tooth being scanned while the "with" block runs."""
    placeholder = st.empty()
    placeholder.html(
        '<div class="dm-loading" role="status">'
        f"{load_picture('scan.svg', 'dm-scan')}<p>{html.escape(message)}</p></div>"
    )
    try:
        yield
    finally:
        placeholder.empty()  # Always remove it, even after an error.
