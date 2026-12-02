"""LLM client — Groq cloud API (default) or a local model via Ollama.

Pick the backend in .env:

    LLM_BACKEND=groq     # cloud, needs GROQ_API_KEY (default)
    LLM_BACKEND=ollama   # local, needs `ollama serve` running; no API key

    LLM_MODEL=...        # optional; defaults below

Both clients expose the same `chat(messages, max_tokens, stream)` method and
return objects shaped like the OpenAI/Groq SDK responses:

    response.choices[0].message.content          # stream=False
    for chunk in response:                         # stream=True
        chunk.choices[0].delta.content

so the rest of the code (summarize.py, generate.py, backend/api.py) does not
care which backend is in use.

Groq: when one key hits rate limits (429), automatically switches to the next
key. Add keys in .env as GROQ_API_KEY, GROQ_API_KEY_2, GROQ_API_KEY_3, etc.
"""

import json
import os
import re
import time
from types import SimpleNamespace

from dotenv import load_dotenv

load_dotenv(override=True)

GROQ_MODEL = "qwen/qwen3.8-27b"
OLLAMA_MODEL = "qwen3:8b"

BACKEND = os.getenv("LLM_BACKEND", "groq").strip().lower() or "groq"
if BACKEND not in ("groq", "ollama"):
    raise ValueError(f"LLM_BACKEND must be 'groq' or 'ollama', got '{BACKEND}'")

IS_LOCAL = BACKEND == "ollama"
MODEL = os.getenv("LLM_MODEL", "").strip() or (OLLAMA_MODEL if IS_LOCAL else GROQ_MODEL)

OLLAMA_URL = os.getenv("OLLAMA_URL", "http://localhost:11434").strip().rstrip("/")
# Ollama's default context window is small and silently truncates long prompts.
# The bill-level summary prompt needs several thousand tokens in + up to 4096 out.
OLLAMA_NUM_CTX = int(os.getenv("OLLAMA_NUM_CTX", "16384"))


# ---------------------------------------------------------------------------
# Response shims (same shape as the Groq/OpenAI SDK objects we read from)
# ---------------------------------------------------------------------------

def _completion(text):
    return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])


def _stream_chunk(text):
    return SimpleNamespace(choices=[SimpleNamespace(delta=SimpleNamespace(content=text))])


# ---------------------------------------------------------------------------
# <think>...</think> removal (reasoning models like qwen3 / deepseek-r1)
# ---------------------------------------------------------------------------

_THINK_RE = re.compile(r"<think>.*?</think>\s*", re.DOTALL)


def strip_thinking(text: str) -> str:
    """Remove reasoning blocks. An unclosed <think> (output cut off) drops the rest."""
    text = _THINK_RE.sub("", text or "")
    if "<think>" in text:
        text = text[:text.index("<think>")]
    return text.strip()


class _ThinkFilter:
    """Streaming version of strip_thinking — tags may be split across tokens."""

    OPEN, CLOSE = "<think>", "</think>"

    def __init__(self):
        self.buf = ""
        self.in_think = False
        self.started = False  # strip leading whitespace before first real text

    def feed(self, token: str) -> str:
        self.buf += token
        out = []
        while True:
            if self.in_think:
                idx = self.buf.find(self.CLOSE)
                if idx == -1:
                    # keep only what could be the start of "</think>"
                    self.buf = self.buf[-(len(self.CLOSE) - 1):]
                    break
                self.buf = self.buf[idx + len(self.CLOSE):]
                self.in_think = False
            else:
                idx = self.buf.find(self.OPEN)
                if idx != -1:
                    out.append(self.buf[:idx])
                    self.buf = self.buf[idx + len(self.OPEN):]
                    self.in_think = True
                    continue
                # emit everything except a possible partial "<think" at the end
                keep = 0
                for k in range(len(self.OPEN) - 1, 0, -1):
                    if self.buf.endswith(self.OPEN[:k]):
                        keep = k
                        break
                out.append(self.buf[:len(self.buf) - keep])
                self.buf = self.buf[len(self.buf) - keep:]
                break
        return self._clean("".join(out))

    def flush(self) -> str:
        text = "" if self.in_think else self.buf
        self.buf = ""
        return self._clean(text)

    def _clean(self, text):
        if not self.started:
            text = text.lstrip()
            if text:
                self.started = True
        return text


# ---------------------------------------------------------------------------
# Groq (cloud)
# ---------------------------------------------------------------------------

