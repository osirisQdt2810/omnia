"""Random voice (<Language>): one of a provider's voices, picked stably per note.

A sound field's ``voice`` already holds three kinds of value: ``""`` (Auto-detect through
``[tts.auto_voices]`` on a field naming a provider; Smart Notes' Sound choice on one left on
"(inherit)"), ``AUTO_VOICES`` (Auto-detect, on any field) and a bare voice id (pinned). This
module owns the fourth,
``"random:<lang>"`` — ``<lang>`` an ISO 639-1 code — which means "speak each note with one of
the row provider's curated ``<lang>`` voices". The value lives in the EXISTING ``voice`` key
on purpose (ADR-010): a new key would be dropped by an older dialog that rebuilds the row, and
the row would have two controls that can disagree. An older build that meets the value treats
it as a pinned id, so that one field fails loudly while its siblings generate; it is never
rewritten on load.

The choice is turned into an ordinary pinned voice ONCE, at the very start of
:meth:`~omnia.plugins.intelligence.smart_notes.engine.tools.pipeline.GenerationPipeline.run`, by
:class:`RandomVoiceResolver`. Everything below the pipeline (the ``ai`` tool's
:class:`~omnia.plugins.intelligence.smart_notes.engine.generators.ResolvedVoice`, ``cloze_audio``'s splice,
a user tool reading ``request.rule.voice``) therefore sees a concrete voice id and needs no
change, and every path that generates — batch, editor, review, clipper, Preview — agrees.

Why the pick is seeded by the note's WORD and the target field rather than the note id: the
clipper and the editor's Add dialog generate before a note has an id, as does Preview, so an id
seed would give every one of those the same voice and then a different one once the note was
saved. The base field's value is known on every path.
Consequences worth knowing: editing the base word may change the voice at the next
regeneration; two random fields on one card pick independently (the field name is in the
seed); and a note whose base field is empty always gets the same voice (the seed is constant).

The pick is rendezvous (highest-random-weight) hashing over sha256, never :func:`hash` (which
is salted per process): the same note picks the same voice on every device and every run, and
adding a voice to the seed moves only the notes that the NEW voice wins, removing one moves
only the notes it had.

A cloud provider's candidates come only from
:func:`~omnia.core.intelligence.providers.tts.voices_for` — the curated seed (ADR-014), never a
Refresh result, so a pick cannot depend on whether a device refreshed.

An endpoint of the learner's own (``custom:<label>``) has no curated seed: only its server knows
its voices. So the value itself remembers the voices it was offered with,
``"random:<lang>:<id>|<id>|…"``, and the pick is made among exactly those. It syncs with the row,
so every device picks alike, and generating asks the server for no list. What follows from it:

* a server that cannot be reached fails the field, as it does for a pinned voice, and the note
  gets the same voice once it is back;
* a voice the server no longer has fails the notes that land on it and no other: replacing it
  silently would give a note one voice today and another tomorrow. The picker offers the
  server's voices of now as a new choice beside the saved one; taking it moves those notes only,
  and the ones a new voice wins;
* a build from before this form reads it as a random choice that names no language: the field
  speaks through Auto-detect there, and the value stays as it is.

Pure logic — no ``aqt``/``anki`` imports.
"""

from __future__ import annotations

import hashlib
import logging
import re
import threading
import unicodedata
from collections.abc import Callable, Iterable, Mapping, Sequence
from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, ClassVar

from omnia.core.components.config.models import custom_provider_label
from omnia.core.intelligence.providers.presets import AUTO_VOICES
from omnia.core.intelligence.providers.tts import LANGUAGES, TTSVoice, voices_for
from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.text import strip_markup

if TYPE_CHECKING:
    from omnia.plugins.intelligence.smart_notes.config import SmartNotesFieldRule

#: Where a provider's candidate voices come from (injectable so tests need no real seed).
VoiceSource = Callable[[str], Sequence[TTSVoice]]

# Separates the parts of a seed/score input, so ("ab", "c") and ("a", "bc") never collide.
_SEP = "\x1f"


