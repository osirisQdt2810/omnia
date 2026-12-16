"""An image rule's ``prompt_mode``: ``llm`` chains the text model into the image model.

A META-prompt sent word for word to an image model such as sdxl-turbo is cut by CLIP at 77
tokens, so ``llm`` asks the text model for a short visual prompt first; ``direct`` (and unset)
keeps today's behaviour, sending the rendered prompt to the image model as written.
"""

from __future__ import annotations

from omnia.plugins.intelligence.smart_notes.config import (
    SmartNotesFieldConfig,
    SmartNotesFieldRule,
)
from omnia.plugins.intelligence.smart_notes.engine import GenerationService
from omnia.plugins.intelligence.smart_notes.engine.models import (
    ImagePromptMode,
    VisualPromptWriter,
)
from omnia.plugins.intelligence.smart_notes.engine.rules import compile_field_rule
from tests.conftest import FakeLLMProvider

_META = "You are an expert visual prompt designer. Describe {{Word}}: {{Definition}}."
_FIELDS = {"Word": "harvest", "Definition": "gathering crops"}


class _RecordingLLM(FakeLLMProvider):
    """Records every text and image call, in order, on a shared log."""

    def __init__(self, log: list, reply: str) -> None:
        super().__init__(text=reply)
        self.log = log

    def generate_cached_text(
        self, parts, *, system=None, temperature=None, max_tokens=None
    ):
        self.log.append(("text", parts.joined(), system))
        return self._text, {"input_tokens": 1, "output_tokens": 1}

    def generate_image(self, prompt, *, size="1024x1024"):
        self.log.append(("image", prompt))
        return b"PNG"


class _Hub:
    """A ProviderHub stand-in recording which model kind each call was built for."""

    def __init__(self, reply: str = "A farmer cutting golden wheat at sunset") -> None:
        self.log: list = []
        self.built: list = []
        self._llm = _RecordingLLM(self.log, reply)

    def llm(self, *, model="", image_model=None, provider="", mode=""):
        self.built.append(("text", provider, model))
        return self._llm

    def image_llm(self, *, provider="", model="", mode=""):
        self.built.append(("image", provider, model))
        return self._llm


def _rule(**kwargs) -> SmartNotesFieldRule:
    return SmartNotesFieldRule(
        kind="image", prompt=_META, target_field="Image", **kwargs
    )


class TestTheLlmMode:
    def test_asks_the_text_model_then_draws_its_reply(self):
        hub = _Hub()

        result = GenerationService(hub).generate(_rule(prompt_mode="llm"), _FIELDS)

        assert result.data == b"PNG"
        rendered = "You are an expert visual prompt designer. Describe harvest: gathering crops."
        assert hub.log == [
            ("text", rendered, VisualPromptWriter.SYSTEM),
            ("image", "A farmer cutting golden wheat at sunset"),
        ]

    def test_the_text_step_never_gets_the_rows_image_model(self):
        hub = _Hub()

        GenerationService(hub).generate(
            _rule(prompt_mode="llm", provider="custom:box", model="sdxl-turbo"), _FIELDS
        )

        assert hub.built == [
            (
                "text",
                "custom:box",
                "",
            ),  # the provider's text model, usage counted there
            ("image", "custom:box", "sdxl-turbo"),
        ]

    def test_the_reply_is_cleaned_to_one_unquoted_line(self):
        hub = _Hub(reply='Prompt: "A red apple\n on a table"')

        GenerationService(hub).generate(_rule(prompt_mode="llm"), _FIELDS)

        assert hub.log[-1] == ("image", "A red apple on a table")


class TestTheDirectMode:
    def test_sends_the_rendered_prompt_word_for_word(self):
        for mode in ("direct", "", "unknown"):
            hub = _Hub()

            GenerationService(hub).generate(_rule(prompt_mode=mode), _FIELDS)

            assert hub.log == [
                (
                    "image",
                    "You are an expert visual prompt designer. Describe harvest: "
                    "gathering crops.",
                )
            ]
            assert [kind for kind, *_ in hub.built] == ["image"]


class TestTheRowOption:
    def test_is_pruned_while_unset_and_compiled_when_set(self):
        assert "prompt_mode" not in SmartNotesFieldConfig(field="Image").dict()

        row = SmartNotesFieldConfig(field="Image", type="image", prompt_mode="llm")

        assert row.dict()["prompt_mode"] == "llm"
        assert compile_field_rule(row, "Word").prompt_mode == ImagePromptMode.LLM

    def test_uses_llm_only_for_llm(self):
        assert ImagePromptMode.uses_llm("llm")
        assert not ImagePromptMode.uses_llm("direct")
        assert not ImagePromptMode.uses_llm("")
