"""Chat with tools on Gemini's wire (function calling): contents and tools out, a turn back.

Gemini's ``generateContent`` (AI Studio and Vertex alike, ADR-070):

* the rules go in ``systemInstruction``; the conversation in ``contents``, each
  ``{"role": "user" | "model", "parts": [...]}``;
* a tool is a ``functionDeclarations`` entry whose ``parameters`` is an OpenAPI-style schema
  (types in capitals: ``OBJECT``, ``STRING``), a subset of JSON Schema (:meth:`GeminiToolWire.schema`);
* the model's calls are ``{"functionCall": {"name", "args"}}`` parts of its turn, each perhaps
  with a ``thoughtSignature`` that must be sent back with the call (Gemini 3 refuses a
  follow-up without it), kept in :attr:`ToolCall.meta`;
* results go back as ``{"functionResponse": {"name", "response": {...}}}`` parts of ONE user
  turn (the results of several calls made at once share it).

Pure: stdlib only.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from typing import Any, Optional

from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.llm.chat import (
    ChatMessage,
    ChatTurn,
    ToolCall,
    ToolSpec,
)
from omnia.core.language.i18n import Text

#: The JSON Schema keys Gemini's ``Schema`` reads; anything else is left out.
_SCHEMA_KEYS = frozenset(
    {"type", "description", "enum", "properties", "required", "items", "nullable"}
)
#: The key a call's thought signature travels under, on its part.
SIGNATURE = "thoughtSignature"


class GeminiToolWire:
    """Writes a chat with tools as a ``generateContent`` request, and reads the answer back."""

    @classmethod
    def contents(
        cls, messages: Sequence[ChatMessage]
    ) -> tuple[str, list[dict[str, Any]]]:
        """``(system instruction, contents)`` for ``messages``."""
        system = "\n\n".join(m.content for m in messages if m.role == "system")
        contents: list[dict[str, Any]] = []
        for message in messages:
            if message.role == "system":
                continue
            if message.role == "tool":
                part = {
                    "functionResponse": {
                        "name": message.name,
                        "response": {"content": message.content},
                    }
                }
                if contents and cls._is_responses(contents[-1]):
                    contents[-1]["parts"].append(part)
                else:
                    contents.append({"role": "user", "parts": [part]})
                continue
            if message.role == "assistant":
                parts: list[dict[str, Any]] = []
                if message.content:
                    parts.append({"text": message.content})
                parts += [cls._call_part(call) for call in message.tool_calls]
                contents.append({"role": "model", "parts": parts or [{"text": ""}]})
                continue
            contents.append({"role": "user", "parts": [{"text": message.content}]})
        return system, contents

    @classmethod
    def tools(cls, tools: Sequence[ToolSpec]) -> list[dict[str, Any]]:
        """``tools`` as the request's ``tools`` (one ``functionDeclarations`` list)."""
        return [
            {
                "functionDeclarations": [
                    {
                        "name": spec.name,
                        "description": spec.description,
                        "parameters": cls.schema(spec.parameters),
                    }
                    for spec in tools
                ]
            }
        ]

    @classmethod
    def schema(cls, schema: Mapping[str, Any]) -> dict[str, Any]:
        """A JSON Schema as Gemini's ``Schema``: types in capitals, unknown keys left out."""
        out: dict[str, Any] = {}
        for key, value in schema.items():
            if key not in _SCHEMA_KEYS:
                continue
            if key == "type" and isinstance(value, str):
                out[key] = value.upper()
            elif key == "properties" and isinstance(value, Mapping):
                out[key] = {
                    name: cls.schema(sub) if isinstance(sub, Mapping) else sub
                    for name, sub in value.items()
                }
            elif key == "items" and isinstance(value, Mapping):
                out[key] = cls.schema(value)
            else:
                out[key] = value
        return out

    @staticmethod
    def turn(resp: Any, usage: Optional[dict[str, int]]) -> ChatTurn:
        """The turn a ``generateContent`` answer holds: its text parts, its function calls.

        Raises:
            ProviderError: The answer has no candidate, or its candidate holds no parts at
                all — a reasoning model (2.5/3.x) can spend the whole token budget on internal
                thoughts and return neither text nor a call. Silently turning that into an
                empty ``ChatTurn`` would reach the learner as a blank reply with nothing in
                the log; ``gemini.py``'s ``_parse_response`` raises the same way on the
                text-only path.
        """
        try:
            candidate = resp["candidates"][0]
        except (KeyError, IndexError, TypeError) as exc:
            raise ProviderError(  # i18n: keep (the service's own reply, for the log)
                f"Unexpected Gemini response shape: {str(resp)[:500]}"
            ) from exc
        content = candidate.get("content") if isinstance(candidate, dict) else None
        parts = content.get("parts") if isinstance(content, dict) else None
        if not parts:
            reason = (
                candidate.get("finishReason", "") if isinstance(candidate, dict) else ""
            )
            raise ProviderError(
                Text(
                    "Gemini returned no text (finishReason={reason}); raise max_tokens if it "
                    "was truncated before producing output",
                    "Gemini không trả về chữ nào (finishReason={reason}); hãy tăng max_tokens "
                    "nếu nó bị cắt trước khi kịp trả lời",
                ).format(reason=repr(reason))
            )
        texts: list[str] = []
        calls: list[ToolCall] = []
        for index, part in enumerate(parts):
            if not isinstance(part, dict) or part.get("thought"):
                continue
            call = part.get("functionCall")
            if isinstance(call, dict) and call.get("name"):
                meta = {SIGNATURE: part[SIGNATURE]} if part.get(SIGNATURE) else {}
                calls.append(
                    ToolCall.parse(
                        str(call.get("id") or f"call_{index}"),
                        str(call["name"]),
                        call.get("args") or {},
                        meta,
                    )
                )
            elif isinstance(part.get("text"), str):
                texts.append(part["text"])
        return ChatTurn(text="".join(texts), tool_calls=tuple(calls), usage=usage)

    @staticmethod
    def _call_part(call: ToolCall) -> dict[str, Any]:
        part: dict[str, Any] = {
            "functionCall": {"name": call.name, "args": dict(call.arguments)}
        }
        if call.meta.get(SIGNATURE):
            part[SIGNATURE] = call.meta[SIGNATURE]
        return part

    @staticmethod
    def _is_responses(content: Mapping[str, Any]) -> bool:
        """Whether ``content`` is a user turn of function results (the next result joins it)."""
        parts = content.get("parts") or []
        return content.get("role") == "user" and all(
            isinstance(p, dict) and "functionResponse" in p for p in parts
        )
