"""Protects our Gemini key when the website is public.

All visitors share one key, and Google limits how much a key can be used. So we
count the AI requests of the last hour, for each visitor and for the whole site.
"""

import threading
import time

import config
from src.llm import LLMError

ONE_HOUR = 3600

# The times of all recent requests. Every visitor shares this list, because
# Streamlit loads this file only once.
_site_requests: list[float] = []
# Two visitors can click at the same moment. The lock makes them take turns.
_lock = threading.Lock()


def _forget_old(times: list[float]) -> None:
    """Remove the times that are more than one hour old."""
    oldest_allowed = time.time() - ONE_HOUR
    times[:] = [moment for moment in times if moment > oldest_allowed]


def count_request(my_requests: list[float]) -> None:
    """Count one AI request, or raise LLMError when a limit is reached.

    my_requests is the visitor's own list, kept in st.session_state.
    """
    with _lock:
        _forget_old(my_requests)
        _forget_old(_site_requests)
        if len(my_requests) >= config.VISITOR_LIMIT:
            raise LLMError("You used DentaMate a lot this hour. Take a short break!")
        if len(_site_requests) >= config.SITE_LIMIT:
            raise LLMError("Many people are using DentaMate now. Try again later.")
        now = time.time()
        my_requests.append(now)
        _site_requests.append(now)
