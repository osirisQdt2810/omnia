"""Write the script and style blocks samples share into every sample that carries them.

A sample's document holds its card templates whole: there is no include, no shipped media, and a
script Omnia injected would be missing on a phone. So a block several templates need is copied
into each of them, between ``/* <name>:begin */`` and ``/* <name>:end */``. It is written once,
under ``docs/samples/shared/<set>/`` (which is no sample: it has no ``sample.md``, and the
add-on build leaves it out), and this tool copies it. A test runs :meth:`SampleBlocks.stale`, so
a copy never differs from its source.

The drawings of a folder become one style block, a rule per drawing: ``scenes/<topic>.svg`` by the
topic of the card, ``places/<name>.svg`` by the place a lesson happens in. Fonts are drawn in too: a
card may load nothing from the network.

Usage:
    python -m scripts.dev.sample_blocks            # write every copy
    python -m scripts.dev.sample_blocks --check    # say which copies are out of date
"""

from __future__ import annotations

import argparse
import base64
import re
import sys
from pathlib import Path
from typing import ClassVar

from scripts import REPO_ROOT
from scripts.console import Utf8Console


class SampleBlocks:
    """The shared blocks and the sample documents that carry copies of them.

    Args:
        samples_dir: The folder of the samples, with ``shared/`` beside them.
    """

    #: Each block's name and the file under ``shared/`` it is written in.
    SOURCES: ClassVar[dict[str, str]] = {
        "lesson-text": "lesson/text.js",
        "lesson-attempt": "lesson/attempt/attempt.js",
        "lesson-keys": "lesson/keys/keys.js",
        "lesson-core": "lesson/lesson.js",
        "ielts-audio": "lesson/playing/player.js",
        "lesson-playlist": "lesson/playing/playlist.js",
        "lesson-sound": "lesson/sound.js",
        "lesson-recording": "lesson/recording.js",
        "lesson-listening": "lesson/listening.js",
        "lesson-reading": "lesson/reading.js",
        "lesson-desk": "lesson/desk/desk.js",
        "lesson-free": "lesson/free/free.js",
        "lesson-study": "lesson/study/study.js",
        "lesson-talk": "lesson/speaking/talk.js",
        "lesson-speaking": "lesson/speaking/speaking.js",
        "lesson-quiz": "lesson/quiz/quiz.js",
        "lesson-figure": "lesson/figure/figure.js",
        "lesson-writing": "lesson/writing/writing.js",
        "lesson-interview": "lesson/interview/interview.js",
        "lesson-css": "lesson/lesson.css",
        "lesson-exam-css": "lesson/exam.css",
        "lesson-desk-css": "lesson/desk/desk.css",
        "lesson-free-css": "lesson/free/free.css",
        "lesson-study-css": "lesson/study/study.css",
        "lesson-figure-css": "lesson/figure/figure.css",
        "lesson-speaking-css": "lesson/speaking/speaking.css",
        "lesson-quiz-css": "lesson/quiz/quiz.css",
        "lesson-writing-css": "lesson/writing/writing.css",
        "lesson-interview-css": "lesson/interview/interview.css",
        "sample-words": "words/words.js",
        "sample-stretch": "playing/stretch.js",
        "sample-steps": "steps/steps.js",
        "movie-page": "movie/note/page.js",
        "movie-note": "movie/note/note.js",
        "movie-gaps": "movie/note/gaps.js",
        "movie-state": "movie/walk/state.js",
        "movie-link": "movie/omnia/link.js",
        "movie-clip": "movie/playing/clip.js",
        "movie-strip": "movie/playing/strip.js",
        "movie-follow": "movie/lines/follow.js",
        "movie-rows": "movie/lines/rows.js",
        "movie-looking": "movie/lines/looking.js",
        "movie-panel": "movie/lines/panel.js",
        "movie-shadowing": "movie/modes/shadowing.js",
        "movie-recording": "movie/modes/recording.js",
        "movie-lanes": "movie/modes/lanes.js",
        "movie-quiz": "movie/modes/quiz.js",
        "movie-chat": "movie/modes/chat.js",
        "movie-walk": "movie/walk/walk.js",
        "movie-answers": "movie/walk/answers.js",
        "movie-switches": "movie/omnia/switches.js",
        "movie-messages": "movie/omnia/messages.js",
        "movie-controls": "movie/lines/controls.js",
        "movie-study": "movie/look/study.js",
        "movie-result": "movie/walk/result.js",
        "movie-start": "movie/walk/start.js",
        "movie-frame-css": "movie/look/frame.css",
        "movie-lines-css": "movie/look/lines.css",
        "movie-panel-css": "movie/look/panel.css",
        "movie-quiz-css": "movie/look/quiz.css",
        "movie-chat-css": "movie/look/chat.css",
        "movie-result-css": "movie/look/result.css",
        "movie-over-css": "movie/look/over.css",
        "notebook-elements": "notebook/note/elements.js",
        "notebook-note": "notebook/note/note.js",
        "notebook-state": "notebook/walk/state.js",
        "notebook-link": "notebook/omnia/link.js",
        "notebook-drawings": "notebook/player/drawings.js",
        "notebook-deck": "notebook/player/deck.js",
        "notebook-rows": "notebook/page/rows.js",
        "notebook-box": "notebook/page/box.js",
        "notebook-head": "notebook/page/head.js",
        "notebook-study": "notebook/page/study.js",
        "notebook-advice": "notebook/writing/advice.js",
        "notebook-checks": "notebook/writing/checks.js",
        "notebook-walk": "notebook/walk/walk.js",
        "notebook-result": "notebook/walk/result.js",
        "notebook-start": "notebook/walk/start.js",
        "notebook-room-css": "notebook/look/room.css",
        "notebook-player-css": "notebook/look/player.css",
        "notebook-page-css": "notebook/look/page.css",
        "notebook-writing-css": "notebook/look/writing.css",
        "notebook-over-css": "notebook/look/over.css",
        "notebook-narrow-css": "notebook/look/narrow.css",
    }
    #: The blocks drawn from pictures: each one's folder, the selector of a drawing named
    #: ``{name}`` in it, and what the block says of itself.
    PICTURES: ClassVar[dict[str, tuple[str, str, str]]] = {
        "lesson-scenes": (
            "lesson/scenes",
            '[data-topic~="{name}" i] .lc-scene',
            "The scenes, one per topic (docs/samples/shared/lesson/scenes): a card whose\n"
            "   data-topic names none keeps its skill's own colours.",
        ),
        "lesson-places": (
            "lesson/places",
            ".lc-at-{name}",
            "The places a lesson happens in (docs/samples/shared/lesson/places).",
        ),
    }
    #: The blocks of fonts, drawn in so that a card looks the same with no network: each one's
    #: folder, its fonts (the name a card calls it by, its weight, its file), and what the block
    #: says of itself, its licence included.
    FONTS: ClassVar[dict[str, tuple[str, tuple[tuple[str, int, str], ...], str]]] = {
        "notebook-fonts": (
            "notebook/fonts",
            (
                ("Dictation Hand", 400, "patrick-hand.woff2"),
                ("Dictation Print", 800, "baloo-2.woff2"),
            ),
            "Patrick Hand, copyright 2010-2012 Patrick Wagesreiter; Baloo 2, copyright 2019\n"
            "   The Baloo 2 Project Authors. Both cut to English, under the SIL Open Font License 1.1\n"
            "   (openfontlicense.org).",
        ),
    }

    def __init__(self, samples_dir: Path = REPO_ROOT / "docs" / "samples") -> None:
        self._samples = samples_dir
        self._shared = samples_dir / "shared"

    def blocks(self) -> dict[str, str]:
        """``{name: text}`` of every shared block, markers left out."""
        found = {
            name: (self._shared / source).read_text(encoding="utf-8").strip()
            for name, source in self.SOURCES.items()
        }
        for name, (folder, selector, says) in self.PICTURES.items():
            found[name] = self._drawn(self._shared / folder, selector, says)
        for name, (folder, fonts, says) in self.FONTS.items():
            found[name] = self._lettered(self._shared / folder, fonts, says)
        return found

    def stale(self) -> list[str]:
        """``"<sample>: <block>"`` of every copy that is not what its source says."""
        blocks = self.blocks()
        return [
            f"{path.parent.name}: {name}"
            for path in self._documents()
            for name, body in self._copies(path.read_text(encoding="utf-8"))
            if body != blocks[name]
        ]

    def write(self) -> list[Path]:
        """Bring every copy up to date; return the documents that changed."""
        blocks, changed = self.blocks(), []
        for path in self._documents():
            before = path.read_text(encoding="utf-8")
            after = before
            for name, text in blocks.items():
                after = self._pattern(name).sub(
                    lambda m, text=text: f"{m[1]}\n{text}\n{m[3]}", after
                )
            if after != before:
                path.write_text(after, encoding="utf-8", newline="\n")
                changed.append(path)
        return changed

    def _documents(self) -> list[Path]:
        return sorted(self._samples.glob("*/sample.md"))

    def _copies(self, document: str) -> list[tuple[str, str]]:
        """Each copy in ``document``: its block's name and its text.

        Raises:
            ValueError: a copy has no end marker: it would pass for no copy at all.
        """
        copies = []
        for name in [*self.SOURCES, *self.PICTURES, *self.FONTS]:
            found = [m[2].strip() for m in self._pattern(name).finditer(document)]
            if len(found) != document.count(f"/* {name}:begin */"):
                raise ValueError(f"a copy of {name} has no '/* {name}:end */'")
            copies += [(name, text) for text in found]
        return copies

    @staticmethod
    def _pattern(name: str) -> re.Pattern[str]:
        mark = re.escape(name)
        return re.compile(rf"(/\* {mark}:begin \*/)(.*?)(/\* {mark}:end \*/)", re.S)

    @classmethod
    def _drawn(cls, folder: Path, selector: str, says: str) -> str:
        """A rule per drawing in ``folder``: ``selector`` with its name, the drawing behind it."""
        rules = [f"/* {says} */"]
        for path in sorted(folder.glob("*.svg")):
            uri = cls.data_uri(path.read_text(encoding="utf-8"))
            named = selector.format(name=path.stem)
            rules.append(f'{named} {{ background-image: url("{uri}"); }}')
        return "\n".join(rules)

    @staticmethod
    def _lettered(
        folder: Path, fonts: tuple[tuple[str, int, str], ...], says: str
    ) -> str:
        """A rule per font, its file inside it."""
        rules = [f"/* {says} */"]
        for family, weight, name in fonts:
            data = base64.b64encode((folder / name).read_bytes()).decode("ascii")
            rules.append(
                f'@font-face {{ font-family: "{family}"; font-weight: {weight}; font-display: swap; '
                f'src: url(data:font/woff2;base64,{data}) format("woff2"); }}'
            )
        return "\n".join(rules)

    @staticmethod
    def data_uri(svg: str) -> str:
        """``svg`` as a data URI for a double-quoted CSS ``url()``: only what must be escaped."""
        text = re.sub(r"\s+", " ", re.sub(r">\s+<", "><", svg.strip())).replace(
            '"', "'"
        )
        for char, code in (("%", "%25"), ("#", "%23"), ("<", "%3C"), (">", "%3E")):
            text = text.replace(char, code)
        return f"data:image/svg+xml,{text}"


def main() -> None:
    """Write the copies, or with ``--check`` only say which are out of date."""
    Utf8Console.enable()
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="change nothing")
    blocks = SampleBlocks()
    if parser.parse_args().check:
        stale = blocks.stale()
        for item in stale:
            print(f"out of date: {item}")
        sys.exit(1 if stale else 0)
    for path in blocks.write():
        print(f"updated {path.parent.name}")


if __name__ == "__main__":
    main()
