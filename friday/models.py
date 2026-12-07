# friday/models.py
import os
import requests
from router import Busy, Down

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "openai/gpt-oss-20b"  # Updated model name
GROQ_KEY = os.environ.get("GROQ_API_KEY", "")


def call_big(question: str, limit: float) -> str:
    try:
        r = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_KEY}"},
            json={
                "model": GROQ_MODEL,
                "messages": [{"role": "user", "content": question}]
            },
            timeout=limit,
        )
    except requests.Timeout as e:
        raise TimeoutError(str(e)) from e
    except requests.ConnectionError as e:
        raise Down(str(e)) from e

    if r.status_code in (429, 503):
        raise Busy(f"HTTP {r.status_code}")
    if not r.ok:
        raise Down(f"HTTP {r.status_code}")

    return r.json()["choices"][0]["message"]["content"]


def call_small(question: str) -> str:
    """Calls the local Ollama model."""
    try:
        r = requests.post(
            "http://localhost:11434/api/generate",
            json={"model": "qwen3:1.7b", "prompt": question, "stream": False},
            timeout=60,
        )
    except requests.Timeout as e:
        raise TimeoutError(str(e)) from e
    except requests.ConnectionError as e:
        raise Down(str(e)) from e

    if not r.ok:
        raise Down(f"HTTP {r.status_code}")

    return r.json().get("response", "")
