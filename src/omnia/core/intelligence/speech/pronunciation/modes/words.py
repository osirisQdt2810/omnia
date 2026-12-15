"""Words mode: the take heard word by word by the grading model (pure).

Pure: no ``aqt``/``anki``. What the check always did: the expected answer lined up against the
words heard, with the take's recognition prompt.
"""

from __future__ import annotations

from omnia.core.intelligence.speech.pronunciation.check.report import Heard
from omnia.core.intelligence.speech.pronunciation.modes.contract import (
    CheckModels,
    PronunciationMode,
)
from omnia.core.intelligence.speech.pronunciation.modes.registry import register_mode
from omnia.core.language.i18n import Text


@register_mode
class WordsMode(PronunciationMode):
    id = "words"
    label = Text("Words", "Từ")
    help = Text(
        "Which words the model heard, against the answer's words.",
        "Model nghe được những từ nào, so với các từ của đáp án.",
    )

    def listen(
        self,
        models: CheckModels,
        audio: bytes,
        mime: str,
        *,
        language: str,
        expected: str,
        model: str = "",
        prompt: str = "",
    ) -> Heard:
        return Heard.listen(
            models.words,
            audio,
            mime,
            language=language,
            expected=expected,
            model=model,
            prompt=prompt,
        )
