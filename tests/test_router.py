# tests/test_router.py
import pytest
from router import ask, is_hard, Breaker, Busy, Down, route


class FakeClock:
    def __init__(self): self.t = 0.0
    def now(self): return self.t
    def sleep(self, s): self.t += s


def test_easy_stays_home():
    calls = {"big": 0, "small": 0}
    def big(q, limit): calls["big"] += 1; return "BIG"
    def small(q): calls["small"] += 1; return "SMALL"
    clock = FakeClock()
    r = route("hi", big, small, 1.0, Breaker(), clock.now, clock.sleep)
    assert r["lane"] == "small" and calls["big"] == 0 and r["fallback"] is False


def test_hard_goes_out():
    calls = {"big": 0}
    def big(q, limit): calls["big"] += 1; return "BIG"
    def small(q): return "SMALL"
    clock = FakeClock()
    r = route("write a python function", big, small,
              1.0, Breaker(), clock.now, clock.sleep)
    assert calls["big"] == 1 and r["lane"] == "big"


def test_slow_big_falls_back():
    def big(q, limit): raise TimeoutError("slow")
    def small(q): return "SMALL"
    clock = FakeClock()
    r = ask("hard q", big, small, 1.0, clock.sleep)
    assert r["fallback"] is True and r["answer"] == "SMALL"


def test_busy_retried_exactly_once():
    calls = {"n": 0}

    def big(q, limit):
        calls["n"] += 1
        if calls["n"] == 1:
            raise Busy("429")
        return "BIG"

    def small(q): return "SMALL"
    clock = FakeClock()
    r = ask("hard q", big, small, 1.0, clock.sleep)
    assert calls["n"] == 2 and r["answer"] == "BIG" and r["fallback"] is False


def test_breaker_trips_and_recovers():
    b = Breaker()
    now = 0.0
    for _ in range(3):
        b.record(False, now)
        now += 1
    assert b.allow(now) is False
    now = b.opened_at + 60.0
    assert b.allow(now) is True
    assert b.allow(now) is False
    b.record(True, now)
    assert b.allow(now + 1) is True


def test_breaker_recovery_through_route():
    b = Breaker()
    clock = FakeClock()
    def dead_big(q, limit): raise Down("dead")
    def small(q): return "SMALL"

    # Trip the breaker with 3 failures
    for _ in range(3):
        route("write a python function", dead_big,
              small, 1.0, b, clock.now, clock.sleep)
        clock.t += 1

    assert b.allow(clock.now()) is False

    # Advance clock 60s, it should allow one test through
    clock.t += 60.0
    assert b.allow(clock.now()) is True
