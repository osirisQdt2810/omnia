"""The answer forms: choice, cue and type, which ones a card allows, and the thresholds.

Each form is its own subpackage: ``choice``, ``cue``, ``type``.

Modules:

- ``form``: the interface (:class:`QuestionForm`) with what it takes and gives back.
- ``ticks``: the forms a card template allows and the order a showing tries them in.
- ``asking``: asks the first of them that can be asked.
- ``policy``: the note type's thresholds that turn a card's memory into the form Level 1
  calls for.
- ``decision``: the form of a showing, published for a feature that asks the card itself
  (:class:`FormDecision`).

Pure: no ``aqt``/``anki`` imports anywhere in this package.
"""

from omnia.plugins.reviewing.word_mastery.stages.forms.asking import FormAsker
from omnia.plugins.reviewing.word_mastery.stages.forms.choice import ChoiceForm
from omnia.plugins.reviewing.word_mastery.stages.forms.cue import CueForm
from omnia.plugins.reviewing.word_mastery.stages.forms.decision import (
    CAPABILITY as FORMS_CAPABILITY,
)
from omnia.plugins.reviewing.word_mastery.stages.forms.decision import (
    FormDecision,
)
from omnia.plugins.reviewing.word_mastery.stages.forms.form import (
    FORM_ORDER,
    AnswerForm,
    FormRequest,
    Question,
    QuestionForm,
)
from omnia.plugins.reviewing.word_mastery.stages.forms.policy import FormPolicy
from omnia.plugins.reviewing.word_mastery.stages.forms.ticks import FORMS_KEY, FormTicks
from omnia.plugins.reviewing.word_mastery.stages.forms.type import TypeForm

__all__ = [
    "FORMS_CAPABILITY",
    "FORMS_KEY",
    "FORM_ORDER",
    "AnswerForm",
    "ChoiceForm",
    "CueForm",
    "FormAsker",
    "FormDecision",
    "FormPolicy",
    "FormRequest",
    "FormTicks",
    "Question",
    "QuestionForm",
    "TypeForm",
]
