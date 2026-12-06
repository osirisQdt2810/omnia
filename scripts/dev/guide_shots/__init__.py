"""Screenshots for the user guides, taken from a real Anki on a throwaway profile.

A guide's pictures are declared in a shot list (``lists/<guide>.json``): the synthetic notes
its cards are made of, the features switched on, and each picture's surface (a settings pane, a
guide, the reviewer, a dialog), the steps that bring it into the state the guide describes, and
its crop. One command takes them all, in English and Vietnamese, light and dark::

    python -m scripts.dev.guide_shots [--guides voice-answer auto-flip] [--publish]

**Privacy.** Anki runs on a fresh base folder under a scratch directory, with its own profile,
collection and ``user_files``; a real Anki base folder is refused. Every note is synthetic.
The microphone, speech-to-text, the text model and text-to-speech are canned: no recording,
no network, no key. A picture whose text shows an IPv4 address, the home folder or the user
name fails instead of being written.

**Naming.** ``docs/guidance/<slug>/images/NN-<step>[.vi][.dark].png`` (a sample's study guide:
``docs/samples/<id>/images/…``). Pictures are 1x opaque PNGs, unfiltered at zlib's strongest
setting, and the same interface gives the same bytes. Each one keeps the budget (100 KB and
960 px wide).

Modules:

- ``cli``: :class:`GuideShotsCli`, the host command (``__main__`` runs it).
- ``isolated_anki``: :class:`IsolatedAnki`, the scratch base folder and the Anki process.
- ``launcher``: :class:`AnkiLauncher`, run by Anki's interpreter: seeded preferences, own lock.
- ``job``: :class:`RunJob` and :class:`RunReport`, the two files host and driver exchange.
- ``image``: :class:`PngEncoder` and :class:`ImageBudget`, a picture's file and its ceilings.
- ``shot_list``: the shot lists' schema, parser, loader and file naming (pure).
- ``driver``: the add-on that runs inside the scratch Anki and takes the pictures.
"""

from __future__ import annotations

from scripts.dev.guide_shots.image import ImageBudget, PngEncoder, PngHeader
from scripts.dev.guide_shots.job import RunJob, RunReport, ShotResult

__all__ = [
    "ImageBudget",
    "PngEncoder",
    "PngHeader",
    "RunJob",
    "RunReport",
    "ShotResult",
]
