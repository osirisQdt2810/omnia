"""Words more than one part of Omnia says: the names of its shared windows, and notes built on them.

One constant per name, so renaming a window is a one-line change for every sentence written
against it — a sentence takes the name as a ``{placeholder}`` (``Text.format`` fills each half
with its own language), never as a copy of the words.

Pure: only :mod:`omnia.core.i18n`, so a plugin's settings model can import it at load time.
"""

from __future__ import annotations

from omnia.core.i18n import Text

#: The window where providers, keys, Omnia's defaults and each feature's own AI choices are
#: edited. It opens from the AI category, so its label is just "Settings"; the code keeps
#: calling it the AI settings window (``gui/ai_settings``).
AI_SETTINGS_WINDOW = Text("Settings", "Cài đặt")

#: The help of a feature's own older model setting, kept on its settings model only so an older
#: build still finds it (ADR-024): the choice is made under Per feature now (ADR-034).
LEGACY_FIELD_NOTE = Text(
    "Read only by older Omnia; set in {window} → Per feature.",
    "Chỉ Omnia bản cũ còn đọc; hãy đặt trong {window} → Theo tính năng.",
).format(window=AI_SETTINGS_WINDOW)
