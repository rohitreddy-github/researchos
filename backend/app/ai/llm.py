"""LLM access behind one small interface, with interchangeable providers.

Features never depend on a model being available. They call :func:`get_llm`, and when it
returns ``None`` (nothing configured) or a call raises :class:`LLMError`, they fall back
to their evidence-only path.
"""

import json
import re
import time
from abc import ABC, abstractmethod
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any
from uuid import UUID

import httpx

from app.core.config import settings
from app.core.logging import get_logger
from app.core.metrics import AI_LATENCY

logger = get_logger(__name__)

MAX_OUTPUT_TOKENS = 16000
_RETRYABLE = {429, 500, 502, 503, 504}


class LLMError(RuntimeError):
    """The model could not produce a usable answer."""


class LLMProvider(ABC):
    name: str
    model: str

    @abstractmethod
    def stream(self, system: str, prompt: str) -> Iterator[str]: ...

    @abstractmethod
    def complete(self, system: str, prompt: str, *, json_mode: bool) -> str: ...


class _HTTPProvider(LLMProvider):
    """Shared request handling for providers called over plain HTTP."""

    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        self._client = httpx.Client(
            timeout=httpx.Timeout(settings.LLM_TIMEOUT_SECONDS, connect=10),
            transport=transport,
        )

    def _post(self, url: str, headers: dict[str, str], body: dict) -> dict[str, Any]:
        for attempt in range(3):
            try:
                response = self._client.post(url, headers=headers, json=body)
            except httpx.HTTPError as exc:
                error = LLMError(f"{self.name} is unreachable: {type(exc).__name__}")
            else:
                if response.is_success:
                    try:
                        return response.json()
                    except ValueError as exc:
                        raise LLMError(f"{self.name} sent an invalid reply") from exc
                error = LLMError(self._describe(response.status_code, response.text))
                if response.status_code not in _RETRYABLE:
                    raise error
            if attempt == 2:
                raise error
            time.sleep(1.5 * 2**attempt)
        raise AssertionError("unreachable")

    def _sse(self, url: str, headers: dict[str, str], body: dict) -> Iterator[dict]:
        try:
            with self._open_stream(url, headers, body) as r:
                for line in r.iter_lines():
                    if line.startswith("data:"):
                        data = line[5:].strip()
                        if data and data != "[DONE]":
                            yield json.loads(data)
        except httpx.HTTPError as exc:
            raise LLMError(f"{self.name} stream failed: {type(exc).__name__}") from exc
        except ValueError as exc:
            raise LLMError(f"{self.name} sent an invalid reply") from exc

    @contextmanager
    def _open_stream(
        self, url: str, headers: dict[str, str], body: dict
    ) -> Iterator[httpx.Response]:
        """Retries only before the first byte, so no text is ever sent twice."""
        timeout = httpx.Timeout(settings.LLM_STREAM_TIMEOUT_SECONDS, connect=10)
        for attempt in range(3):
            with self._client.stream(
                "POST", url, headers=headers, json=body, timeout=timeout
            ) as r:
                if r.is_success:
                    yield r
                    return
                r.read()
                if r.status_code not in _RETRYABLE or attempt == 2:
                    raise LLMError(self._describe(r.status_code, r.text))
            time.sleep(1.5 * 2**attempt)

    def _describe(self, status: int, body: str) -> str:
        # Providers echo request details in error bodies; keep only a short reason.
        try:
            error = json.loads(body).get("error", {})
            reason = error.get("message", "") if isinstance(error, dict) else str(error)
        except (ValueError, AttributeError):
            reason = ""
        return f"{self.name} returned HTTP {status}. {reason[:200]}".strip()


