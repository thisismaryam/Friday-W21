# Costs per 1,000 questions

Assumptions:
- Based on my 20 test questions, 8 were "hard" and 12 were "easy" (40% hard).
- Small model is local (Ollama qwen3:1.7b) and completely free.
- Big model is Groq free tier (30 req/min limit, 14.4k daily limit).

## Before (everything goes to the big model)
- Big calls: 1,000
- Time cost: 1,000 calls @ ~2.0s each = ~33 minutes total.
- Rate limit risk: High. 1,000 questions will hit the 30 req/min limit if asked quickly.

## After (Routed)
- Big calls: 400 (only the hard questions)
- Small calls: 600 (easy questions) + any fallbacks.
- Time cost: 400 calls @ ~2.0s + 600 calls @ ~0.5s = ~18 minutes total.
- Rate limit risk: Cut by 60%. Much safer for the free tier.

## How I worked it out
- Hard fraction measured from my `test_questions.json` and `is_hard()` rule (8/20 = 40%).
- Times estimated based on local Ollama speed and Groq free-tier API latency.