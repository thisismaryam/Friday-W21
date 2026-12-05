import requests
from router import Busy, Down
import os
import requests
from router import Busy, Down

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"
GROQ_KEY = os.environ.get("GROQ_API_KEY", "")


def call_big(question: str, limit: float) -> str:
    try:
        r = requests.post(
            GROQ_URL,
            headers={"Authorization": f"Bearer {GROQ_KEY}"},
            json={...},
            timeout=limit,   # <- requests honors this as the overall timeout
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
    try:
        r = requests.post("http://localhost:11434/api/generate",
                          json={"model": "qwen3:1.7b", "prompt": question,
                                "stream": False}, timeout=120)
        r.raise_for_status()
        return r.json()["response"]
    except requests.Timeout as e:
        raise TimeoutError(str(e)) from e
    except requests.ConnectionError as e:
        raise Down(str(e)) from e