class GeminiProvider(_HTTPProvider):
    name = "gemini"
    _base = "https://generativelanguage.googleapis.com/v1beta/models"

    def __init__(self, transport: httpx.BaseTransport | None = None) -> None:
        super().__init__(transport)
        self.model = settings.GEMINI_MODEL
        # A header, not a query parameter, so the key never ends up in a logged URL.
        self._headers = {"x-goog-api-key": settings.GOOGLE_API_KEY}

    @staticmethod
    def _body(system: str, prompt: str, json_mode: bool = False) -> dict:
        config: dict[str, Any] = {"maxOutputTokens": MAX_OUTPUT_TOKENS}
        if json_mode:
            config["responseMimeType"] = "application/json"
        return {
            "systemInstruction": {"parts": [{"text": system}]},
            "contents": [{"role": "user", "parts": [{"text": prompt}]}],
            "generationConfig": config,
        }

    @staticmethod
    def _text(payload: dict) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        return "".join(p.get("text", "") for p in parts if not p.get("thought"))

    def complete(self, system: str, prompt: str, *, json_mode: bool) -> str:
        url = f"{self._base}/{self.model}:generateContent"
        payload = self._post(url, self._headers, self._body(system, prompt, json_mode))
        return self._text(payload)

    def stream(self, system: str, prompt: str) -> Iterator[str]:
        url = f"{self._base}/{self.model}:streamGenerateContent?alt=sse"
        for event in self._sse(url, self._headers, self._body(system, prompt)):
            if text := self._text(event):
                yield text


class OpenAICompatibleProvider(_HTTPProvider):
    """OpenAI, and anything that speaks its chat API, such as Ollama."""

    def __init__(
        self,
        name: str,
        base_url: str,
        model: str,
        api_key: str = "",
        transport: httpx.BaseTransport | None = None,
    ) -> None:
        super().__init__(transport)
        self.name = name
        self.model = model
        self._url = f"{base_url.rstrip('/')}/chat/completions"
        self._headers = {"Authorization": f"Bearer {api_key}"} if api_key else {}

    def _body(self, system: str, prompt: str) -> dict:
        return {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": prompt},
            ],
        }

    def complete(self, system: str, prompt: str, *, json_mode: bool) -> str:
        body = self._body(system, prompt)
        if json_mode:
            body["response_format"] = {"type": "json_object"}
        payload = self._post(self._url, self._headers, body)
        choices = payload.get("choices") or []
        return (choices[0]["message"].get("content") or "") if choices else ""

    def stream(self, system: str, prompt: str) -> Iterator[str]:
        body = self._body(system, prompt) | {"stream": True}
        for event in self._sse(self._url, self._headers, body):
            choices = event.get("choices") or []
            if choices and (text := (choices[0].get("delta") or {}).get("content")):
                yield text


class AnthropicProvider(LLMProvider):
    name = "anthropic"

    def __init__(self) -> None:
        import anthropic

        self._errors = anthropic
        self.model = settings.ANTHROPIC_MODEL
        self._client = anthropic.Anthropic(
            api_key=settings.ANTHROPIC_API_KEY, timeout=settings.LLM_TIMEOUT_SECONDS
        )

    def stream(self, system: str, prompt: str) -> Iterator[str]:
        try:
            with self._client.messages.stream(
                model=self.model,
                max_tokens=MAX_OUTPUT_TOKENS,
                system=system,
                messages=[{"role": "user", "content": prompt}],
            ) as stream:
                yield from stream.text_stream
                if stream.get_final_message().stop_reason == "refusal":
                    raise LLMError("anthropic declined the request")
        except self._errors.RateLimitError as exc:
            raise LLMError("anthropic rate limit reached") from exc
        except self._errors.APIStatusError as exc:
            raise LLMError(f"anthropic returned HTTP {exc.status_code}") from exc
        except self._errors.APIConnectionError as exc:
            raise LLMError("anthropic is unreachable") from exc

    def complete(self, system: str, prompt: str, *, json_mode: bool) -> str:
        if json_mode:
            system += "\n\nRespond with one JSON object and nothing else."
        return "".join(self.stream(system, prompt))


