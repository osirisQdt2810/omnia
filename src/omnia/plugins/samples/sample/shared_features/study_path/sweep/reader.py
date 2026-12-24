"""The collection as one sweep sees it: :class:`PathReader`.

One SQL read of every card of the note types Study Path is on (with its note's tags, sort field
and note type), two of Anki's own searches for the secure cards (one per bar, measured in the
backend), one search for our marks outside them, the deck names, and the review days for the
streak. Nothing is written. Runs on the collection thread; the cost is linear in the cards.

Custom data is read from the card's ``data`` column, where Anki keeps it as a JSON string under
``cd`` (checked against Anki 25.09's card data); reading it here spares loading every card.
"""

from __future__ import annotations

import json
from collections.abc import Collection, Mapping, Sequence
from typing import Any, Optional

from omnia.core.components.logs import get_logger
from omnia.core.components.services import CardHolds
from omnia.core.system import anki_compat
from omnia.plugins.samples.sample.shared_features.study_path.rules import (
    MARK_KEY,
    OWNER,
    PathCard,
    PathSnapshot,
    PathThresholds,
    Role,
    RoleMap,
    SecureBar,
)
from omnia.plugins.samples.sample.shared_features.study_path.topics import (
    TopicParser,
    TopicPath,
)

logger = get_logger("study_path")

#: How far back the streak looks.
STREAK_DAYS = 400

_SECS_PER_DAY = 86_400
_REVIEW = 2


