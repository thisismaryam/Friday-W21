# FRIDAY Router — Plan

## The problem
Every question FRIDAY receives currently goes to one model, and that model is slow,
limited, or down at the worst possible moment. A single big cloud model means every
easy question waits behind a queue, every hard question competes with free-tier rate
limits, and a network hiccup freezes the whole assistant. FRIDAY needs to send easy
questions to the small local model and reserve the big cloud model for the hard ones,
with a time limit, a retry, an honest fallback, and a breaker so a broken model
stops being tried.

## Who it's for
Me and my friends, every time we ask FRIDAY something.

## Done (checkable)
- [ ] Easy questions are answered by the local small model (qwen3:1.7b) — no network call.
- [ ] On my 20 test questions, the routed score stays at or above my bar: **X / 20**
      (fill X in after measuring — pick the number the router actually achieves or better).
- [ ] FRIDAY never waits longer than the big model's time limit (95th-percentile slow
      answer + margin) before falling back; the fallback is marked in the reply.