"""The order a lookup's hits are shown in, and a card's state name (:class:`CardRanking`)."""

from __future__ import annotations

from omnia.plugins.general.word_lookup.domain.lookup_result import LookupCard

# Anki card.type -> a human state name (mirrors display_interval's mapping).
_CARD_STATES = {0: "new", 1: "learning", 2: "review", 3: "relearning"}


class CardRanking:
    """Orders hits so the most likely intended card comes first."""

    @staticmethod
    def rank(cards: list[LookupCard], word: str) -> list[LookupCard]:
        """Order hits so the most likely intended card comes first.

        An exact title match beats a prefix match, which beats a mere substring hit; ties keep their
        original (Anki search) order. Without this a search for "plunge" can surface "plunger" or a
        long example sentence above the actual "plunge" note.

        Args:
            cards: The hits to order.
            word: The looked-up word.

        Returns:
            A new, ranked list.
        """
        needle = word.strip().lower()

        def score(card: LookupCard) -> int:
            title = card.title.strip().lower()
            if title == needle:
                return 0
            # A note whose TITLE is bookkeeping can still be the right card, so an exact match in
            # any single field ranks just behind an exact title match — this is what puts the real
            # "plunge" note above a "surf" note that merely mentions plunge in its synonyms.
            if any(f.text.strip().lower() == needle for f in card.fields):
                return 1
            if title.startswith(needle):
                return 2
            if needle in title:
                return 3
            return 4

        return [
            card
            for _, card in sorted(enumerate(cards), key=lambda p: (score(p[1]), p[0]))
        ]

    @staticmethod
    def card_state(card_type: int) -> str:
        """Map Anki's ``card.type`` to a display state name."""
        return _CARD_STATES.get(int(card_type), "review")
