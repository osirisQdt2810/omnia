"""What the learner has chosen for a film (:class:`FilmForm`): the request, what stands in its way,
and what it will come to. Pure.

Only the film is needed: everything else starts on what the film brings, and on a speech model
when it brings no subtitle.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.language.i18n import t, tr
from omnia.core.language.notes.tables import clock
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo, FilmTrack
from omnia.gui.samples.sample.movie_listening.add_film.options import (
    LineOptions,
    Option,
    Options,
)
from omnia.gui.samples.sample.movie_listening.add_film.part import Estimate, FilmPart
from omnia.gui.samples.sample.movie_listening.add_film.wording import Wording
from omnia.plugins.samples.sample.movie_listening.add_film.config import (
    CLEAR,
    SMALL,
    SOUND,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    MODEL,
    FilmRequest,
    LineSource,
    slug_of,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    VIETNAMESE,
    SourceFinder,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.service import (
        AddFilmService,
    )

#: The rows of choices, by the name the page calls them.
SPEAKING, ENGLISH_ROW, VIETNAMESE_ROW, PICTURE = (
    "sound",
    "english",
    "vietnamese",
    "picture",
)


@dataclass(frozen=True)
class Problem:
    """Why the scenes cannot be made as things are chosen.

    Attributes:
        text: It, in the learner's language.
        row: The row it is about, or ``""``: the film as a whole.
        help: What the button beside it does, or ``""``: there is none.
    """

    text: str
    row: str = ""
    help: str = ""


class FilmForm:
    """The choices for one film.

    Args:
        service: The running feature: its settings, its models, its decks.
        film: The film, as probed.
        name: What it is called to begin with.
    """

    def __init__(self, service: AddFilmService, film: FilmInfo, name: str) -> None:
        self.film = film
        self.name = name
        self.compare = service.settings.compare
        self.part = FilmPart(film.duration)
        self._service = service
        self._speech, self._no_speech = service.speech_model()
        self._text, self._no_text = service.text_model()
        self._deck: dict[str, tuple[str, int]] = {}
        #: The lines of each subtitle read so far.
        self._lines: dict[LineSource, Sequence[FilmLine]] = {}
        found = SourceFinder().find(film)
        self.rows: dict[str, Options] = {
            SPEAKING: self._sounds(film.sounds),
            ENGLISH_ROW: LineOptions.english(found),
            VIETNAMESE_ROW: LineOptions.vietnamese(
                found, translates=self._text is not None
            ),
            PICTURE: Options(
                [
                    Option(SMALL, t("Small video", "Video nhỏ"), "", SMALL),
                    Option(CLEAR, t("Clearer video", "Video rõ hơn"), "", CLEAR),
                    Option(SOUND, t("Sound only", "Chỉ âm thanh"), "", SOUND),
                ],
                service.settings.picture,
            ),
        }

    @staticmethod
    def _sounds(tracks: Sequence[FilmTrack]) -> Options:
        """The sound tracks, an English one chosen when there is one."""
        options = [
            Option(
                str(track.index),
                t("Track {number}", "Track {number}", number=number),
                " ".join(part for part in (track.language, track.title) if part)
                or t("language not said", "không ghi ngôn ngữ"),
                track.index,
            )
            for number, track in enumerate(tracks, 1)
        ]
        english = [s.index for s in tracks if s.language in ("eng", "en")]
        return Options(options, str(english[0]) if english else "")

    # --- the models ---------------------------------------------------------------------------
    @property
    def _speech_name(self) -> str:
        return (self._speech.model or self._speech.name) if self._speech else ""

    @property
    def _text_name(self) -> str:
        if self._text is None:
            return ""
        name = getattr(self._text, "model", "") or getattr(self._text, "name", "")
        return str(name or t("your text model", "model văn bản của bạn"))

    @property
    def models(self) -> tuple[bool, bool]:
        """Whether a speech model, and a text model, are there to work."""
        return self._speech is not None, self._text is not None

    def look_again(self, service: AddFilmService) -> None:
        """Take the models and the decks as ``service`` has them now: the learner has been to
        the settings."""
        self._service = service
        self._speech, self._no_speech = service.speech_model()
        self._text, self._no_text = service.text_model()
        self._deck.clear()

    # --- what is chosen -----------------------------------------------------------------------
    def choose(self, row: str, key: str) -> None:
        """Choose ``key`` in ``row``."""
        if row in self.rows:
            self.rows[row].choose(key)

    def pick(self, row: str, path: Path) -> None:
        """Take the subtitle file at ``path`` in ``row``."""
        options = self.rows.get(row)
        if isinstance(options, LineOptions):
            options.pick(path)

    def take_subtitle(self, path: Path) -> None:
        """Take a subtitle dropped on the window, in the row of its language."""
        vietnamese = SourceFinder.language_of(path) == VIETNAMESE
        self.pick(VIETNAMESE_ROW if vietnamese else ENGLISH_ROW, path)

    @property
    def unread(self) -> Optional[LineSource]:
        """The chosen English subtitle, while nobody has read its lines yet."""
        source = self._english
        if source is None or source.kind == MODEL or source in self._lines:
            return None
        return source

    def heard(self, source: LineSource, lines: Sequence[FilmLine]) -> None:
        """The lines of ``source`` are read: how many scenes they give can be told."""
        self._lines[source] = lines

    @property
    def _english(self) -> Optional[LineSource]:
        source = self.rows[ENGLISH_ROW].value
        return source if isinstance(source, LineSource) else None

    # --- what is asked for ------------------------------------------------------------------------
    def request(self) -> Optional[FilmRequest]:
        """What is chosen now, or None while something is missing."""
        english, vietnamese = self._english, self.rows[VIETNAMESE_ROW].value
        name = " ".join(self.name.split())
        if (
            not self.film.sounds
            or not name
            or english is None
            or not isinstance(vietnamese, LineSource)
        ):
            return None
        settings = self._service.settings
        return FilmRequest(
            film=self.film,
            name=name,
            sound=int(self.rows[SPEAKING].value),
            english=english,
            vietnamese=vietnamese,
            picture=settings.picture_of(str(self.rows[PICTURE].value)),
            start=self.part.start,
            end=self.part.end,
            compare=self.compare,
            named=settings.name_scenes,
        )

    def problem(self) -> Optional[Problem]:
        """What stands in the way, or None."""
        if not self.film.sounds:
            return Problem(
                t("This file has no sound.", "File này không có âm thanh."),
            )
        wrong = self.part.problem()
        if wrong:
            return Problem(wrong, "part")
        if not " ".join(self.name.split()):
            return Problem(t("Give it a name.", "Hãy đặt tên."), "name")
        english, vietnamese = self._english, self.rows[VIETNAMESE_ROW].value
        if english is not None and english.kind == MODEL and self._speech is None:
            return Problem(
                t(
                    "Writing the lines needs a speech model: {reason}",
                    "Để viết lời thoại, cần một model giọng nói: {reason}",
                    reason=self._no_speech,
                ),
                ENGLISH_ROW,
                "settings",
            )
        if vietnamese.kind == MODEL and self._text is None:
            return Problem(
                t(
                    "Translating needs a text model: {reason}",
                    "Để dịch, cần một model văn bản: {reason}",
                    reason=self._no_text,
                ),
                VIETNAMESE_ROW,
                "settings",
            )
        return None

    # --- what the page draws ----------------------------------------------------------------------
    def payload(self) -> dict[str, Any]:
        """The step's state."""
        words, problem = Wording.of(self.film), self.problem()
        talk = self.film.video < 0
        lines = self._lines.get(self._english) if self._english else None
        estimate = Estimate(self.part, talk=talk, lines=lines)
        deck, known = self._where()
        part = self.part.payload()
        part["said"] = (
            tr(words.whole)
            if part["whole"]
            else t("{length} of it", "{length}", length=part["length"])
        )
        ready = problem is None and self.request() is not None
        about = ""
        if ready:
            some = words.count(estimate.scenes)
            about = tr(words.about.format(some=some, deck="{deck}"))
            if estimate.scenes == 0:
                problem, ready = self._silent(), False
        return {
            "name": self.name,
            "talk": talk,
            "told": self._told(),
            "part": part,
            "rows": self._rows(lines, estimate, talk=talk),
            "problem": vars(problem) if problem else None,
            "about": about if ready else "",
            "deck": deck,
            "known": (
                tr(words.known.format(some=words.count(known)))
                if known and ready
                else ""
            ),
            "make": tr(words.make),
            "other": tr(words.other),
            "ready": ready,
        }

    @staticmethod
    def _silent() -> Problem:
        """Said when the subtitle has no line in the part chosen."""
        return Problem(
            t(
                "The subtitle has no line in this part.",
                "Phụ đề không có câu nào trong đoạn này.",
            ),
            "part",
        )

    def _told(self) -> str:
        """How long the film is, and what is heard in it."""
        length, sounds = clock(self.film.duration, tenths=False), self.film.sounds
        if not sounds:
            return length
        if len(sounds) > 1:
            return t(
                "{length} · {count} sound tracks",
                "{length} · {count} track âm thanh",
                length=length,
                count=len(sounds),
            )
        if sounds[0].language in ("eng", "en"):
            return t(
                "{length} · one sound track, English",
                "{length} · một track âm thanh, tiếng Anh",
                length=length,
            )
        return t(
            "{length} · one sound track", "{length} · một track âm thanh", length=length
        )

    def _rows(
        self, lines: Optional[Sequence[FilmLine]], estimate: Estimate, *, talk: bool
    ) -> list[dict[str, Any]]:
        """The rows of choices there are for this film."""
        rows = []
        if len(self.rows[SPEAKING]) > 1:
            rows.append(
                {
                    "name": SPEAKING,
                    "title": t("Sound track", "Track âm thanh"),
                    **self.rows[SPEAKING].payload(),
                }
            )
        pick = {
            "name": t("A file…", "Một file…"),
            "hint": t(".srt or .vtt", ".srt hoặc .vtt"),
        }
        english = self.rows[ENGLISH_ROW]
        hints = {
            MODEL: self._speech_name
            or t("no speech model yet", "chưa có model giọng nói")
        }
        if lines is not None and self._english is not None:
            hints[english.chosen] = self._counted(english, len(lines))
        by_subtitle = isinstance(english, LineOptions) and english.by_subtitle
        rows.append(
            {
                "name": ENGLISH_ROW,
                "title": t("English lines", "Lời thoại tiếng Anh"),
                "pick": pick,
                **english.payload(hints),
                # Said only where a subtitle is used: a model's own lines are heard already.
                "tick": (
                    {
                        "text": t(
                            "The speech model also compares them with the sound",
                            "Model giọng nói cũng so chúng với âm thanh",
                        ),
                        "on": self.compare and self._speech is not None,
                        "off": self._speech is None,
                        "why": "" if self._speech is not None else self._no_speech,
                    }
                    if by_subtitle
                    else None
                ),
            }
        )
        rows.append(
            {
                "name": VIETNAMESE_ROW,
                "title": t("Vietnamese", "Tiếng Việt"),
                "pick": pick,
                **self.rows[VIETNAMESE_ROW].payload(
                    {
                        MODEL: self._text_name
                        or t("no text model yet", "chưa có model văn bản")
                    }
                ),
            }
        )
        # A podcast has no picture to choose.
        if not talk:
            weights = {
                key: t(
                    "at most {size} MB",
                    "nhiều nhất {size} MB",
                    size=estimate.megabytes(key),
                )
                for key in (SMALL, CLEAR, SOUND)
            }
            rows.append(
                {
                    "name": PICTURE,
                    "title": t("Picture", "Hình"),
                    **self.rows[PICTURE].payload(weights),
                }
            )
        return rows

    @staticmethod
    def _counted(options: Options, count: int) -> str:
        """The chosen subtitle's own name, with how many lines it has."""
        shown = options.payload()["options"]
        name = next(o["hint"] for o in shown if o["key"] == options.chosen)
        return t(
            "{name} · {count} lines", "{name} · {count} câu", name=name, count=count
        )

    def _where(self) -> tuple[str, int]:
        """The deck the scenes go to, and how many of them it has already. The collection is
        asked once for each name."""
        name = " ".join(self.name.split())
        if name not in self._deck:
            self._deck[name] = (
                (self._service.deck(name), self._service.known(slug_of(name)))
                if name
                else ("", 0)
            )
        return self._deck[name]
