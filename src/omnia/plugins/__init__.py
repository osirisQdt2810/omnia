"""Feature plugins, one package per settings section (ADR-063).

Each direct child is a section of the settings window — ``reviewing``, ``grading``,
``intelligence`` (the AI section), ``editing``, ``samples``, ``progress`` and ``general`` — and
holds the plugins of that section, ``plugins/<section>/<plugin>/``. ``smart_notes`` is the one
exception: it sits at the top because its config and engine are the user-tool import surface
(ADR-039), and it belongs to the intelligence section by its ``group``.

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
# sections. isort would sort them by section instead, so it must leave this block alone.
# isort: off
from omnia.plugins.reviewing.audio_speed import AudioSpeedPlugin
from omnia.plugins.reviewing.auto_flip import AutoFlipPlugin
from omnia.plugins.progress.cultivation import CultivationPlugin
from omnia.plugins.grading.settings.display_interval import DisplayIntervalSetting
from omnia.plugins.grading.settings.grading_status import GradingStatusSetting
from omnia.plugins.editing.note_maintenance import NoteMaintenancePlugin
from omnia.plugins.grading.overdue_guard import OverdueGuardPlugin
from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin
from omnia.plugins.samples.sample_library import SampleLibraryFacility
from omnia.plugins.intelligence.smart_notes import SmartNotesPlugin
from omnia.plugins.grading.typed_accuracy import TypedAccuracyPlugin
from omnia.plugins.reviewing.voice_answer import VoiceAnswerPlugin
from omnia.plugins.general.word_lookup import WordLookupFacility
from omnia.plugins.reviewing.word_mastery import WordMasteryPlugin

# isort: on
