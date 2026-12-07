"""Is it me or the model? A verdict for each expected word the learner's take got wrong (pure).

Three pieces of evidence can line up against the expected answer:

* **the take**: the learner's recording, heard by the model that grades;
* **the probe**: the expected answer spoken by a synthetic voice (TTS), heard by the SAME model.
  A clear, correct voice the model still mishears says the word is hard for that model; a
  synthetic voice it hears right, against a take it heard wrong, says the learner should
  practise the word;
* **the re-check**: the same take heard by a bigger model. A bigger model hearing the word
  right says the smaller one was the weak link.

The probe decides when it has run; the re-check speaks only when the probe has not, and
otherwise adds that the learner was close. Without either, the verdict only says what was heard.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.intelligence.speech.pronunciation.alignment import MATCH, Alignment
from omnia.core.language.i18n import t

#: The model hears a clear voice right but not the learner: practise the word.
PRACTISE = "practise"
#: The model mishears even a clear synthetic voice: the word is hard for this model.
HARD_FOR_MODEL = "hard_for_model"
#: A bigger model hears the learner right: the smaller model was the weak link.
BIGGER_HEARS = "bigger_hears"
#: Nothing has been checked yet beyond the take itself.
UNCHECKED = "unchecked"


@dataclass(frozen=True)
class WordVerdict:
    """What one expected word's mismatch most likely means.

    Attributes:
        expected: The expected word.
        heard: What the take heard in its place (``""``: nothing).
        kind: :data:`PRACTISE`, :data:`HARD_FOR_MODEL`, :data:`BIGGER_HEARS` or
            :data:`UNCHECKED`.
        position: The expected word's position in the expected answer.
        stronger_heard: Whether the bigger model's re-check heard this word right.
    """

    expected: str
    heard: str
    kind: str
    position: int
    stronger_heard: bool = False

    def sentence(self, model: str, stronger: str = "") -> str:
        """The verdict line, in the interface language.

        Args:
            model: The model that heard the take (and the probe).
            stronger: The bigger model of the re-check, when one ran.
        """
        word, heard = self.expected, self.heard
        if self.kind == HARD_FOR_MODEL:
            line = t(
                "“{word}”: {model} mishears it even from a clear synthetic voice, so the "
                "word is hard for this model, not necessarily for you. Try a bigger model.",
                "“{word}”: {model} nghe sai từ này ngay cả với giọng đọc tổng hợp rõ ràng, "
                "nên từ này khó với model này, chưa chắc do bạn. Hãy thử model lớn hơn.",
                word=word,
                model=model,
            )
        elif self.kind == PRACTISE and heard:
            line = t(
                "“{word}”: {model} hears it right from a synthetic voice but heard “{heard}” "
                "from you. Practise this word.",
                "“{word}”: {model} nghe đúng từ này qua giọng đọc tổng hợp nhưng lại nghe "
                "bạn nói thành “{heard}”. Hãy luyện từ này.",
                word=word,
                model=model,
                heard=heard,
            )
        elif self.kind == PRACTISE:
            line = t(
                "“{word}”: {model} hears it right from a synthetic voice but did not hear it "
                "from you. Practise this word.",
                "“{word}”: {model} nghe đúng từ này qua giọng đọc tổng hợp nhưng không nghe "
                "thấy nó khi bạn nói. Hãy luyện từ này.",
                word=word,
                model=model,
            )
        elif self.kind == BIGGER_HEARS:
            line = t(
                "“{word}”: {stronger} hears it right in your take, so the smaller model was "
                "the weak link here.",
                "“{word}”: {stronger} nghe đúng từ này trong bản ghi của bạn, nên ở đây "
                "model nhỏ hơn mới là chỗ yếu.",
                word=word,
                stronger=stronger,
            )
        elif heard:
            line = t(
                "“{word}”: heard as “{heard}”.",
                "“{word}”: bị nghe thành “{heard}”.",
                word=word,
                heard=heard,
            )
        else:
            line = t("“{word}”: not heard.", "“{word}”: không nghe thấy.", word=word)
        if self.kind == PRACTISE and self.stronger_heard and stronger:
            line = t(
                "{line} {stronger} heard you right, so you are close.",
                "{line} {stronger} nghe đúng bạn nói, nên bạn đã gần đúng.",
                line=line,
                stronger=stronger,
            )
        return line


class PronunciationJudge:
    """Turns the take, the probe and the re-check into one verdict per mismatched word."""

    def verdicts(
        self,
        take: Alignment,
        probe: Optional[Alignment] = None,
        stronger: Optional[Alignment] = None,
    ) -> list[WordVerdict]:
        """One :class:`WordVerdict` per expected word the take heard wrong, in order.

        Args:
            take: The expected answer against the learner's take.
            probe: The expected answer against the synthetic voice, heard by the same model.
            stronger: The expected answer against the take heard by a bigger model.
        """
        probe_missed = probe.mismatched() if probe is not None else set()
        stronger_missed = stronger.mismatched() if stronger is not None else set()
        verdicts: list[WordVerdict] = []
        for pair in take.pairs:
            if pair.expected is None or pair.op == MATCH:
                continue
            position = pair.expected.source
            stronger_heard = stronger is not None and position not in stronger_missed
            if probe is not None:
                kind = HARD_FOR_MODEL if position in probe_missed else PRACTISE
            elif stronger_heard:
                kind = BIGGER_HEARS
            else:
                kind = UNCHECKED
            verdicts.append(
                WordVerdict(
                    pair.expected.text,
                    pair.heard.text if pair.heard is not None else "",
                    kind,
                    position,
                    stronger_heard,
                )
            )
        return verdicts