class GroqRotatingClient:
    def __init__(self):
        from groq import Groq  # imported lazily so local mode doesn't need it

        self.keys = self._load_keys()
        self.current_idx = 0
        self.clients = [Groq(api_key=k) for k in self.keys]
        self.exhausted = set()  # Track which keys are daily-exhausted
        print(f"    LLM backend: Groq ({MODEL}) — {len(self.keys)} API key(s)")

    def _load_keys(self):
        keys = []
        primary = os.getenv("GROQ_API_KEY", "").strip()
        if primary:
            keys.append(primary)
        for i in range(2, 20):
            key = os.getenv(f"GROQ_API_KEY_{i}", "").strip()
            if key:
                keys.append(key)
        if not keys:
            raise ValueError(
                "No GROQ_API_KEY found in .env "
                "(or set LLM_BACKEND=ollama to use a local model)"
            )
        return keys

    @property
    def client(self):
        return self.clients[self.current_idx]

    def _rotate(self):
        old = self.current_idx + 1
        self.exhausted.add(self.current_idx)

        # Find next non-exhausted key
        for _ in range(len(self.keys)):
            self.current_idx = (self.current_idx + 1) % len(self.keys)
            if self.current_idx not in self.exhausted:
                print(f"\n    Key {old} rate-limited → switching to key {self.current_idx + 1}/{len(self.keys)}")
                return True

        # All keys exhausted
        return False

    def chat(self, messages, max_tokens=1024, stream=False):
        """Make a chat completion with automatic key rotation on 429 errors."""
        max_retries = 3

        for retry in range(max_retries):
            try:
                return self.client.chat.completions.create(
                    model=MODEL,
                    messages=messages,
                    max_tokens=max_tokens,
                    stream=stream,
                )
            except Exception as e:
                error_str = str(e)
                if "429" not in error_str and "rate_limit" not in error_str.lower():
                    raise  # Non-rate-limit error, don't retry

                # Try rotating to another key
                if self._rotate():
                    time.sleep(1)
                    continue

                # All keys exhausted — wait for reset
                wait = 120 * (retry + 1)
                print(f"\n    All {len(self.keys)} keys rate-limited. Waiting {wait}s for reset...")
                time.sleep(wait)
                self.exhausted.clear()  # Reset exhausted set after waiting
                self.current_idx = 0

        # Final attempt after all waits
        return self.client.chat.completions.create(
            model=MODEL,
            messages=messages,
            max_tokens=max_tokens,
            stream=stream,
        )


# ---------------------------------------------------------------------------
# Ollama (local)
# ---------------------------------------------------------------------------

class OllamaClient:
    """Talks to Ollama's native /api/chat endpoint.

    The native API (unlike Ollama's OpenAI-compatible one) lets us set the
    context window per request and turn off "thinking" for reasoning models.
    """

    def __init__(self):
        import httpx

        self.httpx = httpx
        self.url = f"{OLLAMA_URL}/api/chat"
        # Local generation of a long summary can take minutes; read timeout is
        # the gap between bytes, which for non-streaming is the whole response.
        self.timeout = httpx.Timeout(connect=10.0, read=900.0, write=60.0, pool=None)
        self.send_think = True  # flipped off if this Ollama/model rejects it
        self._check_server()
        print(f"    LLM backend: Ollama ({MODEL}) at {OLLAMA_URL}, num_ctx={OLLAMA_NUM_CTX}")

    def _check_server(self):
        try:
            r = self.httpx.get(f"{OLLAMA_URL}/api/tags", timeout=5.0)
            r.raise_for_status()
        except Exception as e:
            raise RuntimeError(
                f"Could not reach Ollama at {OLLAMA_URL} ({e}).\n"
                f"    Start it with `ollama serve` (or open the Ollama app)."
            ) from None

        names = {m.get("name", "") for m in r.json().get("models", [])}
        wanted = MODEL if ":" in MODEL else f"{MODEL}:latest"
        if wanted not in names:
            raise RuntimeError(
                f"Model '{MODEL}' is not downloaded in Ollama.\n"
                f"    Run: ollama pull {MODEL}\n"
                f"    Installed: {', '.join(sorted(names)) or '(none)'}"
            )

    def _payload(self, messages, max_tokens, stream):
        payload = {
            "model": MODEL,
            "messages": messages,
            "stream": stream,
            "options": {
                "num_ctx": OLLAMA_NUM_CTX,
                "num_predict": max_tokens,
            },
        }
        if self.send_think:
            payload["think"] = False
        return payload

    def _raise_for_error(self, status, body):
        try:
            msg = json.loads(body).get("error", body)
        except Exception:
            msg = body
        raise RuntimeError(f"Ollama error {status}: {msg}")

    def _is_think_rejection(self, status, body):
        return status == 400 and "think" in body.lower()

    def chat(self, messages, max_tokens=1024, stream=False):
        if stream:
            return self._chat_stream(messages, max_tokens)

        for _ in range(2):
            r = self.httpx.post(self.url, json=self._payload(messages, max_tokens, False),
                                timeout=self.timeout)
            if r.status_code == 200:
                text = r.json().get("message", {}).get("content", "")
                return _completion(strip_thinking(text))
            if self.send_think and self._is_think_rejection(r.status_code, r.text):
                self.send_think = False
                continue
            self._raise_for_error(r.status_code, r.text)

    def _chat_stream(self, messages, max_tokens):
        for _ in range(2):
            with self.httpx.stream("POST", self.url,
                                   json=self._payload(messages, max_tokens, True),
                                   timeout=self.timeout) as r:
                if r.status_code != 200:
                    body = r.read().decode("utf-8", "replace")
                    if self.send_think and self._is_think_rejection(r.status_code, body):
                        self.send_think = False
                        continue
                    self._raise_for_error(r.status_code, body)

                filt = _ThinkFilter()
                for line in r.iter_lines():
                    if not line.strip():
                        continue
                    data = json.loads(line)
                    if data.get("error"):
                        raise RuntimeError(f"Ollama error: {data['error']}")
                    token = data.get("message", {}).get("content", "")
                    text = filt.feed(token) if token else ""
                    if text:
                        yield _stream_chunk(text)
                    if data.get("done"):
                        break
                tail = filt.flush()
                if tail:
                    yield _stream_chunk(tail)
                return


# Singleton instance
_client = None


def get_client():
    global _client
    if _client is None:
        _client = OllamaClient() if IS_LOCAL else GroqRotatingClient()
    return _client
