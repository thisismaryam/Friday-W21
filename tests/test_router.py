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


def test_code_signs_are_case_insensitive():
    assert is_hard("DEF add(a, b): return a + b")


@pytest.mark.parametrize("question", ['x = 3', 'print("hello")', "IMPORT math"])
def test_common_code_signs_are_hard(question):
    assert is_hard(question)


def test_slow_big_falls_back():
    def big(q, limit): raise TimeoutError("slow")
    def small(q): return "SMALL"
    clock = FakeClock()
    r = ask("write a python function", big, small, 1.0, clock.sleep)
    assert r["fallback"] is True and r["answer"] == "SMALL"


def test_busy_retried_once_after_pause_with_limit():
    limits = []
    pauses = []

    def big(q, limit):
        limits.append(limit)
        if len(limits) == 1:
            raise Busy("429")
        return "BIG"

    def small(q): return "SMALL"
    r = ask("write a python function", big, small, 2.5, pauses.append)
    assert limits == [2.5, 2.5]
    assert pauses == [1.0]
    assert r["answer"] == "BIG" and r["fallback"] is False


@pytest.mark.parametrize(("failure", "expected_calls"), [(Down, 1), (Busy, 2)])
def test_down_or_second_busy_falls_back(failure, expected_calls):
    limits = []
    pauses = []

    def big(q, limit):
        limits.append(limit)
        raise failure("unavailable")

    def small(q): return "SMALL"
    r = ask("write a python function", big, small, 3.0, pauses.append)
    assert limits == [3.0] * expected_calls
    assert pauses == ([1.0] if failure is Busy else [])
    assert r == {"answer": "SMALL", "fallback": True}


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

    for _ in range(3):
        route("write a python function", dead_big,
              small, 1.0, b, clock.now, clock.sleep)
        clock.t += 1

    assert b.allow(clock.now()) is False
    clock.t += 60.0
    assert b.allow(clock.now()) is True
