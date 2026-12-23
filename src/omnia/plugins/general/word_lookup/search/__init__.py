"""Word Lookup's search: build the search, clean field HTML, and triage which fields to show.

No ``aqt``/``anki`` imports — every class here is a plain transformation over data the glue
layer read from the collection, so the whole ranking/triage behaviour unit-tests headless.

The hard problem this module solves is **field triage**. A real vocabulary note type can carry
~35 fields (``Word``, ``Word (ipa)``, ``Definition``, ``Meaning (vi)``, ``Example 1``,
``Example 1 (audio)``, ``Synonyms``, ``Image``, …), most of them empty on any given note, with
values that are raw HTML containing ``[sound:x.mp3]``, ``<img src="y.jpg">`` and cloze markup.
Dumping every field is unreadable, and hardcoding field names would only ever fit one user's
collection. So the rules here are generic and ordering-driven (:class:`FieldTriage`):

* the note type's own field ORDER is the relevance signal — Anki authors put the headword and
  the meaning first — so the first non-empty field becomes the title and the rest follow in
  order, capped;
* a field with nothing in it is KEPT but sinks to the bottom, so the cap never spends a slot on
  a blank before a field that has something to show (a client needs to SEE a blank field to
  offer generating it — that is the field most worth generating);
* fields that are only media become compact badges rather than walls of markup.

- ``query``: :class:`LookupQuery` and :class:`LookupScope`, what a lookup searches for.
- ``field_text``: :class:`FieldText`, one field's markup read as text and media.
- ``result``: :class:`LookupField`, :class:`LookupCard`, :class:`LookupResult`.
- ``field_triage``: :class:`FieldTriage`, the title and the fields worth showing.
- ``card_ranking``: :class:`CardRanking`, the order hits are shown in.

Pure: no ``aqt``/``anki`` import.
"""

from omnia.plugins.general.word_lookup.search.card_ranking import CardRanking
from omnia.plugins.general.word_lookup.search.field_text import (
    KIND_AUDIO,
    KIND_IMAGE,
    KIND_TEXT,
    FieldText,
)
from omnia.plugins.general.word_lookup.search.field_triage import FieldTriage
from omnia.plugins.general.word_lookup.search.query import LookupQuery, LookupScope
from omnia.plugins.general.word_lookup.search.result import (
    DEFAULT_MAX_CHARS,
    LookupCard,
    LookupField,
    LookupResult,
)

__all__ = [
    "DEFAULT_MAX_CHARS",
    "KIND_AUDIO",
    "KIND_IMAGE",
    "KIND_TEXT",
    "CardRanking",
    "FieldText",
    "FieldTriage",
    "LookupCard",
    "LookupField",
    "LookupQuery",
    "LookupResult",
    "LookupScope",
]
