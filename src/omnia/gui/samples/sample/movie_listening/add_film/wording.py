"""What the window calls what it makes (:class:`Wording`): a film's scenes, an episode's parts, and
the steps of the work on them. Pure."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo
from omnia.gui.shell.kit.maker.plan import WorkPlan, WorkStep
from omnia.plugins.samples.sample.movie_listening.add_film.making.job import (
    ASKING,
    CHECKING,
    CUTTING,
    HEARING,
    NAMING,
    READING,
    TIMING,
    TRANSLATING,
)
from omnia.plugins.samples.sample.movie_listening.add_film.making.request import (
    MODEL,
    FilmRequest,
)


@dataclass(frozen=True)
class Wording:
    """The words that differ between a film and a podcast.

    Attributes:
        one: One of what is made, and ``many``: ``{count}`` of them.
        whole: All of the file, said of the part.
        make: The button that makes them.
        about: How many there will be, and in which deck.
        known: How many of them the collection has already.
        found: What stands over the sheet: how many there are, how many of them to look at.
        fine: The same when there is nothing to look at.
        failed: How many failed the sound check, and what that means.
        press: What pressing one does.
        add: The button that adds them.
        added: Said once they are in.
        waits: Said when the window closes before they are added.
        other: The button that starts over with another file.
        cutting: Said while clip ``{at}`` of ``{total}`` is cut.
        checking: Said while its sound is checked.
        cut: What the step that cuts them is called.
    """

    one: Text
    many: Text
    whole: Text
    make: Text
    about: Text
    known: Text
    found: Text
    fine: Text
    failed: Text
    press: Text
    add: Text
    added: Text
    waits: Text
    other: Text
    cutting: Text
    checking: Text
    cut: Text

    @staticmethod
    def of(film: Optional[FilmInfo]) -> Wording:
        """The words for ``film``: a file with no picture is a podcast; none chosen, a film."""
        return Wording.of_kind(talk=film is not None and film.video < 0)

    @staticmethod
    def of_kind(*, talk: bool) -> Wording:
        """The words for a podcast (``talk``), or a film's."""
        return EPISODE if talk else FILM

    def count(self, number: int) -> Text:
        """``number`` of what is made, in words."""
        return self.one if number == 1 else self.many.format(count=number)

    def plan(self, request: FilmRequest, *, writes: bool, asks: bool) -> WorkPlan:
        """The steps the work on ``request`` takes, each about as long as its weight says.

        ``writes``: a text model is there. ``asks``: somebody writes questions.
        """
        steps = [
            WorkStep(
                Text("Lines", "Lời thoại"),
                (READING, HEARING, TIMING),
                4 if request.english.kind == MODEL else 2,
            )
        ]
        if writes and request.vietnamese.kind == MODEL:
            steps.append(WorkStep(Text("Vietnamese", "Tiếng Việt"), (TRANSLATING,), 3))
        if writes and request.named:
            steps.append(WorkStep(Text("Titles", "Tiêu đề"), (NAMING,)))
        steps.append(
            WorkStep(self.cut, (CUTTING,), 1 if request.picture is None else 4)
        )
        steps.append(WorkStep(Text("Sound check", "Kiểm tra âm thanh"), (CHECKING,), 2))
        if asks:
            steps.append(WorkStep(Text("Questions", "Câu hỏi"), (ASKING,), 2))
        return WorkPlan(steps, {CUTTING: self.cutting, CHECKING: self.checking})


FILM = Wording(
    one=Text("1 scene", "1 cảnh"),
    many=Text("{count} scenes", "{count} cảnh"),
    whole=Text("the whole film", "cả phim"),
    make=Text("Make the scenes", "Tạo các cảnh"),
    about=Text("About {some} in the deck {deck}", "Khoảng {some} trong deck {deck}"),
    known=Text(
        "{some} of this film are in your collection already: they stay as they are, and "
        "only new ones are added.",
        "{some} của phim đã có trong bộ sưu tập: chúng được giữ nguyên, chỉ thêm cảnh mới.",
    ),
    found=Text("{some}, {look} to look at", "{some}, {look} cần xem lại"),
    fine=Text("{some}, all of them fine", "{some}, tất cả đều ổn"),
    failed=Text(
        "Failed the sound check: {failed}. They are left out unless you tick them.",
        "Không qua kiểm tra âm thanh: {failed}. Chúng được bỏ ra, trừ khi bạn đánh dấu.",
    ),
    press=Text(
        "Press a scene to play it and see its lines. You can correct any line after adding.",
        "Bấm một cảnh để phát và xem lời thoại. Bạn sửa được mọi câu sau khi thêm.",
    ),
    add=Text("Add {some} · {size} MB", "Thêm {some} · {size} MB"),
    added=Text(
        "Scenes added to “{deck}”: {count}.", "Số cảnh đã thêm vào “{deck}”: {count}."
    ),
    waits=Text(
        "The scenes are not added yet: they wait on My films until Anki closes.",
        "Các cảnh chưa được thêm: chúng chờ ở Phim của tôi cho tới khi đóng Anki.",
    ),
    other=Text("Another film", "Phim khác"),
    cutting=Text("Cutting scene {at} of {total}", "Đang cắt cảnh {at}/{total}"),
    checking=Text(
        "Checking the sound of scene {at} of {total}",
        "Đang kiểm tra âm thanh cảnh {at}/{total}",
    ),
    cut=Text("Scenes", "Cảnh"),
)
EPISODE = Wording(
    one=Text("1 part", "1 phần"),
    many=Text("{count} parts", "{count} phần"),
    whole=Text("the whole episode", "cả tập"),
    make=Text("Make the parts", "Tạo các phần"),
    about=Text("About {some} in the deck {deck}", "Khoảng {some} trong deck {deck}"),
    known=Text(
        "{some} of this episode are in your collection already: they stay as they are, "
        "and only new ones are added.",
        "{some} của tập này đã có trong bộ sưu tập: chúng được giữ nguyên, chỉ thêm phần mới.",
    ),
    found=Text("{some}, {look} to look at", "{some}, {look} cần xem lại"),
    fine=Text("{some}, all of them fine", "{some}, tất cả đều ổn"),
    failed=Text(
        "Failed the sound check: {failed}. They are left out unless you tick them.",
        "Không qua kiểm tra âm thanh: {failed}. Chúng được bỏ ra, trừ khi bạn đánh dấu.",
    ),
    press=Text(
        "Press a part to play it and see its lines. You can correct any line after adding.",
        "Bấm một phần để phát và xem lời thoại. Bạn sửa được mọi câu sau khi thêm.",
    ),
    add=Text("Add {some} · {size} MB", "Thêm {some} · {size} MB"),
    added=Text(
        "Parts added to “{deck}”: {count}.", "Số phần đã thêm vào “{deck}”: {count}."
    ),
    waits=Text(
        "The parts are not added yet: they wait on My films until Anki closes.",
        "Các phần chưa được thêm: chúng chờ ở Phim của tôi cho tới khi đóng Anki.",
    ),
    other=Text("Another episode", "Tập khác"),
    cutting=Text("Cutting part {at} of {total}", "Đang cắt phần {at}/{total}"),
    checking=Text(
        "Checking the sound of part {at} of {total}",
        "Đang kiểm tra âm thanh phần {at}/{total}",
    ),
    cut=Text("Parts", "Phần"),
)
