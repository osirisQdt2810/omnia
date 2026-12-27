"""Per-kind generation strategies for smart-notes field rules.

Each generation kind (text / image / tts) is one :class:`Generator` strategy, so the engine
dispatches on a rule's ``kind`` polymorphically instead of branching. Every generator is
constructed with the injected :class:`~omnia.core.intelligence.providers.ProviderHub` (DIP), so the whole
engine unit-tests against a fake hub. Pure logic — no Anki imports at module top level.
"""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import TYPE_CHECKING, Optional

from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.intelligence.providers.tts.speed import NORMAL
from omnia.plugins.intelligence.smart_notes.config import AUDIO_SPLIT_ITEMS
from omnia.plugins.intelligence.smart_notes.engine.markdown import (
    answer_to_html,
)
from omnia.plugins.intelligence.smart_notes.engine.models import (
    ImagePromptMode,
    ReplyCheck,
    VisualPromptWriter,
)
from omnia.plugins.intelligence.smart_notes.engine.rules import (
    prompt_for,
    prompt_parts_for,
    tts_items,
    tts_text,
)
from omnia.plugins.intelligence.smart_notes.engine.voice.language import (
    LanguageDetector,
)
from omnia.plugins.intelligence.smart_notes.engine.voice.spoken_text import SpokenText

if TYPE_CHECKING:
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.core.intelligence.providers.tts import TTSProvider
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule


@dataclass
class GenerationResult:
    """The output of one generation rule."""

    kind: str  # text | image | tts
    text: Optional[str] = None
    data: Optional[bytes] = None
    ext: str = ""
    # A tts row that speaks one clip per item: every clip, in order (``data`` is the first).
    clips: tuple[bytes, ...] = ()
    # Which tool produced this, stamped by the pipeline on the winning attempt (a generator
    # itself never sets it). Provenance only — nothing about the CONTENT depends on it — but it
    # is what lets the batch summary count the fields a chain had to fall back on, so a
    # deterministic first tool that quietly stops matching is visible instead of just expensive.
    tool: str = ""


class Generator(ABC):
    """Produces the content for one generation rule against the configured providers."""

    @abstractmethod
    def generate(
        self, rule: SmartNotesFieldRule, fields: dict[str, str]
    ) -> GenerationResult:
        """Produce the content for ``rule`` from a note's ``fields``.

        Raises:
            ProviderError: On bad config or a provider/network failure.
        """


class TextGenerator(Generator):
    """Generates Markdown→HTML text from the rule's interpolated prompt.

    A reply that is the model's own thinking is asked for once more; a second one is an error, so
    the field stays as it was and the note says why.
    """

    def __init__(self, providers: ProviderHub) -> None:
        self._providers = providers
        self._check = ReplyCheck()

    def generate(
        self, rule: SmartNotesFieldRule, fields: dict[str, str]
    ) -> GenerationResult:
        llm = self._providers.llm(model=rule.model, provider=rule.provider)
        # generate_cached_text, not generate_text: every note of a note type shares this rule's
        # template, so the instructions ahead of the first {{ref}} are the same bytes on every
        # call and are worth offering a provider as a cacheable prefix. A provider that cannot
        # cache concatenates the two parts and sends the identical request.
        parts = prompt_parts_for(rule, fields)
        text, _usage = llm.generate_cached_text(parts)
        if self._check.is_thinking(text):
            text, _usage = llm.generate_cached_text(parts)
            if self._check.is_thinking(text):
                raise self._check.refused()
        return GenerationResult("text", text=answer_to_html(text))


class ImageGenerator(Generator):
    """Generates a PNG image from the rule's prompt.

    A rule whose ``prompt_mode`` is ``llm`` is a two-stage chain: the rendered prompt goes to
    the text model (:class:`VisualPromptWriter`), and its reply is what the image model paints.
    Otherwise (``direct``, or unset) the rendered prompt is the image prompt itself.
    """

    def __init__(self, providers: ProviderHub) -> None:
        self._providers = providers
        self._writer = VisualPromptWriter(providers)

    def generate(
        self, rule: SmartNotesFieldRule, fields: dict[str, str]
    ) -> GenerationResult:
        if ImagePromptMode.uses_llm(rule.prompt_mode):
            prompt = self._writer.write(rule, fields)
        else:
            prompt = prompt_for(rule, fields)
        # An image rule's model IS the image model; an unpinned rule follows Smart Notes' own
        # image choice, never its text one (ADR-034).
        llm = self._providers.image_llm(provider=rule.provider, model=rule.model)
        data = llm.generate_image(prompt)
        return GenerationResult("image", data=data, ext="png")


