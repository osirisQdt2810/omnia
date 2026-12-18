"""OpenAI-compatible LLM provider (OpenAI, OpenRouter, or any compatible endpoint)."""

from __future__ import annotations

import base64
import itertools
from collections.abc import Iterator, Mapping, Sequence
from typing import Any, ClassVar, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import ChatMessage, ChatTurn, ToolSpec
from omnia.core.intelligence.providers.llm.context_window import ContextWindow
from omnia.core.intelligence.providers.llm.contract import (
    ChatStreamItem,
    LLMProvider,
    PromptParts,
    StreamChunk,
)
from omnia.core.intelligence.providers.llm.openai_compatible.listed_model import (
    ListedModel,
)
from omnia.core.intelligence.providers.llm.openai_compatible.served_window import (
    ServedWindow,
)
from omnia.core.intelligence.providers.llm.openai_compatible.stream_decoder import (
    ChatStreamDecoder,
)
from omnia.core.intelligence.providers.llm.openai_compatible.tool_wire import (
    OpenAIToolWire,
)
from omnia.core.intelligence.providers.llm.registry import register_llm
from omnia.core.intelligence.providers.openai_family import (
    openai_family_base_url,
    require_base_url,
)
from omnia.core.language.i18n import Text
from omnia.core.system.network.transport import DEFAULT_HTTP_CLIENT, HttpClient