class LLM:
    """A provider plus timing, usage records and JSON parsing."""

    def __init__(self, provider: LLMProvider) -> None:
        self.provider = provider

    @property
    def label(self) -> str:
        return f"{self.provider.name}/{self.provider.model}"

    def text(self, system: str, prompt: str, *, user_id: UUID, feature: str) -> str:
        return self._run(system, prompt, user_id, feature, json_mode=False)

    def json(self, system: str, prompt: str, *, user_id: UUID, feature: str) -> dict:
        raw = self._run(system, prompt, user_id, feature, json_mode=True)
        return parse_json_object(raw)

    def stream(
        self, system: str, prompt: str, *, user_id: UUID, feature: str
    ) -> Iterator[str]:
        started = time.perf_counter()
        length = 0
        success = False
        try:
            for piece in self.provider.stream(system, prompt):
                length += len(piece)
                yield piece
            if not length:
                raise LLMError(f"{self.provider.name} returned an empty answer")
            success = True
        except GeneratorExit:  # the reader stopped the answer; the call itself worked
            success = True
            raise
        finally:
            self._record(user_id, feature, started, len(prompt), length, success)

    def _run(
        self, system: str, prompt: str, user_id: UUID, feature: str, *, json_mode: bool
    ) -> str:
        started = time.perf_counter()
        answer = ""
        try:
            answer = self.provider.complete(system, prompt, json_mode=json_mode)
            if not answer.strip():
                raise LLMError(f"{self.provider.name} returned an empty answer")
            return answer.strip()
        finally:
            self._record(user_id, feature, started, len(prompt), len(answer), bool(answer))

    def _record(
        self,
        user_id: UUID,
        feature: str,
        started: float,
        prompt_chars: int,
        response_chars: int,
        success: bool,
    ) -> None:
        from app.db.session import session_scope
        from app.models.usage import AIUsage

        seconds = time.perf_counter() - started
        outcome = "success" if success else "failure"
        AI_LATENCY.labels(self.provider.name, outcome).observe(seconds)
        logger.info(
            "AI request",
            extra={
                "feature": feature,
                "provider": self.provider.name,
                "model": self.provider.model,
                "duration_ms": round(seconds * 1000),
                "success": success,
            },
        )
        try:
            with session_scope() as db:
                db.add(
                    AIUsage(
                        user_id=user_id,
                        feature=feature,
                        provider=self.provider.name,
                        model=self.provider.model,
                        latency_ms=round(seconds * 1000),
                        prompt_chars=prompt_chars,
                        response_chars=response_chars,
                        success=success,
                    )
                )
                db.commit()
        except Exception as exc:  # usage accounting must never break a feature
            logger.warning("Could not record AI usage", extra={"error": str(exc)})


def parse_json_object(raw: str) -> dict:
    """Parse a JSON object, tolerating code fences or prose around it."""
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    start, end = text.find("{"), text.rfind("}")
    if start == -1 or end <= start:
        raise LLMError("The model did not return JSON")
    try:
        value = json.loads(text[start : end + 1])
    except json.JSONDecodeError as exc:
        raise LLMError("The model returned malformed JSON") from exc
    if not isinstance(value, dict):
        raise LLMError("The model did not return a JSON object")
    return value


def _resolve_provider_name() -> str:
    choice = settings.LLM_PROVIDER.strip().lower()
    if choice != "auto":
        return choice
    if settings.GOOGLE_API_KEY:
        return "gemini"
    if settings.OPENAI_API_KEY:
        return "openai"
    if settings.ANTHROPIC_API_KEY:
        return "anthropic"
    return "none"


def _build() -> LLM | None:
    name = _resolve_provider_name()
    if name in ("none", ""):
        return None
    if name == "gemini" and settings.GOOGLE_API_KEY:
        return LLM(GeminiProvider())
    if name == "openai" and settings.OPENAI_API_KEY:
        return LLM(
            OpenAICompatibleProvider(
                "openai",
                settings.OPENAI_BASE_URL,
                settings.OPENAI_MODEL,
                settings.OPENAI_API_KEY,
            )
        )
    if name == "ollama":
        return LLM(
            OpenAICompatibleProvider(
                "ollama", settings.OLLAMA_BASE_URL, settings.OLLAMA_MODEL
            )
        )
    if name == "anthropic" and settings.ANTHROPIC_API_KEY:
        return LLM(AnthropicProvider())
    logger.warning(
        "LLM provider is not usable; running in evidence-only mode",
        extra={"provider": name},
    )
    return None


_instance: LLM | None = None
_resolved = False


def get_llm() -> LLM | None:
    """The configured model, or ``None`` when the app runs in evidence-only mode."""
    global _instance, _resolved
    if not _resolved:
        _instance = _build()
        _resolved = True
    return _instance


def set_llm(llm: LLM | None) -> None:
    """Replace the model (used by tests)."""
    global _instance, _resolved
    _instance, _resolved = llm, True
