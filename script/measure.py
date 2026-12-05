"""Measure both models on 20 questions: score, p95 slow time, cost."""
import os
import json
import time
import statistics
import requests
import subprocess

QUESTIONS = json.load(open("test_questions.json"))

# --- small model: Ollama local ---


def small(question):
    t0 = time.perf_counter()
    r = requests.post(
        "http://localhost:11434/api/generate",
        json={"model": "qwen3:1.7b", "prompt": question, "stream": False},
        timeout=120,
    )
    r.raise_for_status()
    elapsed = time.perf_counter() - t0
    return r.json().get("response", ""), elapsed


# --- big model: pick a free one. Groq free tier is fast and easy ---
# Sign up at console.groq.com, get a free API key, put it in GROQ_API_KEY env var.
# Model: "llama-3.1-8b-instant" or similar free model.
GROQ_KEY = os.environ["GROQ_API_KEY"]


def big(question):
    t0 = time.perf_counter()
    r = requests.post(
        "https://api.groq.com/openai/v1/chat/completions",
        headers={"Authorization": f"Bearer {GROQ_KEY}"},
        json={"model": "llama-3.1-8b-instant",
              "messages": [{"role": "user", "content": question}]},
        timeout=60,
    )
    r.raise_for_status()
    elapsed = time.perf_counter() - t0
    return r.json()["choices"][0]["message"]["content"], elapsed

# --- p95 by nearest rank (as the brief specifies) ---


def p95(times):
    s = sorted(times)
    idx = int(round(0.95 * (len(s) - 1)))
    return s[idx]


# --- run, and score yourself manually (or with a rubric) ---
results = []
for q in QUESTIONS:
    s_ans, s_t = small(q)
    b_ans, b_t = big(q)
    results.append({
        "q": q, "small_ans": s_ans, "small_t": s_t,
        "big_ans": b_ans, "big_t": b_t,
    })
    print(f"done: {q[:40]}... small={s_t:.2f}s big={b_t:.2f}s")

small_times = [r["small_t"] for r in results]
big_times = [r["big_t"] for r in results]
print(f"\nsmall p95 = {p95(small_times):.2f}s")
print(f"big   p95 = {p95(big_times):.2f}s")
json.dump(results, open("measure_results.json", "w"), indent=2)
