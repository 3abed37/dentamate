"""Small helpers that turn data into safe HTML for the Streamlit page.

SECURITY NOTE: text from the PDF, the AI or the student always goes through
html.escape() first. Without it, a "<" in a lecture could break the page.
"""

import base64
import html
import math
import re
from contextlib import contextmanager

import streamlit as st

import config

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


def _load_tooth() -> str:
    """Turn static/tooth.svg into an <img> element.

    st.html() removes <svg> for security, but it allows images. Base64 writes
    the file as plain letters, so the picture fits inside the HTML itself.
    """
    picture = (config.PROJECT_DIR / "static" / "tooth.svg").read_bytes()
    data = base64.b64encode(picture).decode()
    return f'<img class="dm-tooth" alt="" src="data:image/svg+xml;base64,{data}">'


# The DentaMate character. It is read once, when the app starts.
TOOTH = _load_tooth()
BRIGHT_COLORS = ["#12A89B", "#FFB63D", "#F2598A", "#A04DF0", "#3B8BF5", "#F2703A"]


def moving_background() -> str:
    """Soft lights, with small teeth, stars and bubbles that float up."""
    kinds = ["tooth", "star", "bubble"]
    floaters = ""
    for number in range(15):
        # The % sign spreads the numbers, so the shapes do not move together.
        kind = kinds[number % 3]
        left = number * 37 % 97
        size = 22 + number * 13 % 26
        seconds = 16 + number * 7 % 13
        floaters += (
            f'<div class="dm-floater {kind}" style="left:{left}%;width:{size}px;'
            f"height:{size}px;color:{BRIGHT_COLORS[number % 6]};"
            f"animation-duration:{seconds}s;"
            f'animation-delay:-{number * 5 % 23}s">'
            f'{TOOTH if kind == "tooth" else ""}</div>'
        )
    glows = '<div class="dm-glow"></div>' * 3
    return f'<div class="dm-sky" aria-hidden="true">{glows}{floaters}</div>'


def banner(title: str, text: str, small: bool) -> str:
    """The colorful banner at the top. Its words jump in one by one."""
    words = " ".join(
        f'<span style="animation-delay:{0.15 + number * 0.08:.2f}s">'
        f"{html.escape(word)}</span>"
        for number, word in enumerate(title.split())
    )
    size = " small" if small else ""
    return (
        f'<div class="dm-hero{size}"><div><h1>{words}</h1>'
        f"<p>{html.escape(text)}</p></div>{TOOTH}</div>"
    )


def confetti() -> str:
    """Falling pieces of paper for a good final score."""
    pieces = "".join(
        f'<i style="left:{number * 41 % 100}%;background:{BRIGHT_COLORS[number % 6]};'
        f'animation-delay:{number * 7 % 20 / 10}s"></i>'
        for number in range(60)
    )
    return f'<div class="dm-confetti" aria-hidden="true">{pieces}</div>'


def burst() -> str:
    """A small explosion of dots for one correct answer."""
    pieces = ""
    for number in range(18):
        angle = math.radians(number * 20)  # 18 pieces x 20 degrees = full circle
        distance = 90 + number * 37 % 90
        pieces += (
            f'<i style="--x:{math.cos(angle) * distance * 1.6:.0f}px;'
            f"--y:{math.sin(angle) * distance:.0f}px;"
            f'background:{BRIGHT_COLORS[number % 6]}"></i>'
        )
    return f'<div class="dm-burst" aria-hidden="true">{pieces}</div>'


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
    """Show a tooth being brushed while the "with" block runs."""
    placeholder = st.empty()
    placeholder.html(
        '<div class="dm-loading" role="status">'
        f'<div class="dm-brushing">{TOOTH}<div class="dm-brush"></div></div>'
        f"<div><p>{html.escape(message)}</p>"
        '<div class="dm-dots"><span></span><span></span><span></span></div>'
        "</div></div>"
    )
    try:
        yield
    finally:
        placeholder.empty()  # Always remove it, even after an error.
