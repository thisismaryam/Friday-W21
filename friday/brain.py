"""
BARBIE's brain.

Normal mode  -> calls the cloud API (or whatever BARBIE used before).
Private mode -> FRIDAY_PRIVATE=1 forces every request to the local runner
                at FRIDAY_LOCAL_URL (default http://localhost:11434) ONLY.
                If the runner is off, we raise a clear error and never
                touch the network anywhere else.
"""

from urllib.parse import urlparse
import json
import os
import urllib.error
import urllib.request


# Default local runner address (Ollama's own address, no path).
DEFAULT_LOCAL_URL = "http://localhost:11434"


class LocalRunnerDown(RuntimeError):
    """Raised when private mode is on but the local runner isn't answering."""


def _is_private() -> bool:
    return os.environ.get("FRIDAY_PRIVATE") == "1"


def _local_base() -> str:
    # Trailing slash stripped so we can safely append a path.
    return os.environ.get("FRIDAY_LOCAL_URL", DEFAULT_LOCAL_URL).rstrip("/")


def _local_chat_url() -> str:
    url = _local_base()
    if urlparse(url).hostname not in {"localhost", "127.0.0.1", "::1"}:
        raise LocalRunnerDown(
            f"Private mode refused a non-local URL ({url}). Nothing was sent.")
    return url + "/v1/chat/completions"


def _post_json(url: str, payload: dict, timeout: float = 30.0) -> dict:
    """POST JSON to url, return the parsed JSON. Network failures bubble up."""
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _ask_local(messages: list[dict]) -> str:
    """
    Send the whole conversation to the local model and return its text.
    Raises LocalRunnerDown with a clear message if the runner is off.
    """
    payload = {
        "model": os.environ.get("FRIDAY_LOCAL_MODEL", "qwen3:1.7b"),
        "messages": messages,
        "stream": False,
        "think": False,
    }
    url = _local_chat_url()
    try:
        body = _post_json(url, payload, timeout=120.0)
    except urllib.error.URLError as exc:
        # This fires when the runner is off or the address is wrong.
        raise LocalRunnerDown(
            f"Private mode is on but the local runner is not answering at "
            f"{url}. Start it (e.g. `ollama serve`) and try again. "
            f"Nothing was sent to the cloud. ({exc})"
        ) from exc

    try:
        return body["choices"][0]["message"]["content"]
    except (KeyError, IndexError) as exc:
        raise LocalRunnerDown(
            f"Local runner at {url} returned an unexpected reply: {body!r}"
        ) from exc


def _ask_cloud(messages: list[dict]) -> str:
    """
    Normal mode: calls the cloud model.
    Uses standard OpenAI-compatible API (works for Groq, OpenRouter, Gemini, etc).
    """
    api_key = os.environ.get("CLOUD_API_KEY")
    base_url = os.environ.get(
        "CLOUD_BASE_URL", "https://api.groq.com/openai/v1")

    if not api_key:
        raise RuntimeError("Normal mode requires CLOUD_API_KEY to be set.")

    url = base_url.rstrip("/") + "/chat/completions"
    payload = {
        "model": os.environ.get("CLOUD_MODEL", "llama3-8b-8192"),
        "messages": messages,
        "stream": False,
    }

    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=data,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}"
        },
        method="POST",
    )

    try:
        with urllib.request.urlopen(req, timeout=30.0) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return body["choices"][0]["message"]["content"]
    except urllib.error.URLError as exc:
        raise RuntimeError(f"Cloud API failed: {exc}") from exc


def ask(messages: list[dict]) -> str:
    """
    The one function BARBIE calls. `messages` is a list of
    {"role": "user"|"assistant"|"system", "content": "..."} dicts.

    In private mode this only ever talks to FRIDAY_LOCAL_URL.
    """
    if _is_private():
        return _ask_local(messages)
    return _ask_cloud(messages)
