"""Interview Speaking 1.13.0: an Order tile never gives the order away by its first word.

A part that opens with a pure sequence word ("First,", "Then,", "Finally,") would tell where it
goes; its tile shows it without that word (and the next one capitalised). A connector that says
why ("Without it,", "That's why,") is the point itself and stays. The back keeps every connector.
"""

from __future__ import annotations

import pytest

from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.plugins.samples.library.learning_quiz_page import (
    PRELUDE,
    CardTemplate,
    PageScript,
)

PARTS = [
    "First, we size the traffic",
    "Then, pick the store",
    "Without it, reads stall",
    "In addition, add a cache",
    "Finally,the alerts",
    "Next we shard",
]
_PAGE = """
Math.random = function () { return 0; };
Object.defineProperty(globalThis, "IV", {get: function () { return window.IV; }});
Object.defineProperty(Node.prototype, "innerHTML", {
  set: function (html) {
    var self = this;
    self.children = [];
    (html.match(/<span[^>]*>[^<]*<\\/span>/g) || []).forEach(function (span) {
      make(self, "span", {}, span.replace(/<[^>]*>/g, ""));
    });
  },
});
Object.defineProperty(Node.prototype, "lastChild", {
  get: function () { return this.children[this.children.length - 1] || null; },
});
"""


@pytest.fixture(scope="module")
def order() -> tuple[CardTemplate, CardTemplate]:
    sample = SampleDocument.read(
        REPO_ROOT / "docs" / "samples" / "interview-speaking" / DOCUMENT_FILE
    )
    assert sample.note_type is not None
    (template,) = [t for t in sample.note_type["templates"] if t["name"] == "Order"]
    return CardTemplate(template["front"]), CardTemplate(template["back"])


def _fields() -> dict:
    return {"ID": "IV-1", "Prompt": "Design a feed.", "Parts": " || ".join(PARTS)}


class TestTheTiles:
    def test_a_sequence_word_is_dropped_a_logical_connector_stays(
        self, run_in_page, order
    ):
        tiles, declared_options = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(order[0].render(_fields())),
            "out.push(document.querySelectorAll('.opt').map(function (b) { return b.children[1].textContent; }));"
            "out.push(declared[0].options);",
        )

        assert sorted(tiles) == sorted(
            [
                "We size the traffic",
                "Pick the store",
                "Without it, reads stall",
                "Add a cache",
                "The alerts",
                "Next we shard",  # no comma: not a pure sequence word here
            ]
        )
        assert declared_options == tiles  # said aloud, the tiles as shown

    def test_the_back_keeps_every_connector(self, run_in_page, order):
        (listed,) = run_in_page(
            PRELUDE,
            _PAGE,
            PageScript.side(order[1].render(_fields())),
            "out.push(document.querySelectorAll('li').map(function (li) { return li.textContent; }));",
        )

        assert listed == PARTS
