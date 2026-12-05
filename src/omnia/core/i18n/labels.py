"""Words more than one part of Omnia says, defined once.

One constant per phrase, so changing it is a one-line change for every place that says it — a
sentence that includes one takes it as a ``{placeholder}`` (``Text.format`` fills each half
with its own language), never as a copy of the words.

Pure: only :mod:`omnia.core.i18n`, so a plugin's settings model can import it at load time.
"""

from __future__ import annotations

from omnia.core.i18n.text import Text

#: The help of a feature's own older model setting, kept on its settings model only so an older
#: build still finds it (ADR-024): the choice is made in the feature's model row now, beside the
#: setting that uses it (ADR-034).
LEGACY_FIELD_NOTE = Text(
    "Read only by older Omnia; set in this feature's model row.",
    "Chỉ Omnia bản cũ còn đọc; hãy đặt ở dòng model của tính năng này.",
)