class PathReader:
    """Reads one :class:`~omnia.plugins.samples.sample.shared_features.study_path.rules.PathSnapshot`.

    Args:
        roles: Which card plays which role.
        parser: Reads the topics of a note's tags.
        rules: The secure bars.
        holds: The card holds declared now (who else holds a card).
    """

    def __init__(
        self,
        roles: RoleMap,
        parser: TopicParser,
        rules: PathThresholds,
        holds: CardHolds,
    ) -> None:
        self._roles = roles
        self._parser = parser
        self._rules = rules
        self._holds = holds

    @staticmethod
    def note_types(
        col: Any, names: Collection[str]
    ) -> dict[str, tuple[int, list[str]]]:
        """Each of ``names`` the collection has: its id and card template names by ord."""
        found: dict[str, tuple[int, list[str]]] = {}
        for name in names:
            model = col.models.by_name(name)
            if model is None:
                continue
            templates = sorted(model["tmpls"], key=lambda t: int(t.get("ord", 0) or 0))
            found[name] = (int(model["id"]), [str(t["name"]) for t in templates])
        return found

    def read(self, col: Any, *, strays: bool = True) -> PathSnapshot:
        """Read the collection now (an empty snapshot when no card plays a role).

        Args:
            col: The collection.
            strays: Look for our marks outside these note types too (a round's first path
                only: one search finds them for every path).
        """
        mids = sorted(self._roles.note_type_ids())
        fsrs = anki_compat.fsrs_enabled(col)
        today = anki_compat.collection_today(col)
        if not mids:
            found = self._strays(col, ()) if strays else ()
            return PathSnapshot(today=today, fsrs=fsrs, strays=found)
        scope = " OR ".join(f"mid:{mid}" for mid in mids)
        secure = {
            Role.LEARN: self._secure(col, self._rules.learn, scope, fsrs),
            Role.PRACTICE: self._secure(col, self._rules.practice, scope, fsrs),
        }
        cutoff = int(getattr(col.sched, "day_cutoff", 0) or 0)
        cards = tuple(self._cards(col, mids, secure, DueLine(today, cutoff)))
        decks = dict(anki_compat.deck_names(col))
        filtered = frozenset(
            row["id"] for row in anki_compat.deck_tree_rows(col) if row["filtered"]
        )
        homes = {card.home_deck_id for card in cards}
        days, today_count = self._reviews(col, mids, today)
        return PathSnapshot(
            cards=cards,
            strays=(
                self._strays(col, {card.card_id for card in cards}) if strays else ()
            ),
            decks=decks,
            filtered_decks=filtered,
            presets=self._presets(col, homes - filtered),
            today=today,
            fsrs=fsrs,
            review_days=days,
            reviews_today=today_count,
        )

    # --- the cards ---------------------------------------------------------------------
    def _cards(
        self,
        col: Any,
        mids: Sequence[int],
        secure: Mapping[Role, frozenset[int]],
        due: DueLine,
    ) -> list[PathCard]:
        marks = ",".join("?" * len(mids))
        rows = col.db.all(
            "select c.id, c.nid, c.ord, c.did, c.odid, c.type, c.queue, c.reps, c.due, "
            "c.data, n.mid, n.tags, n.sfld from cards c join notes n on n.id = c.nid "
            f"where n.mid in ({marks})",
            *mids,
        )
        cards = []
        for (
            cid,
            nid,
            ord_,
            did,
            odid,
            ctype,
            queue,
            reps,
            due_at,
            data,
            mid,
            tags,
            sfld,
        ) in rows:
            role = self._roles.role(int(mid), int(ord_))
            custom = custom_data(data)
            bar = Role.LEARN if role is Role.LEARN else Role.PRACTICE
            cards.append(
                PathCard(
                    card_id=int(cid),
                    note_id=int(nid),
                    note_type_id=int(mid),
                    ord=int(ord_),
                    role=role,
                    home_deck_id=int(odid or did),
                    filtered=bool(odid),
                    ctype=int(ctype),
                    queue=int(queue),
                    reps=int(reps),
                    position=int(due_at) if int(ctype) == 0 else None,
                    custom=custom,
                    topics=TopicPath.leaves(self._parser.parse(str(tags or ""))),
                    secure=int(ctype) == _REVIEW and int(cid) in secure[bar],
                    held_elsewhere=self._holds.held_by_others(custom, OWNER),
                    sort_text=str(sfld or ""),
                    template=self._roles.template(int(mid), int(ord_)),
                    due_today=due.reached(int(queue), int(due_at)),
                )
            )
        return cards

    @staticmethod
    def _secure(col: Any, bar: SecureBar, scope: str, fsrs: bool) -> frozenset[int]:
        """The ids the bar's search finds; an Anki that cannot search it falls back to the
        interval (logged), as without FSRS."""
        try:
            return frozenset(
                anki_compat.find_card_ids(bar.search(scope, fsrs=fsrs), col)
            )
        except (
            Exception
        ):  # an older Anki without prop:s / prop:r: the interval stands in
            if not fsrs:
                raise
            logger.warning("study_path: the secure search failed; using the interval")
            return frozenset(
                anki_compat.find_card_ids(bar.search(scope, fsrs=False), col)
            )

    def _strays(self, col: Any, in_scope: Collection[int]) -> tuple[PathCard, ...]:
        """Cards with our mark outside the note types in play."""
        ids = [
            cid
            for cid in anki_compat.find_card_ids(f"has-cd:{MARK_KEY}", col)
            if cid not in in_scope
        ]
        if not ids:
            return ()
        rows = col.db.all(
            f"select id, nid, queue, type, data from cards where id in ({','.join(map(str, ids))})"
        )
        strays = []
        for cid, nid, queue, ctype, data in rows:
            custom = custom_data(data)
            strays.append(
                PathCard(
                    card_id=int(cid),
                    note_id=int(nid),
                    queue=int(queue),
                    ctype=int(ctype),
                    custom=custom,
                    held_elsewhere=self._holds.held_by_others(custom, OWNER),
                )
            )
        return tuple(strays)

    # --- decks and days ----------------------------------------------------------------
    @staticmethod
    def _presets(col: Any, deck_ids: Collection[int]) -> dict[int, str]:
        presets = {}
        for deck_id in deck_ids:
            try:
                basics = anki_compat.deck_option_basics(deck_id, col)
            except Exception:  # a deck deleted meanwhile: no preset to compare
                logger.exception(
                    "study_path: could not read deck %s's options", deck_id
                )
                continue
            if not basics.get("filtered"):
                presets[deck_id] = str(basics.get("preset", ""))
        return presets

    @staticmethod
    def _reviews(
        col: Any, mids: Sequence[int], today: int
    ) -> tuple[frozenset[int], int]:
        """The collection days with an answer on these note types, and today's answers."""
        cutoff = int(getattr(col.sched, "day_cutoff", 0) or 0)
        if not cutoff:
            return frozenset(), 0
        marks = ",".join("?" * len(mids))
        since = (cutoff - STREAK_DAYS * _SECS_PER_DAY) * 1000
        join = (
            "from revlog r join cards c on c.id = r.cid join notes n on n.id = c.nid "
            f"where n.mid in ({marks}) and r.ease > 0 and r.id > ?"
        )
        rows = col.db.list(
            f"select distinct cast((? - r.id / 1000) / {_SECS_PER_DAY} as int) {join}",
            cutoff,
            *mids,
            since,
        )
        days = frozenset(today - int(ago) for ago in rows if int(ago) >= 0)
        count = col.db.scalar(
            f"select count() {join}", *mids, (cutoff - _SECS_PER_DAY) * 1000
        )
        return days, int(count or 0)


class DueLine:
    """Whether a card is due by the end of today, from its queue and ``due`` column.

    A review or day-learning card's ``due`` is a collection day; an intraday learning card's
    is a time in seconds, due before the day's cutoff. A suspended, buried or new card is not
    due.

    Args:
        today: The collection's day number.
        cutoff: When the collection's day ends, in epoch seconds (0: unknown, none is due
            from the learning queue).
    """

    _LEARNING = 1
    _DAY_QUEUES = (2, 3)

    def __init__(self, today: int, cutoff: int) -> None:
        self._today = today
        self._cutoff = cutoff

    def reached(self, queue: int, due: int) -> bool:
        """Whether a card in ``queue`` with ``due`` is due by the end of today."""
        if queue in self._DAY_QUEUES:
            return due <= self._today
        if queue == self._LEARNING:
            return bool(self._cutoff) and due < self._cutoff
        return False


def custom_data(data: Optional[str]) -> dict[str, Any]:
    """A card's custom data from its ``data`` column (``{}`` when there is none)."""
    if not data:
        return {}
    try:
        outer = json.loads(data)
        inner = outer.get("cd", "") if isinstance(outer, dict) else ""
        value = json.loads(inner) if inner else {}
    except (TypeError, ValueError):
        return {}
    return value if isinstance(value, dict) else {}
