"""Feature plugins, one package per settings section (ADR-063).

Each direct child is a section of the settings window — ``reviewing``, ``grading``,
``intelligence`` (the AI section), ``editing``, ``samples``, ``progress`` and ``general`` — and
holds the plugins of that section, ``plugins/<section>/<plugin>/``. Every plugin sits under its
section; ``smart_notes`` is no exception, living at ``plugins/intelligence/smart_notes`` by its
``group``, kept on the ADR-039 user-tool import surface.

Importing this package must register every plugin with the registry (the ``@register``
decorator runs at import). Keep imports side-effect-only (class definitions, no Anki work at
import time).
"""

from __future__ import annotations

# Registered features (each import runs its @register decorator). F401 "unused import" is
# expected here — these imports exist purely for their registration side effect, and the
# pyproject per-file-ignore for __init__.py already allows it.
#
# The order IS the registration order (activation, the order reviewer assets are injected in,
# PINNED_FEATURES): alphabetical by plugin id, as it was before the plugins moved into their
# sections, with one exception: ``memory_stage`` keeps ``word_mastery``'s last slot (ADR-131),
# so the rename left the activation and injection order unchanged. isort would sort them by
# section instead, so it must leave this block alone.
# isort: off
from omnia.plugins.grading.answer_grading import AnswerGradingPlugin
from omnia.plugins.reviewing.settings.answer_key import AnswerKeySetting
from omnia.plugins.intelligence.assistant_panel import AssistantPanelFacility
from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.progress.cultivation import CultivationPlugin
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting
from omnia.plugins.editing.note_maintenance import NoteMaintenancePlugin
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin
from omnia.plugins.samples.library import SampleLibraryFacility
from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin
from omnia.plugins.intelligence.translate import TranslatePlugin
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.general.word_lookup import WordLookupFacility
from omnia.plugins.reviewing.word_sound import WordSoundFacility
from omnia.plugins.reviewing.memory_stage import MemoryStagePlugin

# isort: on
