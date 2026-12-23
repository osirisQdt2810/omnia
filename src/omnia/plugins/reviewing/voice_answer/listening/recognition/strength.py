"""How strongly the speech model is hinted toward a card's answer: the six levels (pure).

"Bias recognition" is one choice, ordered by how much the speech model is told before it hears an
answer, one level per listen, never two combined:

* **Off**: no prompt; the model writes what it hears.
* **Acoustic check**: no prompt either; once heard, a Scoring model compares how well the clip
  fits what was heard and the expected answer, and accepts the answer when it is at least as
  likely as the setting asks.
* **Light**: the card's context (its Context fields: a definition, an example sentence, an
  interviewer's question) with the answer and its word forms masked as "…".
* **Lead-in**: an example sentence cut right before the answer ("The cat was hiding in the
  bushes, ready to"), or a sentence answer's question whole; Light when no sentence holds it.
* **Sound-alikes**: a one-word answer among words that sound like it, shuffled
  ("bounce, pounds, pounce, pounced.").
* **Full**: the expected answer itself, as written.

A stored value this build does not know reads as Full (ADR-010). Before Bias recognition there was
one switch, "Bias recognition toward the expected answer" (``bias_recognition``): on reads as
Full, off as Off (:meth:`HintStrength.migrated`, run before the settings are parsed, so a note
type stored with the switch reads its own level).

:class:`HintAvailability` says which levels the chosen models cannot use, for the setting to grey
them with the reason: a level that prompts needs a speech model that reads a prompt (every Whisper
model; Parakeet, Moonshine, a sounds model and the Distil-Whisper models the bench saw a prompt
hurt do not), Sound-alikes needs an omnia-infer endpoint to ask, and the Acoustic check one with
a Scoring model.

Pure: no ``aqt``/``anki`` import.
"""

from __future__ import annotations

import re
from collections.abc import MutableMapping
from dataclasses import dataclass, replace
from typing import Any, Optional

from omnia.core.components.config.fields import ConfigField
from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.core.language.i18n import Text, tr

logger = get_logger("voice_answer")

OFF = "off"
ACOUSTIC = "acoustic"
LIGHT = "light"
LEAD_IN = "lead_in"
SOUND_ALIKES = "sound_alikes"
FULL = "full"
#: The levels, by increasing hint: the order the setting draws them in.
STRENGTHS = (OFF, ACOUSTIC, LIGHT, LEAD_IN, SOUND_ALIKES, FULL)
#: The levels that send the speech model a prompt.
PROMPTED = frozenset({LIGHT, LEAD_IN, SOUND_ALIKES, FULL})
LABELS = {
    OFF: Text("Off", "Tắt"),
    ACOUSTIC: Text("Acoustic check", "Kiểm tra âm học"),
    LIGHT: Text("Light", "Nhẹ"),
    LEAD_IN: Text("Lead-in", "Câu dẫn"),
    SOUND_ALIKES: Text("Sound-alikes", "Từ nghe giống"),
    FULL: Text("Full", "Đầy đủ"),
}
#: The switch Bias recognition replaced, read once from what is stored.
_FORMER_KEY = "bias_recognition"
_KEY = "hint_strength"

#: Speech models that read no prompt: Parakeet, Moonshine, a sounds model, and the two
#: Distil-Whisper models omnia-infer's catalog sends none (a prompt made them loop or worse).
_NO_PROMPT = re.compile(
    r"parakeet|moonshine|wav2vec2|phonemes|distil-whisper-(?:medium|large)"
)

NEEDS_PROMPT = Text(
    "{model} reads no prompt: pick a Whisper model as Voice Answer's speech model.",
    "{model} không đọc lời gợi ý: hãy chọn một model Whisper làm model giọng nói của "
    "Voice Answer.",
)
_NO_INFER = Text(
    "Needs omnia-infer: add it in AI settings → 🔑 Keys.",
    "Cần omnia-infer: hãy thêm trong Cài đặt AI → 🔑 Key.",
)
NO_SCORING = Text(
    "No scoring model available: install or enable a Whisper model on omnia-infer.",
    "Chưa có model chấm điểm: hãy cài hoặc bật một model Whisper trên omnia-infer.",
)


class HintStrength:
    """Reading a stored level: unknown values, and the switch it replaced."""

    @staticmethod
    def of(value: object) -> str:
        """``value`` as a level; one this build does not know reads as Full."""
        text = str(value or "")
        return text if text in STRENGTHS else FULL

    @staticmethod
    def migrated(values: MutableMapping[str, Any]) -> MutableMapping[str, Any]:
        """``values`` with Bias recognition read from ``bias_recognition`` when it has none of
        its own: on is Full, off is Off. Changed in place, and returned."""
        if _KEY not in values and values.get(_FORMER_KEY) is not None:
            values[_KEY] = FULL if values[_FORMER_KEY] else OFF
        return values

    @staticmethod
    def reads_prompt(model: str) -> bool:
        """Whether speech model ``model`` reads a prompt (``""``, an unknown model: yes, as a
        server that reads none simply drops it)."""
        return not _NO_PROMPT.search(model.lower())


@dataclass(frozen=True)
class HintAvailability:
    """Which levels the chosen models cannot use, and why.

    Attributes:
        speech_model: The model Voice Answer transcribes with (``""``: not known here).
        endpoints: Whether the learner has an endpoint of their own (omnia-infer answers
            sound-alikes and scores).
    """

    speech_model: str = ""
    endpoints: bool = False

    def reasons(self) -> dict[str, Text]:
        """``{level: why}`` of the levels that cannot be picked now."""
        found: dict[str, Text] = {}
        if not HintStrength.reads_prompt(self.speech_model):
            why = NEEDS_PROMPT.format(model=self.speech_model)
            found.update({level: why for level in PROMPTED})
        if not self.endpoints:
            found.setdefault(SOUND_ALIKES, _NO_INFER)
            found[ACOUSTIC] = NO_SCORING
        return found

    def greyed(self, fields: list[ConfigField]) -> list[ConfigField]:
        """``fields`` with Bias recognition's levels that cannot be picked now greyed with
        why (the form's ``choice_unavailable``)."""
        reasons = self.reasons()
        return [
            (
                replace(
                    field, choice_unavailable={k: tr(v) for k, v in reasons.items()}
                )
                if field.key == _KEY and reasons
                else field
            )
            for field in fields
        ]

    @classmethod
    def read(
        cls, repo: Any, plugin_id: str, own: Optional[AIChoice] = None
    ) -> HintAvailability:
        """What ``repo`` says now: ``own``, a note type's or card's own speech model (ADR-115),
        else ``plugin_id``'s speech choice (else Omnia's default), and the learner's endpoints.
        Never raises: settings that cannot be read grey nothing."""
        try:
            llm, stt = repo.llm_settings(), repo.stt_settings()
            choice = (
                own
                if own is not None and own.provider
                else repo.ai_preset(plugin_id).choice("stt")
            )
            provider = choice.provider or str(stt.provider or "")
            model = choice.model
            if not model and provider == stt.provider:
                model = str(stt.endpoint_model or "")
            if not model:
                model = next(iter(llm.endpoint_models(provider, "stt")), "")
            return cls(str(model), bool(llm.custom_providers()))
        # Boundary: the form still opens with every level offered.
        except Exception:
            logger.exception(
                "voice_answer: could not read the models for Bias recognition"
            )
            return cls(endpoints=True)