@dataclass(frozen=True)
class ResolvedVoice:
    """One rule's concrete TTS provider + voice + language, ready to speak with.

    Resolving a voice is a decision (a pinned voice; for a field that names neither a provider
    nor a voice, Smart Notes' Sound choice; or the Auto-detect map keyed by the detected
    language) that every synthesis of that rule must make the SAME way. It became
    a value object once a second caller appeared: ``cloze_audio`` synthesizes a sentence in
    several pieces and must splice them, which only works if every piece came from one provider
    at one voice — so it needs to resolve ONCE and reuse, not re-decide per call.
    """

    provider: TTSProvider
    lang: Optional[str]
    voice: Optional[str]
    #: Pace multiplier, ``1.0`` being the voice's natural one. Resolved ONCE with the voice and
    #: for the same reason: ``cloze_audio`` splices several syntheses of one field together, and
    #: pieces spoken at different speeds do not sound like one sentence.
    speed: float = NORMAL

    @classmethod
    def for_rule(
        cls,
        providers: ProviderHub,
        detector: LanguageDetector,
        rule: SmartNotesFieldRule,
        text: str,
    ) -> ResolvedVoice:
        """Resolve the voice ``rule`` should be spoken with.

        A pinned voice speaks on the rule's provider (and its model, when the rule names one).
        A field whose voice is Auto-detect (:data:`~omnia.core.intelligence.providers.presets.
        AUTO_VOICES`) speaks each text in the voice its language is mapped to. A field left on
        "(inherit)" with no voice follows Smart Notes' Sound choice
        (``ProviderHub.sound_choice``): one provider (Omnia's default when blank), its model
        and its voice (Provider → Model → Voice; no voice: the model's own), that voice being
        Auto-detect too. A field that names a provider but no voice is Auto-detect, as it always
        was.

        Args:
            providers: The hub that builds the configured providers.
            detector: The best-effort language detector (used only on the Auto-detect branch).
            rule: The rule being generated (its ``voice``/``provider``/``language``/``speed``
                overrides).
            text: The text whose language is detected when the rule pins no voice. Nothing is
                synthesized here, so a caller that must not leak part of its text (audio cloze)
                may pass a redacted sample.

        Returns:
            The resolved provider/voice/language.

        Raises:
            ProviderError: When Auto-detect has no voice mapped for the detected language — with
                the detector's own reason attached when detection is what failed.
        """
        # The field's own rate, or the central one when it pins none. Zero is how a field says
        # "not set" (see SmartNotesFieldConfig.speed), so `or` is the whole resolution.
        speed = rule.speed or providers.tts_speed()
        auto = rule.voice == AUTO_VOICES
        if rule.voice and not auto:
            # A pinned voice fixes the language; synthesize on the rule's provider directly.
            return cls(
                providers.tts(
                    provider=rule.provider, voice=rule.voice, model=rule.model
                ),
                None,
                rule.voice,
                speed,
            )
        if not rule.provider and not auto:
            choice = providers.sound_choice()
            if not choice.auto_voice:
                voice = choice.voice or None
                return cls(
                    providers.tts(
                        provider=choice.provider, model=choice.model, mode=choice.mode
                    ),
                    # A chosen voice fixes the language, as a pinned one does; without one
                    # the model's own voice speaks, in the field's Language when it says one.
                    None if voice else rule.language or None,
                    voice,
                    speed,
                )
        # Auto-detect: find the language, then the global map's (provider, voice) for it.
        # An explicit Language IS the answer, so detecting one would be a paid LLM round trip
        # per note per tts field whose result the next line throws away. Only ask when the rule
        # has not already said.
        if rule.language:
            lang, reason = rule.language, ""
        else:
            guess = detector.detect(providers, text)
            lang, reason = guess.code, guess.reason
        # The reason travels with the failure: without it "no language" reaches the user as
        # advice to configure a provider they already configured, and the model's own complaint
        # — the thing that says what to change — is nowhere.
        picked_provider, voice = providers.resolve_auto_voice(lang or "", reason=reason)
        # An empty voice (a language-only provider, e.g. google_translate) → None so the
        # provider uses the language directly rather than an empty voice id.
        return cls(
            providers.tts(provider=picked_provider, voice=voice),
            lang,
            voice or None,
            speed,
        )

    @property
    def audio_ext(self) -> str:
        """The container/extension of the bytes :meth:`synthesize` returns (``wav``/``mp3``)."""
        return self.provider.audio_ext

    def synthesize(self, text: str) -> bytes:
        """Speak ``text`` with this resolved provider/voice/language/pace, short forms in full."""
        return self.provider.synthesize(
            SpokenText.for_voice(text, self.lang, self.voice),
            lang=self.lang,
            voice=self.voice,
            speed=self.speed,
        )


class TTSGenerator(Generator):
    """Synthesizes audio from the rule's spoken text, resolving the voice two ways.

    The spoken text is the interpolated prompt (or the interpolated source field when no
    prompt is given); :class:`ResolvedVoice` owns the pinned-voice vs Auto-detect decision.
    A row set to one clip per item (``audio_split``) speaks each ``||`` item on its own, in
    one voice resolved once for the whole text.
    """

    def __init__(self, providers: ProviderHub, detector: LanguageDetector) -> None:
        self._providers = providers
        self._detector = detector

    def generate(
        self, rule: SmartNotesFieldRule, fields: dict[str, str]
    ) -> GenerationResult:
        text = tts_text(rule, fields)
        resolved = ResolvedVoice.for_rule(self._providers, self._detector, rule, text)
        if getattr(rule, "audio_split", "") == AUDIO_SPLIT_ITEMS:
            clips = tuple(resolved.synthesize(item) for item in tts_items(text))
            return GenerationResult(
                "tts",
                data=clips[0] if clips else b"",
                ext=resolved.audio_ext,
                clips=clips,
            )
        return GenerationResult(
            "tts", data=resolved.synthesize(text), ext=resolved.audio_ext
        )