@register_llm("openai", "openrouter", "openai_compatible")
class OpenAICompatibleProvider(LLMProvider):
    """Talks to any ``/chat/completions`` + ``/images/generations`` compatible API."""

    name = "openai_compatible"
    display_names: ClassVar[Mapping[str, str]] = {
        "openai": "OpenAI",  # i18n: keep (a name)
        "openrouter": "OpenRouter",  # i18n: keep (a name)
        "openai_compatible": "OpenAI-compatible",  # i18n: keep (a name)
    }
    # OpenAI-hosted models cache a repeated prompt prefix automatically above a token threshold,
    # with nothing extra on the wire — so the inherited concatenating ``generate_cached_text``
    # already benefits and only ``cached_tokens`` needs reporting. Anthropic-family models via
    # OpenRouter instead need an explicit marker, which is what ``prompt_cache_control`` turns
    # on. A self-hosted endpoint may do neither; then the request is byte-for-byte today's.
    supports_prompt_cache = True
    # Declared True because the CLASS can send ``response_format``; whether a given endpoint
    # honours it is per MODEL (an OpenRouter deployment may ignore or reject it), so the wire
    # change itself is behind ``[llm.<name>].json_output``. The flag advertises the capability;
    # the setting decides whether to use it. See ``generate_json``.
    supports_json_output = True
    # Every server of the family takes ``tools`` the same way (ADR-070); one that cannot (a
    # llama.cpp started without ``--jinja``) answers the first call with an error, and the
    # Assistant falls back to its one-call answer.
    supports_tools = True

    def __init__(
        self,
        api_key: str,
        base_url: str = "https://api.openai.com/v1",
        model: str = "gpt-4o-mini",
        image_model: Optional[str] = None,
        temperature: float = 0.7,
        http: Optional[HttpClient] = None,
        prompt_cache_control: bool = False,
        json_output: bool = False,
        mode: str = "",
    ) -> None:
        if not api_key:
            raise ProviderError(
                Text(
                    "OpenAI-compatible provider requires an api_key",
                    "Nhà cung cấp kiểu OpenAI-compatible cần một api_key",
                )
            )
        self._api_key = api_key
        self._base_url = base_url.rstrip("/")
        self._model = model
        self._image_model = image_model or "gpt-image-1"
        self._temperature = temperature
        self._http = http or DEFAULT_HTTP_CLIENT
        self._prompt_cache_control = prompt_cache_control
        self._json_output = json_output
        # Where an omnia-infer endpoint runs the model (``cpu``/``gpu``; "" lets it choose),
        # sent with every request as its ``X-Omnia-Mode`` header.
        self._mode = mode

    @classmethod
    def from_config(
        cls, config: dict[str, Any], http: Optional[HttpClient] = None
    ) -> OpenAICompatibleProvider:
        """Build the provider for whichever openai-family name ``config`` selects.

        Args:
            config: The provider's config subsection (``provider`` picks the default base URL).
            http: Optional HTTP client to inject.

        Returns:
            The configured provider.
        """
        # This class serves three config names, so the whole config goes to the resolver: the
        # name inside it is the only thing that distinguishes an openrouter build from an
        # openai one.
        return cls(
            api_key=config.get("api_key", ""),
            base_url=openai_family_base_url(config),
            model=config.get("model", "gpt-4o-mini"),
            image_model=config.get("image_model"),
            temperature=float(config.get("temperature", 0.7)),
            http=http,
            prompt_cache_control=bool(config.get("prompt_cache_control", False)),
            json_output=bool(config.get("json_output", False)),
            mode=str(config.get("mode", "") or ""),
        )

    def _headers(self) -> dict[str, str]:
        from omnia.core.intelligence.providers.endpoints.mode_header import ModeHeader

        return {"Authorization": f"Bearer {self._api_key}", **ModeHeader.of(self._mode)}

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> str:
        text, _usage = self.generate_text_with_usage(
            prompt, system=system, temperature=temperature, max_tokens=max_tokens
        )
        return text

    def _chat(
        self,
        content: object,
        *,
        system: Optional[str],
        temperature: Optional[float],
        max_tokens: Optional[int],
        response_format: Optional[dict[str, Any]] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        """POST one ``/chat/completions`` whose user message carries ``content``.

        ``content`` is a plain string for an ordinary call, or the content-parts list the
        cache-control path needs; ``response_format`` is the JSON-mode envelope, sent only when
        the caller asked for it. Shared so the paths can only differ in those two values — the
        model, temperature, token cap, headers and parsing are literally the same code.
        """
        payload = self._chat_payload(
            content,
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format=response_format,
        )
        resp = self._http.post_json(
            f"{require_base_url(self._base_url)}/chat/completions",
            payload,
            headers=self._headers(),
        )
        # Return the usage parsed from THIS response; also set last_usage for external readers.
        usage = ChatStreamDecoder.usage_of(resp)
        self.last_usage = usage
        try:
            return str(resp["choices"][0]["message"]["content"]), usage
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Unexpected chat response shape: {resp}"
            ) from exc

    def _chat_payload(
        self,
        content: object,
        *,
        system: Optional[str],
        temperature: Optional[float],
        max_tokens: Optional[int],
        response_format: Optional[dict[str, Any]] = None,
    ) -> dict[str, Any]:
        """The ``/chat/completions`` body, shared by the buffered and the streamed call."""
        # ``object`` values, not ``str``: the cache-control path puts a content-parts LIST here.
        messages: list[dict[str, object]] = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": content})
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": messages,
            "temperature": self._temperature if temperature is None else temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if response_format is not None:
            payload["response_format"] = response_format
        return payload

    def stream_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[StreamChunk]:
        """Stream the answer over server-sent events (ADR-050).

        The same request as :meth:`generate_cached_text` (same messages, same cache marker)
        plus ``stream: true`` and ``stream_options.include_usage``, so the usage arrives in the
        final chunk and is yielded ONCE, after the last piece of text. A server that ignores
        ``stream_options`` simply reports no usage, as a buffered call without ``usage`` does;
        one that rejects it with a 400 is asked once more without it (:meth:`_open_stream`), and
        one that answers a stream with an empty body is asked once more, buffered.

        Closing this generator closes the connection (and gives back the limiter permit the
        HTTP layer holds for it): that is how a learner's Stop ends the call.
        """
        payload = self._chat_payload(
            self._content_for(parts),
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )
        payload["stream"] = True
        payload["stream_options"] = {"include_usage": True}
        lines, first = self._open_stream(payload)
        if not first:
            # A 200 with no bytes at all: a gateway that read the engine's stream before passing
            # it on (omnia-llm 0.3.1) sends nothing. Nothing has been shown, so one buffered
            # call answers instead, all at once, rather than an empty answer.
            close = getattr(lines, "close", None)
            if callable(close):
                close()
            text, usage = self.generate_cached_text(
                parts, system=system, temperature=temperature, max_tokens=max_tokens
            )
            if text:
                yield StreamChunk(text=text)
            if usage is not None:
                yield StreamChunk(usage=usage)
            return
        decoder = ChatStreamDecoder()
        try:
            for piece in decoder.texts(itertools.chain(first, lines)):
                yield StreamChunk(text=piece)
        finally:
            close = getattr(lines, "close", None)
            if callable(close):
                close()
            # Set for external readers, as the buffered call does, on every exit (an early
            # stop included, so no earlier call's numbers are left behind); never read here.
            self.last_usage = decoder.usage
        if decoder.usage is not None:
            yield StreamChunk(usage=decoder.usage)

    def _open_stream(
        self, payload: dict[str, Any]
    ) -> tuple[Iterator[bytes], list[bytes]]:
        """The stream's lines, and its first line already read (to see whether it opened).

        ``stream_options`` is newer than ``stream``: a strict server that does not know it
        rejects the request with a 400 before any line, which would turn every streamed answer
        into a failure on a server that streams perfectly well. Such a 400 is asked again ONCE
        without it; the answer then simply carries no usage, as on a server that ignores it.
        Nothing has been shown yet at that point, so nothing is replayed.
        """
        url = f"{require_base_url(self._base_url)}/chat/completions"
        headers = {**self._headers(), "Accept": "text/event-stream"}
        try:
            # Inside the try: a client that does not stream answers (and fails) here.
            lines = iter(self._http.post_json_lines(url, payload, headers=headers))
            return lines, list(itertools.islice(lines, 1))
        except ProviderError as exc:
            # Any 400 before a line, as a server's message for an unknown key is its own: a
            # bad request costs one more round trip, a strict server keeps streaming.
            if exc.status_code != 400:
                raise
        retry = {k: v for k, v in payload.items() if k != "stream_options"}
        lines = iter(self._http.post_json_lines(url, retry, headers=headers))
        return lines, list(itertools.islice(lines, 1))

    def generate_text_with_usage(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        return self._chat(
            prompt, system=system, temperature=temperature, max_tokens=max_tokens
        )

    def generate_cached_text(
        self,
        parts: PromptParts,
        *,
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        """Mark ``parts.prefix`` cacheable, when the endpoint was configured to accept that.

        Anthropic-family models via OpenRouter only cache a prefix that carries an explicit
        ``cache_control`` marker, and a marker can only sit on a content PART — so opting in
        means sending ``content`` as a two-element array instead of a string. That is a wire
        format change and support for it is per MODEL, not per provider: an endpoint that
        rejects the array fails generation outright. Hence the opt-in
        ``[llm.<name>].prompt_cache_control``, default off, and hence the plain-string default
        path being byte-identical to :meth:`generate_text_with_usage`.
        """
        return self._chat(
            self._content_for(parts),
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    def _content_for(self, parts: PromptParts) -> object:
        """The user message's ``content``: one plain string, or two marked parts.

        The plain string is the default and is byte-identical to what an un-split call sends.
        The two-part form is produced only when ``prompt_cache_control`` is on AND the split
        actually produced two non-empty halves — a marker covering the whole prompt would cache
        one note's values and could never hit.
        """
        if not self._prompt_cache_control or not parts.prefix or not parts.suffix:
            return parts.joined()
        return [
            {
                "type": "text",
                "text": parts.prefix,
                "cache_control": {"type": "ephemeral"},
            },
            {"type": "text", "text": parts.suffix},
        ]

    def generate_json(
        self,
        parts: PromptParts,
        *,
        schema: dict[str, Any],
        system: Optional[str] = None,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> tuple[str, Optional[dict[str, int]]]:
        """Ask for a schema-shaped answer, when the endpoint was configured to accept that.

        Gated on ``[llm.<name>].json_output``, default off, for the same reason
        ``prompt_cache_control`` is: ``response_format`` support is per MODEL on an aggregator
        like OpenRouter, and a model that rejects it fails the call outright. With the flag off
        this is an ordinary (still prefix-cacheable) text call and the caller's defensive parse
        does the work it would have had to do anyway.
        """
        if not self._json_output:
            return self.generate_cached_text(
                parts, system=system, temperature=temperature, max_tokens=max_tokens
            )
        return self._chat(
            self._content_for(parts),
            system=system,
            temperature=temperature,
            max_tokens=max_tokens,
            response_format={
                "type": "json_schema",
                "json_schema": {"name": "omnia_items", "schema": schema},
            },
        )

    def chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> ChatTurn:
        """One ``/chat/completions`` call with ``tools`` (ADR-070): text, or tool calls."""
        resp = self._http.post_json(
            f"{require_base_url(self._base_url)}/chat/completions",
            self._tools_payload(messages, tools, temperature, max_tokens),
            headers=self._headers(),
        )
        turn = OpenAIToolWire.turn(resp, ChatStreamDecoder.usage_of(resp))
        self.last_usage = turn.usage
        return turn

    def stream_chat_with_tools(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        *,
        temperature: Optional[float] = None,
        max_tokens: Optional[int] = None,
    ) -> Iterator[ChatStreamItem]:
        """:meth:`chat_with_tools` over server-sent events: text pieces, then the turn.

        The same fallbacks as :meth:`stream_text`: a 400 for ``stream_options`` is asked again
        without it, and a 200 with no bytes is asked again buffered. The tool calls stream in
        pieces and are joined (:class:`ChatStreamDecoder`); they come with the turn, last.
        """
        payload = self._tools_payload(messages, tools, temperature, max_tokens)
        payload["stream"] = True
        payload["stream_options"] = {"include_usage": True}
        lines, first = self._open_stream(payload)
        if not first:
            self._close(lines)
            turn = self.chat_with_tools(
                messages, tools, temperature=temperature, max_tokens=max_tokens
            )
            if turn.text:
                yield StreamChunk(text=turn.text)
            yield turn
            return
        decoder = ChatStreamDecoder()
        text = ""
        try:
            for piece in decoder.texts(itertools.chain(first, lines)):
                text += piece
                yield StreamChunk(text=piece)
        finally:
            self._close(lines)
            self.last_usage = decoder.usage
        yield ChatTurn(text=text, tool_calls=decoder.tool_calls(), usage=decoder.usage)

    def _tools_payload(
        self,
        messages: Sequence[ChatMessage],
        tools: Sequence[ToolSpec],
        temperature: Optional[float],
        max_tokens: Optional[int],
    ) -> dict[str, Any]:
        """The ``/chat/completions`` body of a chat with tools (no ``tools`` key when none:
        some servers refuse an empty list)."""
        payload: dict[str, Any] = {
            "model": self._model,
            "messages": OpenAIToolWire.messages(messages),
            "temperature": self._temperature if temperature is None else temperature,
        }
        if max_tokens is not None:
            payload["max_tokens"] = max_tokens
        if tools:
            payload["tools"] = OpenAIToolWire.tools(tools)
        return payload

    @staticmethod
    def _close(lines: object) -> None:
        close = getattr(lines, "close", None)
        if callable(close):
            close()

    def list_models(self) -> list[ListedModel]:
        """The models this endpoint serves: ``GET <base_url>/models``, with the api key.

        What lets a user pick a model instead of typing one. Asks the endpoint rather than a
        curated list because a self-hosted server's ids belong to its operator.

        Raises:
            ProviderError: unreachable, refused, or not a model list — with the reason.
        """
        resp = self._http.get_json(
            f"{require_base_url(self._base_url)}/models", headers=self._headers()
        )
        return ListedModel.from_listing(resp)

    def context_window(self, model: str = "") -> ContextWindow:
        """The window the server says it serves ``model`` with, else the published one.

        Read once per process per server and model (:class:`ServedWindow`: the listing's
        omnia-infer, vLLM or OpenRouter fields, else llama.cpp's ``/props``); never raises.
        """
        model = model or self._model
        if not self._base_url:
            return ContextWindow.published(model)
        served = ServedWindow(self._http, self._base_url, self._headers())
        window = self.windows.get(
            ("openai_compatible", self._base_url, model), lambda: served.read(model)
        )
        return window if window.known else ContextWindow.published(model)

    def fetch_credit(self) -> Optional[dict]:
        """Return OpenRouter credit ``{total, used, remaining}``, else None (best-effort).

        Only meaningful for an OpenRouter endpoint: GET ``<base_url>/credits`` with the api
        key and parse OpenRouter's ``data.total_credits`` / ``data.total_usage``. Returns None
        for a non-OpenRouter base URL or on any error (never raises) — the Account dialog
        treats a missing credit line as "unknown".
        """
        if "openrouter" not in self._base_url:
            return None
        try:
            resp = self._http.get_json(
                f"{self._base_url}/credits", headers=self._headers()
            )
            data = resp.get("data", {})
            total = float(data["total_credits"])
            used = float(data["total_usage"])
        except (ProviderError, KeyError, TypeError, ValueError):
            return None
        return {"total": total, "used": used, "remaining": total - used}

    def generate_image(self, prompt: str, *, size: str = "1024x1024") -> bytes:
        data, _usage = self.generate_image_with_usage(prompt, size=size)
        return data

    def generate_image_with_usage(
        self, prompt: str, *, size: str = "1024x1024"
    ) -> tuple[bytes, Optional[dict[str, int]]]:
        payload = {
            "model": self._image_model,
            "prompt": prompt,
            "size": size,
            "response_format": "b64_json",
        }
        resp = self._http.post_json(
            f"{require_base_url(self._base_url)}/images/generations",
            payload,
            headers=self._headers(),
        )
        # The images endpoint reports no token usage; return None (and clear last_usage) so the
        # image call is never attributed a stale text-call usage from shared state.
        self.last_usage = None
        try:
            return base64.b64decode(resp["data"][0]["b64_json"]), None
        except (KeyError, IndexError, TypeError, ValueError) as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Unexpected image response shape: {resp}"
            ) from exc
