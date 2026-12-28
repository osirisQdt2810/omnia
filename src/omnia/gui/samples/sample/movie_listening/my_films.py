"""My films (:class:`ShelfWindow`): one picture a film; a press goes straight to its deck."""

from __future__ import annotations

import threading
from collections.abc import Callable, Sequence
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.language.i18n import message_of, t, tr
from omnia.core.system import anki_compat
from omnia.gui.samples.sample.movie_listening.add_film.stills import JPEG
from omnia.gui.samples.sample.movie_listening.add_film.wording import Wording
from omnia.gui.samples.sample.movie_listening.cinema import cinema
from omnia.gui.shell.kit.assets import read_asset
from omnia.gui.shell.kit.maker import MakerLook, MakerWindow, as_data_url

if TYPE_CHECKING:
    from omnia.plugins.samples.sample.movie_listening.add_film.making.draft import (
        FilmDraft,
    )
    from omnia.plugins.samples.sample.movie_listening.add_film.shelf import (
        ShelfService,
        ShelvedFilm,
    )
    from omnia.plugins.samples.sample.movie_listening.add_film.shelf.service import (
        Cover,
    )

logger = get_logger("add_film")


def shelf_look() -> MakerLook:
    """The window's look: the cinema, with its posters."""
    return cinema(
        read_asset(__file__, "web", "posters.css"),
        read_asset(__file__, "web", "posters.js"),
    )


class ShelfWindow(MakerWindow):
    """Shows the films of the collection, and those whose scenes are not added yet.

    Args:
        service: Reads them, has their pictures made, and opens Add a film.
        parent: The window it opens over.
    """

    def __init__(self, service: ShelfService, parent: Any) -> None:
        super().__init__(
            parent,
            title=t("My films", "Phim của tôi"),
            look=shelf_look(),
            handlers={
                "open": self._on_open,
                "go_on": self._on_go_on,
                "drop": self._on_drop,
                "add": lambda _data: self._leave(self._service.add),
            },
            size=(880, 620),
            minimum=(420, 400),
        )
        self._service = service
        self._films: list[ShelvedFilm] = []
        self._covers: Optional[threading.Event] = None

    def look(self) -> None:
        """Read the films again, and show them."""
        if not self._films:
            self.show_state({"step": "look"})
        self._service.read(self._found, self._failed)

    def _found(self, films: Sequence[ShelvedFilm]) -> None:
        if self._gone:
            return
        self._films = list(films)
        self._show()
        self._stop_covers()
        self._covers = self._service.covers(self._films, self._covered)

    def _failed(self, exc: Exception) -> None:
        logger.error("add_film: the films could not be read", exc_info=exc)
        self._show(message_of(exc))

    def _covered(self, name: str, cover: Cover) -> None:
        """The picture of the film ``name`` is ready."""
        shown = (
            {"src": as_data_url(cover, JPEG)}
            if isinstance(cover, bytes)
            else {"wave": list(cover)}
        )
        self.tell("cover", {"name": name, **shown})

    def _show(self, say: str = "") -> None:
        self.show_state(
            {
                "step": "shelf",
                "say": say,
                "waiting": [self._draft(draft) for draft in self._service.waiting()],
                "films": [self._film(film) for film in self._films],
            }
        )

    @staticmethod
    def _draft(draft: FilmDraft) -> dict[str, Any]:
        words = Wording.of(draft.request.film)
        return {
            "name": draft.request.name,
            "said": t(
                "{some}, not added yet",
                "{some}, chưa thêm",
                some=tr(words.count(len(draft.scenes))),
            ),
        }

    @staticmethod
    def _film(film: ShelvedFilm) -> dict[str, Any]:
        words = Wording.of_kind(talk=film.talk)
        length = (
            t("{count} min", "{count} phút", count=round(film.seconds / 60))
            if film.seconds >= 60
            else t("{count} s", "{count} giây", count=round(film.seconds))
        )
        return {
            "name": film.name,
            "deck": film.deck,
            "size": f"{tr(words.count(film.scenes))} · {length}",
            "share": round(film.studied / film.scenes, 3) if film.scenes else 0,
            "studied": t(
                "{done} of {count} studied",
                "đã học {done}/{count}",
                done=film.studied,
                count=film.scenes,
            ),
        }

    # --- where a press leads --------------------------------------------------------------------
    def _on_open(self, data: dict[str, Any]) -> None:
        """Go to the deck of a film, and leave the shelf."""
        name = str(data.get("name"))
        film = next((film for film in self._films if film.name == name), None)
        if film is not None:
            deck = film.deck
            self._leave(lambda: anki_compat.show_deck(deck, leave_review=True))

    def _on_go_on(self, data: dict[str, Any]) -> None:
        name = str(data.get("name"))
        self._leave(lambda: self._service.go_on(name))

    def _on_drop(self, data: dict[str, Any]) -> None:
        self._service.drop(str(data.get("name")))
        self._show()

    def _leave(self, for_what: Callable[[], None]) -> None:
        """Close, then do ``for_what``, once the page's own call is over."""

        def go() -> None:
            self.accept()
            for_what()

        self.later(go)

    # --- closing --------------------------------------------------------------------------------
    def _stop_covers(self) -> None:
        if self._covers is not None:
            self._covers.set()
            self._covers = None

    def done(self, result: int) -> None:
        self._stop_covers()
        super().done(result)
