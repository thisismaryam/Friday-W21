"""FRIDAY router: sort, limit, retry, fall back, trip."""
from __future__ import annotations
import re
import time


class Busy(Exception):
    """The big model is rate-limited / temporarily unavailable. Worth retrying."""


class Down(Exception):
    """The big model is down or misconfigured. Not worth an immediate retry."""


def is_hard(question: str) -> bool:
    q = question.lower().strip()
    if len(q) > 120:
        return True

    hard_words = (
        "prove", "derive", "debug", "write a", "write code", "sql",
        "algorithm", "complexity", "explain why", "design", "regex",
        "convert", "step by step", "show working",
    )

    # Use regex word boundaries (\b) to match whole words only
    for w in hard_words:
        if re.search(r'\b' + re.escape(w) + r'\b', q):
            return True

    code_signs = ("```", "def ", "for ", "while ", "select ", "{", "}")
    if any(s in question for s in code_signs):
        return True
    return False


def ask(question, big, small, limit, sleep):
    """Same contract as this week's lab 'frozen morning'.
    - always tries big(question, limit) first
    - on Busy: sleep(pause) then retry ONCE
    - on timeout, Down, or a second failure: answers with small(question),
      returns dict with fallback: True
    """
    try:
        return {"answer": big(question, limit), "fallback": False}
    except Busy:
        sleep(1.0)  # pause before the one retry
        try:
            return {"answer": big(question, limit), "fallback": False}
        except (Busy, Down, TimeoutError):
            return {"answer": small(question), "fallback": True}
    except (Down, TimeoutError):
        return {"answer": small(question), "fallback": True}


class Breaker:
    """Trips after 3 consecutive failures. Skips big for 60s, then allows one test."""

    def __init__(self, threshold=3, cooldown=60.0):
        self.threshold = threshold
        self.cooldown = cooldown
        self.failures = 0
        self.opened_at = None  # None = closed; float = time it opened
        self.testing = False   # True when half-open test in flight

    def allow(self, now: float) -> bool:
        if self.opened_at is None:
            return True  # closed
        if now - self.opened_at >= self.cooldown:
            if not self.testing:
                self.testing = True
                return True  # let exactly one test through (half-open)
            return False
        return False

    def record(self, ok: bool, now: float):
        if ok:
            # success closes the breaker
            self.failures = 0
            self.opened_at = None
            self.testing = False
            return
        self.failures += 1
        if self.testing:
            # half-open test failed: re-open for another cooldown
            self.opened_at = now
            self.testing = False
        elif self.failures >= self.threshold:
            self.opened_at = now
            self.failures = 0  # reset streak; we're now open


def route(question, big, small, limit, breaker, now_func, sleep):
    """now_func is a callable that returns the current time (e.g., time.time)"""
    if not is_hard(question):
        return {"answer": small(question), "fallback": False, "lane": "small"}

    current_time = now_func()  # Get the actual float value

    if not breaker.allow(current_time):
        return {"answer": small(question), "fallback": True,
                "lane": "small", "note": "(big model resting — answered by small model)"}

    try:
        result = ask(question, big, small, limit, sleep)
    except (Busy, Down, TimeoutError) as e:
        breaker.record(False, now_func())
        return {"answer": small(question), "fallback": True, "lane": "small",
                "note": f"(big model failed: {type(e).__name__} — answered by small model)"}

    breaker.record(not result["fallback"], now_func())

    if result["fallback"]:
        result["lane"] = "small"
        result["note"] = "(answered by small model)"
    else:
        result["lane"] = "big"
    return result
