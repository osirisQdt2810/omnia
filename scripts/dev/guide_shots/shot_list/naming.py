"""Where a shot's picture lives, and what its file is called (:class:`ShotFile`).

One naming scheme for every guide, so a renderer and a test can find a picture's variants from
its name alone: ``NN-<step>.png`` is the light English picture, and the Vietnamese and dark
variants add ``.vi`` and ``.dark`` in that order (``05-result.vi.dark.png``). A shot that shows
no Omnia text is taken in English only, and the Vietnamese page uses the English file.
Pronunciation-check and omnia-infer sub-pages prefix their steps with ``p`` and ``o``.

Pure: stdlib only.
"""

from __future__ import annotations

import re
from pathlib import PurePosixPath

from scripts.dev.guide_shots.shot_list.schema import LANGS, THEMES

#: The guides' own index keeps its pictures beside the index page.
INDEX_GUIDE = "index"
#: A sample's study guide is named ``samples/<id>``; it lives in the sample's folder.
SAMPLES_PREFIX = "samples/"


class ShotFile:
    """Names a shot's files and the folder they are published to."""

    #: A shot id: ``NN-<step>`` (``p``/``o`` prefixed on a sub-page), or a plain word for the
    #: index's pictures (``settings-home``).
    ID = re.compile(r"^(?:[po]?\d{2}-)?[a-z][a-z0-9]*(?:-[a-z0-9]+)*$")
    #: A picture this harness writes: a numbered id, then the optional suffixes.
    HARNESS_IMAGE = re.compile(
        r"^[po]?\d{2}-[a-z0-9]+(?:-[a-z0-9]+)*(?:\.vi)?(?:\.dark)?\.png$"
    )

    @staticmethod
    def name(shot_id: str, lang: str, theme: str) -> str:
        """``05-result.vi.dark.png`` for shot ``05-result`` in Vietnamese, dark.

        Raises:
            ValueError: ``lang`` or ``theme`` is not one this harness takes.
        """
        if lang not in LANGS or theme not in THEMES:
            raise ValueError(f"unknown variant {lang!r}/{theme!r}")
        suffix = (".vi" if lang == "vi" else "") + (".dark" if theme == "dark" else "")
        return f"{shot_id}{suffix}.png"

    @staticmethod
    def images_dir(guide: str) -> PurePosixPath:
        """The repo-relative folder ``guide``'s pictures are published to.

        ``voice-answer`` -> ``docs/guidance/voice-answer/images``; ``samples/learning-quiz`` ->
        ``docs/samples/learning-quiz/images``; ``index`` -> ``docs/guidance/images``.
        """
        if guide == INDEX_GUIDE:
            return PurePosixPath("docs", "guidance", "images")
        if guide.startswith(SAMPLES_PREFIX):
            return PurePosixPath(
                "docs", "samples", guide[len(SAMPLES_PREFIX) :], "images"
            )
        return PurePosixPath("docs", "guidance", guide, "images")

    @classmethod
    def path(cls, guide: str, shot_id: str, lang: str, theme: str) -> PurePosixPath:
        """The repo-relative path of one variant of one shot."""
        return cls.images_dir(guide) / cls.name(shot_id, lang, theme)

    @classmethod
    def is_harness_image(cls, filename: str) -> bool:
        """Whether ``filename`` is named the way this harness names its pictures."""
        return bool(cls.HARNESS_IMAGE.match(filename))

    @staticmethod
    def list_name(guide: str) -> str:
        """The shot list's file name for ``guide`` (``samples/learning-quiz`` ->
        ``samples-learning-quiz.json``)."""
        return guide.replace("/", "-") + ".json"
