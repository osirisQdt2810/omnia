"""How an image rule's prompt reaches the image model: as written, or through the text model.

Pure: no ``aqt``/``anki`` imports. An image model such as sdxl-turbo reads its prompt through
CLIP, which keeps the first 77 tokens and drops the rest. A rule whose prompt is a META-prompt
("You are an expert visual prompt designer… using {{Word}}") therefore paints its own
instructions, not the word. :class:`ImagePromptMode` names the two ways a rule can mean its
prompt; :class:`VisualPromptWriter` is the first stage of the ``llm`` chain, turning the rendered
prompt into a short, concrete scene the image model can actually read.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar

from omnia.plugins.intelligence.smart_notes.engine.rules import prompt_parts_for

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule


class ImagePromptMode:
    """The values of an image row's ``prompt_mode`` option."""

    #: The prompt goes to the text model first; its reply is what the image model paints.
    LLM: ClassVar[str] = "llm"
    #: The prompt goes to the image model word for word (a literal sdxl prompt).
    DIRECT: ClassVar[str] = "direct"

    @classmethod
    def uses_llm(cls, value: str) -> bool:
        """Whether ``value`` asks for the two-stage chain; unset or unknown means ``direct``."""
        return value == cls.LLM


class VisualPromptWriter:
    """Writes the visual prompt an image rule's image model paints (stage one of ``llm``)."""

    #: The rules every reply follows, whatever the row's own prompt says: CLIP reads ~77
    #: tokens, so a short scene with the subject first is what survives.
    SYSTEM: ClassVar[str] = (
        "You write prompts for a text-to-image model that reads only the first 77 tokens. "
        "Follow the user's instructions and reply with ONE image prompt: about 40 words of "
        "plain English, at most 60, the main subject first, then the action, the setting and "
        "the style. Concrete, visible things only; no text, letters or captions in the image. "
        "Output only the prompt: no quotes, no labels, no explanation."
    )

    def __init__(self, providers: ProviderHub) -> None:
        self._providers = providers

    def write(self, rule: SmartNotesFieldRule, fields: dict[str, str]) -> str:
        """Ask the text model for the visual prompt of ``rule`` rendered with ``fields``.

        The text model is the rule's provider with its text model, else Smart Notes' text
        choice: a row's ``model`` is its IMAGE model, so it is never sent here. The call goes
        through ``generate_cached_text`` like a text rule's, so the template's head is offered
        as a cacheable prefix and the usage is recorded under the text model.

        Raises:
            ProviderError: On bad config or a provider/network failure.
        """
        llm = self._providers.llm(provider=rule.provider)
        text, _usage = llm.generate_cached_text(
            prompt_parts_for(rule, fields), system=self.SYSTEM
        )
        return self.clean(text)

    @staticmethod
    def clean(text: str) -> str:
        """The reply as one line, without the quotes or label a model sometimes adds."""
        line = " ".join(text.split())
        if line.lower().startswith("prompt:"):
            line = line[len("prompt:") :].strip()
        return line.strip("\"'` ")
