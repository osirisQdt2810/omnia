"""The only part of Word Lookup that touches the collection: notes and cards read for a lookup."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.system import anki_compat
from omnia.plugins.general.word_lookup.config import LookupProfile, WordLookupSettings
from omnia.plugins.general.word_lookup.search import (
    CardRanking,
    FieldTriage,
    LookupCard,
    LookupField,
    LookupQuery,
)
from omnia.plugins.general.word_lookup.server.payloads import LookupPayloads
from omnia.plugins.general.word_lookup.sources.regeneration import (
    RegenerationGateway,
)

if TYPE_CHECKING:
    from omnia.plugins.general.word_lookup.server import LookupService

logger = get_logger("word_lookup")


class CollectionReader:
    """Searches the collection for a word, and reads a note back after a regeneration.

    Runs on the Qt main thread when it reads the collection (the service marshals lookups there;
    :meth:`stored_fields` hops over itself). Settings are read through the callable on every
    request, so a profile saved from a clipper applies to the very next lookup.
    """

    def __init__(
        self,
        settings: Callable[[], WordLookupSettings],
        service: Callable[[], Optional[LookupService]],
    ) -> None:
        """Args:
        settings: The plugin's current settings (read-through).
        service: The running lookup service, for its main-thread hop; ``None`` when it is not
            running (tests and headless runs read inline).
        """
        self._settings = settings
        self._service = service

    def lookup(self, word: str, client: str = "") -> dict[str, Any]:
        """Search the collection for ``word`` and return a display-ready payload.

        Runs on the Qt main thread (the service marshals it there) because it reads the
        collection. Never raises for an ordinary miss — a word that is simply not in the
        collection is a successful lookup with no cards.

        Args:
            word: The word/phrase the clipper captured.
            client: Which clipper asked, so it gets its own profile. ``""`` (an older build
                that sends none) resolves to the settings saved before profiles existed.

        Returns:
            ``{"word", "found", "truncated", "can_regenerate", "regenerate_reason",
            "cards": [...]}`` where each card carries its title, triaged fields, deck, tags and
            scheduling state. ``regenerate_reason`` is why ``can_regenerate`` is false, so a
            client renders one message per cause instead of guessing at the commoner one.
        """
        profile = self._settings().profile_for(client)
        gateway = RegenerationGateway.resolve()
        reason = gateway.regenerate_reason()
        query = LookupQuery.build(
            word,
            tuple(profile.note_types),
            dict(profile.search_fields),
            match_word_forms=bool(profile.match_word_forms),
        )
        note_ids = anki_compat.find_note_ids(self._search(query)) if query else []
        limit = max(1, int(profile.max_results))
        cards: list[LookupCard] = []
        for nid in note_ids[
            : limit * 3
        ]:  # over-read a little so ranking has room to reorder
            card = self.card_for_note(nid, profile, word)
            if card is not None:
                cards.append(card)
        ranked = CardRanking.rank(cards, word)[:limit]
        return {
            "word": word,
            "found": bool(ranked),
            "truncated": len(note_ids) > limit,
            "can_regenerate": not reason,
            "regenerate_reason": reason,
            "cards": [
                LookupPayloads.card(
                    card,
                    gateway.field_states(card.note_id, [f.name for f in card.fields]),
                )
                for card in ranked
            ],
        }

    def card_for_note(
        self, nid: int, profile: LookupProfile, word: str = ""
    ) -> Optional[LookupCard]:
        """Build one :class:`LookupCard` from a note id, or ``None`` if it can't be read.

        Best-effort per note: a note deleted between the search and this read, or an
        unexpected shape, is skipped rather than failing the whole lookup.
        """
        try:
            note = anki_compat.get_note(nid)
            note_type = self._note_type_name(
                note
            )  # needed for the per-note-type field list
            # items() preserves the NOTE TYPE's field order, which the triage uses as its
            # relevance signal — never sort or re-key this.
            ordered = [(name, str(value)) for name, value in note.items()]
            title, fields = FieldTriage.triage(
                ordered,
                word=word,
                max_fields=int(profile.max_fields),
                hidden=tuple(profile.hidden_fields),
                # An explicit per-note-type list wins over the automatic pick.
                only=tuple(profile.display_fields.get(note_type, [])),
            )
            first_card = self._first_card(note)
            return LookupCard(
                note_id=int(nid),
                note_type=note_type,
                deck=self._deck_name(first_card),
                title=title or str(nid),
                fields=tuple(fields),
                tags=tuple(getattr(note, "tags", []) or []),
                state=CardRanking.card_state(getattr(first_card, "type", 2) or 0),
                interval_days=int(getattr(first_card, "ivl", 0) or 0),
                reps=int(getattr(first_card, "reps", 0) or 0),
                lapses=int(getattr(first_card, "lapses", 0) or 0),
            )
        except Exception:
            logger.exception("word_lookup: could not read note %s", nid)
            return None

    def stored_fields(self, note_id: int) -> dict[str, LookupField]:
        """The note's fields as STORED, keyed by name and cleaned the way ``/lookup`` cleans.

        Read AFTER generating, so what the clipper renders is what the note now holds — not
        what the generator believed it wrote. Marshalled onto the Qt main thread through the
        service (a collection read), and empty when the note has since been deleted.

        NEVER raises. By the time this runs the note has already been rewritten and the
        provider budget has already been spent, so a read-back that cannot get the main thread
        inside the READ path's 5 s budget (a sync, the Browser opening) must not turn a finished,
        paid-for generation into a 503 the clients render as "Smart Notes is not available right
        now". An empty map degrades to what the generator reported (see
        :meth:`LookupPayloads.outcome`), so every outcome still reaches the client.
        """

        def read() -> dict[str, LookupField]:
            note = anki_compat.get_note_or_none(int(note_id))
            if note is None:
                return {}
            return {
                name: LookupField.from_raw(name, str(value))
                for name, value in note.items()
            }

        service = self._service()
        if service is None:
            return read()
        try:
            return service.call_on_main(read)
        except Exception:
            logger.exception(
                "word_lookup: could not read note %s back after generating", note_id
            )
            return {}

    @staticmethod
    def media_dir() -> str:
        """The collection's media folder, or ``""`` when there is no collection.

        Read lazily rather than captured at enable time: a profile switch swaps the collection
        underneath us, and a path captured once would serve the previous profile's media.
        """
        try:
            from aqt import mw

            return str(mw.col.media.dir()) if mw and mw.col else ""
        except Exception:
            return ""

    @staticmethod
    def _search(query: LookupQuery) -> Any:
        """``query`` as Anki's ``SearchNode``, so Anki escapes the selection and the note types.

        The word goes in as ``literal_text`` and a note type as ``note``: a ``"``, ``*``, ``_``,
        ``:``, ``(``, ``)``, ``-`` or backslash then matches itself, where a hand-built string
        broke the search (``"``: ``SearchError``) or quietly searched something else (``a:b``
        searched a field called ``a``). A field-limited match is the one clause Anki cannot
        write, so it arrives as text from :meth:`LookupQuery.field_clause`, which says why.
        """
        from anki.collection import SearchNode

        joiner = SearchNode.Group.Joiner

        def joined(nodes: list[Any], how: Any) -> Any:
            if len(nodes) == 1:
                return nodes[0]
            return SearchNode(group=SearchNode.Group(nodes=nodes, joiner=how))

        word = SearchNode(literal_text=query.word)
        clauses = []
        for scope in query.scopes:
            match = word
            if scope.fields:
                fields = [
                    SearchNode(parsable_text=query.field_clause(name))
                    for name in scope.fields
                ]
                match = joined(fields, joiner.OR)
            clauses.append(
                joined([SearchNode(note=scope.note_type), match], joiner.AND)
            )
        return joined(clauses, joiner.OR) if clauses else word

    @staticmethod
    def _note_type_name(note: Any) -> str:
        """The note's note-type name (best-effort across Anki versions)."""
        try:
            model = note.note_type()
        except Exception:
            return ""
        return str((model or {}).get("name", ""))

    @staticmethod
    def _first_card(note: Any) -> Any:
        """The note's first card, or ``None`` (a note always has one in practice)."""
        try:
            cards = note.cards()
        except Exception:
            return None
        return cards[0] if cards else None

    @staticmethod
    def _deck_name(card: Any) -> str:
        """The card's deck name, or ``""`` when it can't be resolved."""
        if card is None:
            return ""
        try:
            col = anki_compat.main_window().col
            return str(col.decks.name(card.did))
        except Exception:
            return ""
