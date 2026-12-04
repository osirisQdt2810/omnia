"""Memory Stages' pure logic: memory, stages, relation sweeps, grading and the answer overlay.

No ``aqt``/``anki`` import, so every rule here tests headless:

* :mod:`.logic` — how well a card is remembered now, its stage, the word's strength, and the
  relation gate;
* :mod:`.grading` — a template's own quiz score, turned into a grade;
* :mod:`.sweep` — which relation cards to lock, release and hold back today;
* :mod:`.setup_checks` — the checks run on one note type's setup when the settings are saved;
* :mod:`.overlay_settings` — one note type's answer-overlay keys and how they are read;
* :mod:`.overlay` — what the answer overlay asks, per format;
* :mod:`.quiz` — the overlay's text logic: the answer, its hint, its options.
"""

from __future__ import annotations

from omnia.plugins.word_mastery.domain.grading import (
    DEFAULT_SLOW_MS,
    ScoreGrader,
    TemplateScore,
)
from omnia.plugins.word_mastery.domain.logic import (
    CardMastery,
    CardMemory,
    CardState,
    FormatPolicy,
    MasteryPolicy,
    MasteryReport,
    MasteryStage,
    NoteTypeRoles,
    Recall,
    RecallFormat,
    RelationAction,
    RelationGate,
    SupportedFormats,
    WordMastery,
)
from omnia.plugins.word_mastery.domain.overlay import OverlayBuilder, OverlayQuestion
from omnia.plugins.word_mastery.domain.overlay_settings import OVERLAY_KEYS, OverlaySpec
from omnia.plugins.word_mastery.domain.quiz import (
    AnswerText,
    ChoiceList,
    CueMasker,
    DistractorPool,
    PhraseCue,
    ScopedPool,
)
from omnia.plugins.word_mastery.domain.setup_checks import SetupChecks, SetupWarning
from omnia.plugins.word_mastery.domain.sweep import (
    Mark,
    SweepCard,
    SweepNote,
    SweepPlan,
    SweepPlanner,
    UnlockBudget,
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
