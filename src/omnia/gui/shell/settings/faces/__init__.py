"""What a feature or a sample looks like in the settings window: :class:`Faces`.

Each has a hue and an icon, and may have a face: one small drawing of what it does, at the head of
its page (Idea by Idea's line of ideas, Auto Flip's dial, a sample's scene). A feature's face is
``<feature id>.svg`` beside this module; a sample's is the ``face`` drawing in its own folder, so a
new sample brings its own. The drawing names the hue (``data-hue`` on its root) and is drawn with
the page's tokens, so it follows the theme.

A face shows the page's own numbers, as they are changed (``gui/shell/settings/web/04-leads.js``,
``paintFace``). The file holds the defaults; a part of it may say:

* ``data-when="<setting>=<value>"``: shown while the setting has that value;
* ``data-text="<setting>"``: its words are the value, as a percentage with ``data-as="percent"``,
  else with the unit ``data-unit`` after it;
* ``data-bind="<attribute>:<setting>:<at 0>:<at 1>"``: the attribute goes from one number to the
  other as the setting, a share, goes from 0 to 1; ``<setting>/<setting>`` is the first one's part
  of the two together.

No Qt and no ``aqt``.
"""

from __future__ import annotations

import re
from functools import lru_cache
from pathlib import Path
from typing import TYPE_CHECKING, ClassVar

from omnia.gui.shell.settings.categories import FeatureStyle
from omnia.gui.shell.settings.page.entries import SAMPLE_LOOK

if TYPE_CHECKING:  # pragma: no cover - typing only
    from omnia.plugins.samples.library.catalog import Sample

_HUE = re.compile(r"<svg\b[^>]*\bdata-hue=\"([a-z]+)\"")


class Faces:
    """Reads the looks and the drawings."""

    #: A sample's drawing, in its own folder.
    FILE: ClassVar[str] = "face.svg"
    #: The icon and hue of each sample feature, in every list it stands in.
    LOOKS: ClassVar[dict[str, FeatureStyle]] = {
        "lesson_walk": FeatureStyle(
            "M3 12h18 M5.5 12h.01 M12 12h.01 M18.5 12h.01 M8.5 6l3 3 5-6", "emerald"
        ),
        "teacher_note": FeatureStyle("M4 20l1-5L16 4l4 4L9 19z M13.5 6.5l4 4", "coral"),
        "thread_view": FeatureStyle(
            "M3 5h13v8H8l-4 3v-3H3z M9 16h7l4 3v-3h1V9", "cyan"
        ),
        "step_through": FeatureStyle("M4 19h5v-5h5V9h6 M16 5l4 4-4 4", "slate"),
        "study_path": FeatureStyle(
            "M6 20a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M18 8a2 2 0 1 0 0-4 2 2 0 0 0 0 4z "
            "M8 18h6a4 4 0 0 0 0-8h-4a3 3 0 0 1 0-4h6",
            "sky",
        ),
        "band_estimate": FeatureStyle(
            "M4 17a8 8 0 0 1 16 0 M12 17l4-5 M4 20h16", "orange"
        ),
        "target_band": FeatureStyle(
            "M12 21a9 9 0 1 1 8.5-12 M12 16.5a4.5 4.5 0 1 1 4.3-6 M12 12l7-7 M16 4.5V8h3.5",
            "violet",
        ),
        "add_film": FeatureStyle(
            "M4 5h16v14H4z M8 5v14 M16 5v14 M4 12h4 M16 12h4", "fuchsia"
        ),
        "scene_player": FeatureStyle("M4 5h16v14H4z M10 9v6l5-3z", "blue"),
        "scene_shadowing": FeatureStyle(
            "M12 3a3 3 0 0 1 3 3v5a3 3 0 0 1-6 0V6a3 3 0 0 1 3-3z M5 11a7 7 0 0 0 14 0 M12 18v3",
            "teal",
        ),
        "scene_quiz": FeatureStyle(
            "M9 9a3 3 0 1 1 4.5 2.6c-1 .6-1.5 1.2-1.5 2.4 M12 17.5v.1 M12 3a9 9 0 1 1 0 18 9 9 0 0 1 0-18z",
            "amber",
        ),
        "scene_chat": FeatureStyle(
            "M4 5h16v11H11l-4.5 3.5V16H4z M8.500 9h7 M8.500 12h4",
            "indigo",
        ),
        "tape_notebook": FeatureStyle(
            "M3 6h18v12H3z M8.5 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M15.5 14a2 2 0 1 0 0-4 2 2 0 0 0 0 4z M8.5 14h7",
            "ochre",
        ),
        "add_tapes": FeatureStyle(
            "M3 6h13v10H3z M7 12.500h5 M7 9.500h.01 M12 9.500h.01 M19 13v8 M15 17h8",
            "green",
        ),
        "wordweb_voice": FeatureStyle(
            "M12 12m-3 0a3 3 0 1 0 6 0 3 3 0 1 0-6 0 M9.5 10L5 6 M14.5 10L19 6 M12 15v5",
            "rose",
        ),
    }

    @classmethod
    def look(cls, feature_id: str) -> FeatureStyle:
        """``feature_id``'s icon and hue; the samples' own when it has none."""
        return cls.LOOKS.get(
            feature_id, FeatureStyle(SAMPLE_LOOK.icon, SAMPLE_LOOK.hue)
        )

    @staticmethod
    def feature(feature_id: str) -> str:
        """The drawing of the sample feature ``feature_id``, or ``""``."""
        return _read(Path(__file__).with_name(f"{feature_id}.svg"))

    @classmethod
    def sample(cls, sample: Sample) -> str:
        """The drawing ``sample`` ships, or ``""``."""
        return _read(sample.directory / cls.FILE)

    @classmethod
    def sample_hue(cls, sample: Sample) -> str:
        """The hue its drawing names, or the samples' own."""
        found = _HUE.search(cls.sample(sample))
        return found[1] if found else SAMPLE_LOOK.hue


@lru_cache(maxsize=64)
def _read(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8").strip()
    except OSError:
        return ""