@dataclass(frozen=True)
class RandomVoice:
    """A parsed ``"random:<lang>"`` voice value: which language's curated voices to pick from.

    ``lang`` is ``""`` when the stored value is malformed (``"random:"``, ``"random:vi-VN"``):
    still recognised as a random choice, so it is never sent to a provider as a voice id, but
    it names no language to pick from. ``ids`` are the voices the choice remembers (an endpoint's,
    see the module docstring); empty for a provider with curated voices.
    """

    lang: str
    ids: tuple[str, ...] = ()
    PREFIX: ClassVar[str] = "random:"
    #: Between two remembered voice ids.
    ID_SEP: ClassVar[str] = "|"
    #: A language is only OFFERED with at least this many candidates — a "random" pick from
    #: one voice is a pinned voice with extra steps. A stored value that resolves to a single
    #: candidate still works (it uses that voice).
    MIN_OFFERED: ClassVar[int] = 2
    _LANG_RE: ClassVar[re.Pattern[str]] = re.compile(r"[a-z]{2,3}")

    @classmethod
    def parse(cls, voice: str) -> RandomVoice | None:
        """Read a stored ``voice`` value, or None when it is not a random choice.

        The prefix is case-sensitive (the picker always writes it lower-case, and a voice id
        could in principle start with anything else); the language after it is stripped and
        lower-cased, and must be two or three ASCII letters. What follows a second colon is the
        voices it remembers.
        """
        if not voice.startswith(cls.PREFIX):
            return None
        lang, _, ids = voice[len(cls.PREFIX) :].partition(":")
        lang = lang.strip().lower()
        if not cls._LANG_RE.fullmatch(lang):
            return cls("")
        return cls(lang, tuple(i for i in ids.split(cls.ID_SEP) if i))

    def remembering(self, voices: Iterable[TTSVoice]) -> RandomVoice:
        """This choice, made among this language's ``voices`` of today from now on.

        A voice whose id holds the separator is left out: it could not be read back.
        """
        ids = (v.voice for v in self.candidates(voices) if self.ID_SEP not in v.voice)
        return replace(self, ids=tuple(ids))

    @property
    def value(self) -> str:
        """The stored form, ``"random:<lang>"``, then ``":<id>|<id>"`` when it remembers voices."""
        ids = self.ID_SEP.join(self.ids)
        return f"{self.PREFIX}{self.lang}:{ids}" if ids else f"{self.PREFIX}{self.lang}"

    def candidates(self, voices: Iterable[TTSVoice]) -> list[TTSVoice]:
        """The voices of this language, one per id, sorted by id; the remembered ones, whatever
        ``voices`` says, when the choice names them.

        Sorted so the result never depends on the seed list's order; deduplicated so a voice
        listed twice cannot double its share of the notes.
        """
        if not self.lang:
            return []
        if self.ids:
            voices = [TTSVoice("", i, "", i, "", "", self.lang) for i in self.ids]
        by_id = {v.voice: v for v in voices if v.lang_code == self.lang and v.voice}
        return [by_id[voice_id] for voice_id in sorted(by_id)]

    def pick(self, voices: Iterable[TTSVoice], seed: str) -> TTSVoice | None:
        """The candidate ``seed`` lands on (rendezvous hashing), or None with no candidate.

        Each candidate scores ``sha256(seed + id)``; the highest wins, the id breaking a
        (practically impossible) tie so the result is total.
        """
        candidates = self.candidates(voices)
        if not candidates:
            return None
        return max(candidates, key=lambda c: (self._score(seed, c.voice), c.voice))

    @staticmethod
    def _score(seed: str, voice_id: str) -> int:
        digest = hashlib.sha256(f"{seed}{_SEP}{voice_id}".encode()).digest()
        return int.from_bytes(digest[:8], "big")


