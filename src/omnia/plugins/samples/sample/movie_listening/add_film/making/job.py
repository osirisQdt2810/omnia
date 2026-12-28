"""The work from a film to its draft (:class:`FilmJob`). Pure; off the Qt thread.

The sound is read once, whole: it says where nobody speaks, a speech model hears it, a subtitle's
times are held against it. Then the lines, the scenes, the clips; and the check is run on the clips
as they will be played. Nothing touches the collection.
"""

from __future__ import annotations

import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from omnia.core.components.logs import get_logger
from omnia.core.intelligence.providers.errors import ProviderError
from omnia.core.intelligence.providers.stt.provider import STTProvider
from omnia.core.intelligence.speech.recordings import (
    SpeechMap,
    SpokenWord,
    WavFile,
)
from omnia.core.language.i18n import Text, text_of
from omnia.core.system.native_runtimes.audio_codec.film import (
    FilmCancelledError,
    FilmClip,
    FilmTool,
    SoundLevels,
    SoundRequest,
)
from omnia.plugins.samples.sample.movie_listening.add_film.checking import (
    ClipSound,
    HeardComparison,
    ModelDoubts,
    SceneReport,
    SubtitleTiming,
)
from omnia.plugins.samples.sample.movie_listening.add_film.hearing import (
    FilmTranscriber,
    Piece,
    PieceCutter,
)
from omnia.plugins.samples.sample.movie_listening.add_film.lines import (
    LineCleaner,
    TranslationPairing,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
    DraftScene,
    FilmDraft,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    FILE,
    MODEL,
    NONE,
    FilmRequest,
    LineSource,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.sources import (
    SourceReader,
)
from omnia.plugins.samples.sample.movie_listening.add_film.scenes import (
    Scene,
    SceneCutter,
)
from omnia.plugins.samples.sample.movie_listening.add_film.translating import (
    LineTranslator,
    SceneNamer,
)
from omnia.plugins.samples.sample.movie_listening.add_film.translating.translator import (
    TextGenerator,
)
from omnia.plugins.samples.sample.movie_listening.scene.fields import FilmLine
from omnia.plugins.samples.sample.movie_listening.scene.writing import (
    QuestionWriter,
    SceneText,
)

logger = get_logger("add_film")

READING = Text("Reading the sound", "Đang đọc âm thanh")
HEARING = Text("The speech model is listening", "Model giọng nói đang nghe")
TIMING = Text("Checking the subtitle's times", "Đang kiểm tra mốc giờ của phụ đề")
TRANSLATING = Text("Writing the Vietnamese lines", "Đang viết các câu tiếng Việt")
NAMING = Text("Writing the titles", "Đang viết tiêu đề")
CUTTING = Text("Cutting the clips", "Đang cắt các đoạn")
ASKING = Text("Writing the questions", "Đang viết câu hỏi")
CHECKING = Text("Checking each clip's sound", "Đang kiểm tra âm thanh từng đoạn")

NO_LINES = Text(
    "No spoken line was found. Check the sound track, or pick another source for the "
    "English lines.",
    "Không tìm thấy câu thoại nào. Hãy kiểm tra track âm thanh, hoặc chọn nguồn khác cho "
    "lời thoại tiếng Anh.",
)
NO_MODEL = Text(
    "Choose a speech model first: it writes the lines when there is no subtitle.",
    "Hãy chọn một model giọng nói trước: nó viết lời thoại khi không có phụ đề.",
)
MOVED = Text(
    "The subtitle was off by about {seconds} s: its times were put right.",
    "Phụ đề lệch khoảng {seconds} giây: các mốc giờ đã được sửa lại.",
)
NOT_COMPARED = Text(
    "The clips were not compared with the subtitle ({reason}): only their sound was checked.",
    "Các đoạn chưa được so với phụ đề ({reason}): chỉ mới kiểm tra âm thanh.",
)
NO_SPEECH_MODEL = Text("no speech model", "chưa có model giọng nói")
SWITCHED_OFF = Text("switched off", "đã tắt")
NO_WORD_TIMES = Text(
    "This speech model gives no times for its words: each line has its own, and the word "
    "being said is marked by estimate.",
    "Model giọng nói này không cho mốc giờ của từng từ: mỗi câu vẫn có mốc giờ riêng, còn "
    "từ đang nói được đánh dấu theo ước lượng.",
)
OTHER_LANGUAGE = Text(
    "The speech model hears “{language}”, not English: is it the right sound track?",
    "Model giọng nói nghe ra “{language}”, không phải tiếng Anh: đã đúng track âm thanh chưa?",
)
NOT_TRANSLATED = Text(
    "The Vietnamese lines could not be written: {error}",
    "Không viết được các câu tiếng Việt: {error}",
)
SOME_NOT_TRANSLATED = Text(
    "{count} lines have no Vietnamese.",
    "{count} câu chưa có tiếng Việt.",
)
NOT_NAMED = Text(
    "No titles were written ({error}): the cards only show their number.",
    "Chưa viết được tiêu đề ({error}): thẻ chỉ hiện số thứ tự.",
)
NOT_ASKED = Text(
    "The questions for the Quiz were not written ({error}). Complete older scenes… writes them "
    "later.",
    "Chưa viết được câu hỏi cho Quiz ({error}). Bổ sung cảnh cũ… sẽ viết sau.",
)
FROM_FILE = "Subtitle: {name}"
FROM_TRACK = "Subtitle inside the film"
FROM_MODEL = "Lines written by {name}"

#: ``(film, check)`` → who writes its questions; None: nobody is to.
Questions = Callable[[str, Callable[[], None]], Optional[QuestionWriter]]
#: Told the stage, how much of it is done, and out of how much (0: not known).
Progress = Callable[[Text, int, int], None]


@dataclass(frozen=True)
class _Sound:
    """The film's sound, from ``begin`` seconds of the film on."""

    wav: WavFile
    speech: SpeechMap
    begin: float


class FilmJob:
    """Makes one film's draft.

    Args:
        request: What to make.
        tool: Reads and cuts the film.
        stt: The speech model, or None: none is set up.
        llm: The text model that translates and names the scenes, or None.
        questions: Who writes the questions about the scenes, given the film and what stops the
            work; None: they are not asked about.
        progress: Told where the work is, on the calling thread.
        pictured: Told the still of the scene at hand once there is one, on the same thread.
        cancelled: Polled all along; True stops the work.
    """

    def __init__(
        self,
        request: FilmRequest,
        tool: FilmTool,
        *,
        stt: Optional[STTProvider] = None,
        llm: Optional[TextGenerator] = None,
        questions: Optional[Questions] = None,
        progress: Progress = lambda _stage, _done, _all: None,
        pictured: Callable[[Path], None] = lambda _still: None,
        cancelled: Callable[[], bool] = lambda: False,
    ) -> None:
        self._request = request
        self._tool = tool
        self._stt = stt
        self._llm = llm
        self._questions = questions
        self._progress = progress
        self._pictured = pictured
        self._cancelled = cancelled

    def run(self) -> FilmDraft:
        """The draft; its folder is deleted when the work fails or is stopped.

        Raises:
            FilmCancelledError: The learner stopped it.
            ProviderError: It cannot go on (no lines, no model, a film that does not read).
        """
        folder = Path(tempfile.mkdtemp(prefix="omnia-film-"))
        draft = FilmDraft(self._request, folder)
        try:
            self._make(draft)
        except BaseException:
            draft.discard()
            raise
        return draft

    def _make(self, draft: FilmDraft) -> None:
        sound = self._read_sound(draft.folder)
        lines, draft.source = self._english(sound, draft.remarks)
        lines = [
            line
            for line in lines
            if self._request.start <= line.start and line.end <= self._request.until
        ]
        if not lines:
            raise ProviderError(NO_LINES)
        lines = self._vietnamese(lines, draft.remarks)
        cutter = SceneCutter.of_talk() if self._request.talk else SceneCutter()
        scenes = cutter.cut(lines, self._request.until)
        scenes = self._named(scenes, draft.remarks)
        clips = self._cut(scenes, draft.folder)
        draft.scenes = self._asked(self._checked(scenes, clips, draft), draft.remarks)
        # Only the clips are kept: the film's sound is 2 MB a minute.
        sound.wav.path.unlink(missing_ok=True)

    # --- the sound and the lines ----------------------------------------------------------
    def _read_sound(self, folder: Path) -> _Sound:
        self._progress(READING, 0, 0)
        request = self._request
        wav = folder / "film.wav"
        levels = self._tool.sounds(
            [
                SoundRequest(
                    request.film.path, wav, request.sound, request.start, request.end
                )
            ]
        )[0]
        return _Sound(WavFile(wav), SpeechMap(levels), request.start)

    def _english(
        self, sound: _Sound, remarks: list[Text]
    ) -> tuple[list[FilmLine], str]:
        """The English lines, in film time, and who wrote them."""
        source = self._request.english
        if source.kind == MODEL:
            return self._heard_lines(sound, remarks)
        lines = self._subtitle(source)
        said = (
            FROM_FILE.format(name=source.path.name)
            if source.kind == FILE and source.path
            else FROM_TRACK
        )
        return self._right_times(lines, sound, remarks), said

    def _heard_lines(
        self, sound: _Sound, remarks: list[Text]
    ) -> tuple[list[FilmLine], str]:
        if self._stt is None:
            raise ProviderError(NO_MODEL)
        ear = self._ear()
        self._progress(HEARING, 0, 0)
        other = self._other_language(sound)
        if other:
            remarks.append(OTHER_LANGUAGE.format(language=other))
        heard = ear.hear(
            sound.wav,
            sound.speech,
            lambda done, total: self._progress(HEARING, done, total),
        )
        if not heard.timed:
            remarks.append(NO_WORD_TIMES)
        lines = [line.moved(sound.begin) for line in LineCleaner().clean(heard.lines)]
        name = self._stt.model or self._stt.name
        return lines, FROM_MODEL.format(name=name)

    def _other_language(self, sound: _Sound) -> str:
        """The language the model hears by itself when it is not English, or ``""``.

        Asked of the piece with the most speech: told "English", a model writes English over
        any language.
        """
        pieces = PieceCutter(longest=30, enough=15).cut(sound.speech)
        if not pieces or self._stt is None:
            return ""
        fullest = max(
            pieces, key=lambda p: sound.speech.share(p.start, p.end) * (p.end - p.start)
        )
        listener = FilmTranscriber(self._stt, language="", check=self._check)
        said = listener.transcribe(sound.wav, fullest).language.strip().lower()
        return "" if not said or said.startswith("en") else said

    def _subtitle(self, source: LineSource) -> list[FilmLine]:
        """One subtitle's lines, cleaned."""
        return SourceReader(self._tool).read(self._request.film.path, source)

    def _right_times(
        self, lines: list[FilmLine], sound: _Sound, remarks: list[Text]
    ) -> list[FilmLine]:
        """The subtitle moved to where its words are heard, when a model can tell."""
        if not self._compares or not lines:
            return lines
        timing = SubtitleTiming()
        near = [
            line.moved(-sound.begin)
            for line in lines
            if sound.begin <= line.start < self._request.until
        ]
        ear = self._ear()
        stretches = timing.stretches(near, sound.speech.length)
        heard = []
        for number, piece in enumerate(stretches, 1):
            transcript = ear.transcribe(sound.wav, piece)
            if ear.has_times(transcript):
                heard.append(
                    [
                        replace(
                            word,
                            start=word.start + sound.begin,
                            end=word.end + sound.begin,
                        )
                        for word in ear.words_of(transcript, piece)
                    ]
                )
            self._progress(TIMING, number, len(stretches))
        fit = timing.fit(lines, heard)
        if not fit.needed:
            return lines
        moved = fit.apply(lines)
        most = max(
            abs(new.start - old.start) for new, old in zip(moved, lines, strict=True)
        )
        if most >= 0.5:
            remarks.append(MOVED.format(seconds=round(most, 1)))
        return moved

    def _vietnamese(self, lines: list[FilmLine], remarks: list[Text]) -> list[FilmLine]:
        source = self._request.vietnamese
        if source.kind == NONE:
            return lines
        if source.kind != MODEL:
            return TranslationPairing().pair(lines, self._subtitle(source))
        try:
            if self._llm is None:
                raise ProviderError(Text("no text model", "chưa có model văn bản"))
            self._progress(TRANSLATING, 0, len(lines))
            lines = LineTranslator(
                self._llm,
                self._request.name,
                talk=self._request.talk,
                check=self._check,
            ).translate(
                lines, lambda done, total: self._progress(TRANSLATING, done, total)
            )
        # A film with no Vietnamese is still a film to learn from: said, not fatal.
        except ProviderError as exc:
            logger.warning("add_film: the lines could not be translated: %s", exc)
            remarks.append(NOT_TRANSLATED.format(error=text_of(exc)))
            return lines
        missing = sum(1 for line in lines if not line.vi)
        if missing:
            remarks.append(SOME_NOT_TRANSLATED.format(count=missing))
        return lines

    def _named(self, scenes: list[Scene], remarks: list[Text]) -> list[Scene]:
        """The scenes with their titles, when a text model is to write them."""
        if not self._request.named or self._llm is None:
            return scenes
        self._progress(NAMING, 0, len(scenes))
        try:
            namer = SceneNamer(
                self._llm,
                self._request.name,
                talk=self._request.talk,
                check=self._check,
            )
            return namer.name(
                scenes, lambda done, total: self._progress(NAMING, done, total)
            )
        # A number is still a name: said, not fatal.
        except ProviderError as exc:
            logger.warning("add_film: the scenes could not be named: %s", exc)
            remarks.append(NOT_NAMED.format(error=text_of(exc)))
            return scenes

    def _asked(self, made: list[DraftScene], remarks: list[Text]) -> list[DraftScene]:
        """The scenes with their questions; only those that will be offered cost a request."""
        if self._questions is None:
            return made
        asked = [scene for scene in made if scene.offered]
        self._progress(ASKING, 0, len(asked))
        try:
            writer = self._questions(self._request.name, self._check)
            if writer is None:
                return made
            written = writer.write(
                [
                    SceneText(
                        tuple(
                            line.moved(-each.scene.start) for line in each.scene.lines
                        ),
                        each.scene.title,
                        each.scene.about,
                    )
                    for each in asked
                ],
                lambda done, total: self._progress(ASKING, done, total),
            )
        # A scene without questions is still a scene: said, not fatal.
        except ProviderError as exc:
            logger.warning("add_film: the questions could not be written: %s", exc)
            remarks.append(NOT_ASKED.format(error=text_of(exc)))
            return made
        by_number = {
            each.number: found for each, found in zip(asked, written, strict=True)
        }
        return [
            replace(each, asked=by_number.get(each.number, each.asked)) for each in made
        ]

    # --- the clips and their check --------------------------------------------------------
    def _cut(self, scenes: Sequence[Scene], folder: Path) -> list[Path]:
        request = self._request
        film_has_picture = request.film.video >= 0
        picture = request.picture if film_has_picture else None
        ending = "webm" if picture else "mp3"
        clips = [
            folder / f"mv-{request.slug}-{int(scene.start):05d}.{ending}"
            for scene in scenes
        ]
        wanted = [
            FilmClip(s.start, s.end, out, out.with_suffix(".jpg"))
            for s, out in zip(scenes, clips, strict=True)
        ]

        def cut(done: int) -> None:
            self._show(clips[done - 1])
            self._progress(CUTTING, done, len(clips))

        self._progress(CUTTING, 0, len(clips))
        self._tool.cut(
            request.film, wanted, track=request.sound, picture=picture, on_done=cut
        )
        return clips

    def _checked(
        self, scenes: Sequence[Scene], clips: Sequence[Path], draft: FilmDraft
    ) -> list[DraftScene]:
        self._progress(CHECKING, 0, len(scenes))
        wavs = [clip.with_suffix(".wav") for clip in clips]
        levels = self._tool.sounds(
            [SoundRequest(clip, wav) for clip, wav in zip(clips, wavs, strict=True)]
        )
        by_model = self._request.english.kind == MODEL
        if not by_model and not self._compares:
            reason = NO_SPEECH_MODEL if self._stt is None else SWITCHED_OFF
            draft.remarks.append(NOT_COMPARED.format(reason=reason))
        checked = []
        for number, (scene, clip, wav, level) in enumerate(
            zip(scenes, clips, wavs, levels, strict=True), 1
        ):
            self._show(clip)
            report = ClipSound().check(scene, level)
            if by_model:
                report = report.adding(ModelDoubts().check(scene.lines))
            elif self._compares and not report.failed:
                scene, report = self._compared(scene, wav, level, report)
            wav.unlink(missing_ok=True)
            checked.append(DraftScene(number, scene, clip, report))
            self._progress(CHECKING, number, len(scenes))
        return checked

    def _compared(
        self, scene: Scene, wav: Path, levels: SoundLevels, report: SceneReport
    ) -> tuple[Scene, SceneReport]:
        """The scene's lines held against what the model hears in its clip."""
        ear = self._ear()
        whole = Piece(0.0, len(levels.whole) * levels.step)
        transcript = ear.transcribe(WavFile(wav), whole)
        timed = ear.has_times(transcript)
        if timed:
            words = ear.words_of(transcript, whole)
        else:
            words = [SpokenWord(text, 0.0, 0.0) for text in transcript.text.split()]
        compared = HeardComparison().compare(
            [line.moved(-scene.start) for line in scene.lines], words, timed=timed
        )
        lines = tuple(line.moved(scene.start) for line in compared.lines)
        return replace(scene, lines=lines), report.without_lines(compared.heard).adding(
            compared.findings
        )

    # --- helpers --------------------------------------------------------------------------
    def _show(self, clip: Path) -> None:
        """Tell the still of the scene whose clip is ``clip``, when it has one."""
        still = clip.with_suffix(".jpg")
        if still.exists():
            self._pictured(still)

    @property
    def _compares(self) -> bool:
        return self._request.compare and self._stt is not None

    def _ear(self) -> FilmTranscriber:
        if self._stt is None:
            raise ProviderError(NO_MODEL)
        return FilmTranscriber(self._stt, check=self._check)

    def _check(self) -> None:
        if self._cancelled():
            raise FilmCancelledError
