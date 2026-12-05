# Costs per 1,000 questions

Assumptions:
- Based on my 20 test questions, 10 were "hard" and 10 were "easy" (50% hard).
- Small model is local (Ollama qwen3:1.7b) and completely free.
- Big model is Groq free tier (30 req/min limit, 14.4k daily limit).

## Before (everything goes to the big model)
- Big calls: 1,000
- Time cost: 1,000 calls @ ~__s each = ~__ minutes total.
- Rate limit risk: High. 1,000 questions will hit the 30 req/min limit if asked quickly.

## After (Routed)
- Big calls: 500 (only the hard questions)
- Small calls: 500 (easy questions) + any fallbacks.
- Time cost: 500 calls @ ~__s + 500 calls @ ~__s = ~__ minutes total.
- Rate limit risk: Cut in half. Much safer for the free tier.

## How I worked it out
- Hard fraction measured from my `test_questions.json` and `is_hard()` rule.
- Times measured using `scripts/measure.py`.