"""FRIDAY router: sort, limit, retry, fall back, trip."""
from __future__ import annotations
import re
import time


class Busy(Exception):
    """The big model is rate-limited / temporarily unavailable."""
    pass


class Down(Exception):
    """The big model is down or misconfigured."""
    pass


def is_hard(question: str) -> bool:
    """Cheap rule: True if the question likely needs the big model. No model calls."""
    q = question.lower().strip()
    if len(q) > 120:
        return True
    hard_words = (
        "prove", "derive", "debug", "write a", "write code", "sql",
        "algorithm", "complexity", "explain why", "design", "regex",
        "convert", "step by step", "show working"
    )
    for w in hard_words:
        if re.search(r'\b' + re.escape(w) + r'\b', q):
            return True
    code_signs = ("```", "def ", "for ", "while ", "select ", "{", "}")
    if any(s in question for s in code_signs):
        return True
    return False


def ask(question, big, small, limit, sleep):
    """Always tries big first. Retries a Busy once. Falls back on timeout, Down, or second Busy."""
    try:
        return {"answer": big(question, limit), "fallback": False}
    except Busy:
        sleep(1.0)  # exactly one pause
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
        self.opened_at = None
        self.testing = False

    def allow(self, now: float) -> bool:
        if self.opened_at is None:
            return True
        if now - self.opened_at >= self.cooldown:
            if not self.testing:
                self.testing = True
                return True
            return False
        return False

    def record(self, ok: bool, now: float):
        if ok:
            self.failures = 0
            self.opened_at = None
            self.testing = False
            return
        self.failures += 1
        if self.testing:
            self.opened_at = now
            self.testing = False
        elif self.failures >= self.threshold:
            self.opened_at = now
            self.failures = 0


def route(question, big, small, limit, breaker, now_func, sleep):
    if not is_hard(question):
        return {"answer": small(question), "fallback": False, "lane": "small"}

    current_time = now_func()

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
