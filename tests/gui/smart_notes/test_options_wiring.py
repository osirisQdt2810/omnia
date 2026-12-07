"""Every global Smart Notes option is reachable, round-trips, and is named once.

Both failures this pins were made while adding `overwrite_scope`: the key was written into the
options payload twice (a literal duplicate that Python silently collapses, so the second wins and
nothing complains), and an option is useless if the page cannot draw it or send it back.
"""

from __future__ import annotations

import re

from tests.conftest import SRC_ROOT

SRC = SRC_ROOT / "omnia" / "gui" / "smart_notes"


def _text(*parts: str) -> str:
    return (SRC.joinpath(*parts)).read_text(encoding="utf-8")


def _end_of_method(block: str) -> int:
    """Where the method ``block`` starts with ends: the next method, or the next top-level def."""
    ends = [i for i in (block.find("\n    def ", 1), block.find("\ndef ", 1)) if i > 0]
    return min(ends) if ends else len(block)


class TestNoOptionIsNamedTwice:
    def test_the_options_payload_has_no_duplicate_key(self):
        """A repeated dict key is legal Python and silently keeps the last one.

        Harmless here and not elsewhere: the same mistake in the SAVE map would drop whichever
        value was written first, which is how a setting appears to not persist.
        """
        source = _text("dialogs", "controllers", "config", "controller.py")
        block = source[source.index("def _options_payload") :]
        block = block[: _end_of_method(block)]
        keys = re.findall(r'^\s+"([a-z_]+)":', block, re.M)

        assert len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)

    def test_the_save_map_has_no_duplicate_key(self):
        source = _text("dialogs", "controllers", "config", "controller.py")
        block = source[source.index("settings.copy(") :]
        block = block[: block.index("\n        )")]
        keys = re.findall(r'^\s+"([a-z_]+)":', block, re.M)

        assert len(keys) == len(set(keys)), sorted(k for k in keys if keys.count(k) > 1)


class TestEveryOptionSurvivesTheRoundTrip:
    """Python sends it, the page shows it, the page sends it back, Python stores it."""

    def _options(self) -> list[str]:
        source = _text("dialogs", "controllers", "config", "controller.py")
        block = source[source.index("def _options_payload") :]
        block = block[: _end_of_method(block)]
        # Only the plain scalar options; the integration map and status are built elsewhere.
        skip = {"auto_generate_integrations", "integration_status", "integrations"}
        return [
            k
            for k in re.findall(r'^\s+"([a-z_]+)": settings\.', block, re.M)
            if k not in skip
        ]

    def test_there_are_options_to_check(self):
        # A regex that silently matched nothing would make every test below vacuous.
        assert len(self._options()) >= 5

    def test_the_page_reads_each_one(self):
        handlers = _text("web", "05-handlers.js")

        for name in self._options():
            assert f"opts.{name}" in handlers, f"the page never reads {name}"

    def test_the_page_sends_each_one_back(self):
        """Two spellings, both legitimate — some options go into the object literal and some
        are assigned onto it afterwards (the ones whose control may be absent)."""
        handlers = _text("web", "05-handlers.js")

        for name in self._options():
            sent = f"{name}:" in handlers or f"opts.{name} =" in handlers
            assert sent, f"the page never sends {name} back"

    def test_python_stores_each_one(self):
        source = _text("dialogs", "controllers", "config", "controller.py")
        saved = source[source.index("settings.copy(") :]

        for name in self._options():
            assert f'"{name}"' in saved, f"{name} is shown but never saved"


class TestTheOverwriteScopeControl:
    def test_the_page_offers_exactly_the_scopes_the_model_accepts(self):
        """A value the picker can produce that the settings model rejects is an unopenable
        panel — the failure #92 was about, one dialog along."""
        from omnia.plugins.intelligence.smart_notes.generation.records.provenance import (
            SCOPES,
        )

        page = _text("web", "page.html")
        block = page[page.index('id="sn-opt-overwrite-scope"') :]
        block = block[: block.index("</select>")]
        offered = re.findall(r'value="([a-z_]+)"', block)

        assert sorted(offered) == sorted(SCOPES)

    def test_the_default_shown_is_the_one_that_changes_nothing(self):
        # A config from an older Omnia carries no scope; landing on whichever option happens to
        # be first would change what Overwrite does without being asked.
        handlers = _text("web", "05-handlers.js")

        assert 'opts.overwrite_scope || "always"' in handlers

    def test_its_box_is_ticked_for_good(self):
        """The row carries a ticked box like the switches around it, and nothing unticks it.

        The markup and the sheet are both checked because each fails on its own: a box that
        keeps pointer events is unticked by a click on it, and a label without `for` hands a
        click on its text to its first control, which is this box.
        """
        page = _text("web", "page.html")
        opening = page.rindex("<label", 0, page.index('id="sn-opt-overwrite-scope"'))
        row = page[opening : page.index("</label>", opening)]
        box = re.search(r"<input[^>]*>", row)

        assert box, "the overwrite row lost its box"
        assert 'type="checkbox"' in box.group(0) and " checked" in box.group(0)
        assert 'tabindex="-1"' in box.group(
            0
        ), "Tab would reach it, and Space untick it"
        assert "sn-check-locked" in box.group(0)
        assert 'for="sn-opt-overwrite-scope"' in row[: row.index(">")]
        locked = re.search(r"\.sn-check-locked\s*\{([^}]*)\}", _text("web", "page.css"))
        assert locked and "pointer-events: none" in locked.group(1)


class TestTheOptionRows:
    def test_no_box_is_squeezed_by_a_long_label(self):
        """A flex item may shrink, and a box beside a long label did: 13px next to its 17px
        neighbours, in the same dialog."""
        rule = re.search(
            r"\.sn-opt-row \.sn-check\s*\{([^}]*)\}", _text("web", "page.css")
        )

        assert rule and "flex: none" in rule.group(1)
