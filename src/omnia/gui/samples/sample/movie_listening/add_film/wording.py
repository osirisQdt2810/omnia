"""What the window calls what it makes (:class:`Wording`): a film's scenes, an episode's parts. Pure."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from omnia.core.language.i18n import Text
from omnia.core.system.native_runtimes.audio_codec.film import FilmInfo


@dataclass(frozen=True)
class Wording:
    """The words that differ between a film and a podcast.

    Attributes:
        name: What the file is: the label of its row.
        make: The button that makes the scenes.
        length: How much of it is made, how heavy, and the deck.
        known: How many of them the collection has already.
        found: What the last page says over its list.
        add: The button that adds them.
        added: Said once they are in.
        lost: Asked before they are thrown away.
    """

    name: Text
    make: Text
    length: Text
    known: Text
    found: Text
    add: Text
    added: Text
    lost: Text

    @staticmethod
    def of(film: Optional[FilmInfo]) -> Wording:
        """The words for ``film``: a file with no picture is a podcast; none chosen, a film."""
        return EPISODE if film is not None and film.video < 0 else FILM


FILM = Wording(
    name=Text("Film", "Phim"),
    make=Text("Make the scenes", "Tạo các cảnh"),
    length=Text(
        "{length} of film, at most about {size} MB. Deck: {deck}",
        "{length} phim, nhiều nhất khoảng {size} MB. Deck: {deck}",
    ),
    known=Text(
        "{count} scenes of it are in your collection already: they stay as they are, and "
        "only new ones are added.",
        "{count} cảnh của phim đã có trong bộ sưu tập: chúng được giữ nguyên, chỉ thêm "
        "cảnh mới.",
    ),
    found=Text(
        "Scenes: {count}. Failed the sound check: {failed} (left out unless you tick "
        "them). Look at the lines marked ⚠; you can correct any line after adding.",
        "Số cảnh: {count}. Không qua kiểm tra âm thanh: {failed} (bỏ ra, trừ khi bạn đánh "
        "dấu). Hãy xem các câu có dấu ⚠; bạn sửa được mọi câu sau khi thêm.",
    ),
    add=Text("Add scenes: {count} ({size} MB)", "Thêm cảnh: {count} ({size} MB)"),
    added=Text(
        "Scenes added to “{deck}”: {count}.", "Số cảnh đã thêm vào “{deck}”: {count}."
    ),
    lost=Text(
        "Close and throw these scenes away? None of them has been added.",
        "Đóng và bỏ các cảnh này? Chưa có cảnh nào được thêm.",
    ),
)
EPISODE = Wording(
    name=Text("Episode", "Tập podcast"),
    make=Text("Make the parts", "Tạo các phần"),
    length=Text(
        "{length} of sound, at most about {size} MB. Deck: {deck}",
        "{length} âm thanh, nhiều nhất khoảng {size} MB. Deck: {deck}",
    ),
    known=Text(
        "{count} parts of it are in your collection already: they stay as they are, and "
        "only new ones are added.",
        "{count} phần của tập này đã có trong bộ sưu tập: chúng được giữ nguyên, chỉ thêm "
        "phần mới.",
    ),
    found=Text(
        "Parts: {count}. Failed the sound check: {failed} (left out unless you tick "
        "them). Look at the lines marked ⚠; you can correct any line after adding.",
        "Số phần: {count}. Không qua kiểm tra âm thanh: {failed} (bỏ ra, trừ khi bạn đánh "
        "dấu). Hãy xem các câu có dấu ⚠; bạn sửa được mọi câu sau khi thêm.",
    ),
    add=Text("Add parts: {count} ({size} MB)", "Thêm phần: {count} ({size} MB)"),
    added=Text(
        "Parts added to “{deck}”: {count}.", "Số phần đã thêm vào “{deck}”: {count}."
    ),
    lost=Text(
        "Close and throw these parts away? None of them has been added.",
        "Đóng và bỏ các phần này? Chưa có phần nào được thêm.",
    ),
)
