"""Memory Stages' pure logic: memory, stages, relation sweeps, grading and the answer overlay.

No ``aqt``/``anki`` import, so every rule here tests headless:

* :mod:`.memory` — how well a card is remembered now, its stage, the word's strength, and the
  report a card template reads;
* :mod:`.formats` — how a card is asked, and the formats a note type's templates can show;
* :mod:`.roles` — what each of a note type's templates is for (core, truth, relation);
* :mod:`.relations` — the relation rules: when a word's relation cards may be studied
  (``relation_gate``), and which to lock, release and hold back today (``sweep``);
* :mod:`.grading` — a template's own quiz score, turned into a grade;
* :mod:`.setup_checks` — the checks run on one note type's setup when the settings are saved;
* :mod:`.overlay` — the answer overlay: its settings, its questions and their text.

Modules:

- ``formats``: How a card is asked: the format its memory calls for, and the formats its
  templates can show.
- ``grading``: Pure grading of a score a card template reports (no Anki imports).
- ``memory``: How well a card, and its word, is remembered NOW — and what a card template is
  told about it.
- ``roles``: What each of a note type's card templates is for: core, truth or relation.
- ``setup_checks``: Pure checks of one note type's Memory Stages setup, run when the settings
  are saved.
"""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.domain.formats import (
    FormatPolicy,
    RecallFormat,
    SupportedFormats,
)
from omnia.plugins.reviewing.word_mastery.domain.grading import (
    DEFAULT_SLOW_MS,
    ScoreGrader,
    TemplateScore,
)
from omnia.plugins.reviewing.word_mastery.domain.memory import (
    CardMastery,
    CardMemory,
    CardState,
    MasteryPolicy,
    MasteryReport,
    MasteryStage,
    Recall,
    WordMastery,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.builder import (
    OverlayBuilder,
    OverlayQuestion,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.quiz import (
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    PhraseCue,
    ScopedPool,
)
from omnia.plugins.reviewing.word_mastery.domain.overlay.spec import (
    OVERLAY_KEYS,
    OverlaySpec,
)
from omnia.plugins.reviewing.word_mastery.domain.relations.relation_gate import (
    RelationAction,
    RelationGate,
)
from omnia.plugins.reviewing.word_mastery.domain.relations.sweep import (
    Mark,
    SweepCard,
    SweepNote,
    SweepPlan,
    SweepPlanner,
    UnlockBudget,
)
from omnia.plugins.reviewing.word_mastery.domain.roles import NoteTypeRoles
from omnia.plugins.reviewing.word_mastery.domain.setup_checks import (
    SetupChecks,
    SetupWarning,
)

__all__ = [
    "DEFAULT_SLOW_MS",
    "OVERLAY_KEYS",
    "AnswerText",
    "CardMastery",
    "CardMemory",
    "CardState",
    "ChoiceList",
    "CueMasker",
    "DistractorPool",
    "FormatPolicy",
    "Mark",
    "MasteryPolicy",
    "MasteryReport",
    "MasteryStage",
    "NoteTypeRoles",
    "OverlayBuilder",
    "OverlayQuestion",
    "OverlaySpec",
    "PhraseCue",
    "Recall",
    "RecallFormat",
    "RelationAction",
    "RelationGate",
    "ScopedPool",
    "ScoreGrader",
    "SetupChecks",
    "SetupWarning",
    "SupportedFormats",
    "SweepCard",
    "SweepNote",
    "SweepPlan",
    "SweepPlanner",
    "TemplateScore",
    "UnlockBudget",
    "WordMastery",
]