class RandomVoiceResolver:
    """Turns a rule's ``"random:<lang>"`` voice into a concrete pinned voice for one note.

    Stateless apart from the set of (provider, language) problems already warned about, which
    keeps a misconfigured field from logging the same WARNING once per note of a long batch.
    The set is guarded by a lock because a batch generates notes on several worker threads.
    """

    def __init__(
        self, logger: logging.Logger, voices: VoiceSource = voices_for
    ) -> None:
        self._logger = logger
        self._voices = voices
        self._warned: set[tuple[str, str]] = set()
        self._lock = threading.Lock()

    def resolve(
        self,
        rule: SmartNotesFieldRule,
        fields: Mapping[str, str],
        note_id: int = 0,
    ) -> SmartNotesFieldRule:
        """Return ``rule`` with a random voice replaced by the one this note gets.

        A rule that is not a sound field, or whose voice is not a random choice, is returned
        unchanged (the SAME object). A random choice that cannot be honoured — malformed, no
        provider pinned, or a provider with no voice for the language — degrades to Auto-detect
        with the language set, so the field still speaks through ``[tts.auto_voices]`` without
        a paid language detection. It is never passed on to a provider as a voice id.

        Args:
            rule: The compiled rule about to be generated.
            fields: The note's working field map (the seed reads the base field).
            note_id: For the DEBUG line only — the pick never depends on it.
        """
        if rule.kind != "tts":
            return rule
        choice = RandomVoice.parse(rule.voice)
        if choice is None:
            return rule
        if not choice.lang:
            reason = f"voice {rule.voice!r} names no language"
            return self._fallback(rule, choice, (rule.provider, rule.voice), reason)
        if not rule.provider:
            reason = f"{choice.value!r} needs a TTS provider pinned on the field"
            return self._fallback(rule, choice, ("", choice.lang), reason)
        picked = choice.pick(self._voices(rule.provider), self.seed(rule, fields))
        if picked is None:
            reason = f"{rule.provider} has no curated {choice.lang!r} voice"
            return self._fallback(rule, choice, (rule.provider, choice.lang), reason)
        self._logger.debug(
            "smart_notes: %s picked %s for field %r on note %s",
            choice.value,
            picked.voice,
            rule.target_field,
            note_id,
        )
        pinned: SmartNotesFieldRule = rule.copy(update={"voice": picked.voice})
        return pinned

    @staticmethod
    def seed(rule: SmartNotesFieldRule, fields: Mapping[str, str]) -> str:
        """The note's normalised base word plus the target field name.

        Normalised (markup stripped, NFC, whitespace collapsed, case-folded) so ``"<b>Run</b>&nbsp;"``
        typed in the editor and ``"run"`` from the clipper land on the same voice. A missing or
        empty base field gives a constant seed for that field.
        """
        raw = fields.get(rule.base_field, "") if rule.base_field else ""
        # NFC before anything else: the Add dialog's ✨ and a clipper read the word BEFORE Anki
        # NFC-normalises it on save, and a decomposed Vietnamese keyboard ("Unicode tổ hợp")
        # would otherwise give a note one voice before saving and another after.
        text = unicodedata.normalize("NFC", strip_markup(raw, keep_line_breaks=False))
        word = " ".join(text.split()).casefold()
        return f"{word}{_SEP}{rule.target_field}"

    def _fallback(
        self,
        rule: SmartNotesFieldRule,
        choice: RandomVoice,
        key: tuple[str, str],
        reason: str,
    ) -> SmartNotesFieldRule:
        """Auto-detect with the choice's language (or the rule's own, when it names none)."""
        self._warn_once(key, reason)
        # AUTO_VOICES, not "": on a field left on "(inherit)" a blank voice is Smart Notes'
        # Sound choice, which may be one voice rather than Auto-detect.
        update = {"voice": AUTO_VOICES, "language": choice.lang or rule.language}
        auto_detect: SmartNotesFieldRule = rule.copy(update=update)
        return auto_detect

    def _warn_once(self, key: tuple[str, str], reason: str) -> None:
        with self._lock:
            if key in self._warned:
                return
            self._warned.add(key)
        self._logger.warning(
            "smart_notes: random voice falls back to Auto-detect: %s", reason
        )


def random_voice_catalog(
    providers: Iterable[str],
    voices: VoiceSource = voices_for,
    fetched: Mapping[str, Sequence[TTSVoice]] | None = None,
) -> dict[str, list[dict[str, object]]]:
    """The "Random voice (<Language>)" options each provider offers, for the field picker.

    Shape: ``{provider: [{"value": "random:vi", "lang": "vi", "label": "Random voice
    (Vietnamese)", "model": "", "voices": ["HoaiMy · Female", "NamMinh · Male"]}, ...]}``, each
    list sorted by label. Only languages with at least :attr:`RandomVoice.MIN_OFFERED` candidates
    are offered, and a provider offering none is left out. ``voices`` lists the candidates so the
    picker can say who might speak.

    Args:
        providers: The providers with curated voices.
        voices: Where those voices come from.
        fetched: The voices servers answered last, by provider. Only the learner's own endpoints
            are read from it: one offer per model and language, whose value remembers its voices.
    """
    catalog = {name: _offers(voices(name)) for name in providers}
    for name, listed in (fetched or {}).items():
        if not custom_provider_label(name):
            continue
        catalog[name] = [
            offer
            for model in sorted({v.model for v in listed})
            for offer in _offers([v for v in listed if v.model == model], model, True)
        ]
    return {name: offers for name, offers in catalog.items() if offers}


def _offers(
    voices: Sequence[TTSVoice], model: str = "", remember: bool = False
) -> list[dict[str, object]]:
    """The options (:func:`random_voice_catalog`) of one list of voices, sorted by label."""
    names = {lang["code"]: lang["label"] for lang in LANGUAGES}
    offers: list[dict[str, object]] = []
    for code in sorted({v.lang_code for v in voices if v.lang_code}):
        choice = RandomVoice.parse(f"{RandomVoice.PREFIX}{code}")
        # Through parse, so only a value the resolver will honour is ever offered.
        if choice is None or not choice.lang:
            continue
        candidates = choice.candidates(voices)
        if remember:
            choice = choice.remembering(candidates)
            candidates = [c for c in candidates if c.voice in choice.ids]
        if len(candidates) < RandomVoice.MIN_OFFERED:
            continue
        offers.append(
            {
                "value": choice.value,
                "lang": choice.lang,
                "label": t(
                    "Random voice ({language})",
                    "Giọng ngẫu nhiên ({language})",
                    language=tr(names.get(choice.lang, choice.lang)),
                ),
                "model": model,
                "voices": [
                    " · ".join(part for part in (c.name, c.gender) if part) or c.voice
                    for c in candidates
                ],
            }
        )
    return sorted(offers, key=lambda e: str(e["label"]))
