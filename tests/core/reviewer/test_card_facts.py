"""``window.omniaCard`` on both review sides, nothing elsewhere (ADR-092)."""

from __future__ import annotations

import json
import types

from omnia.core.reviewer.card_facts import CardFacts
from omnia.core.system import anki_compat

_CARD = types.SimpleNamespace(id=42, reps=7)


def _facts(text: str) -> dict:
    prefix = "<script>window.omniaCard = "
    assert text.startswith(prefix)
    return json.loads(text[len(prefix) : text.index(";</script>")])


class TestTheScript:
    def test_it_sets_the_card_id_and_reps(self):
        assert (
            CardFacts.script(42, 7) == 'window.omniaCard = {"card_id": 42, "reps": 7};'
        )


class TestTheHook:
    def test_both_review_sides_get_it_prepended(self):
        facts = CardFacts()
        for kind in ("reviewQuestion", "reviewAnswer"):
            text = facts._on_card_will_show("<b>q</b>", _CARD, kind)
            assert _facts(text) == {"card_id": 42, "reps": 7}
            assert text.endswith("<b>q</b>")

    def test_other_renders_are_untouched(self):
        facts = CardFacts()
        for kind in ("previewQuestion", "clayoutQuestion", "browserQuestion"):
            assert facts._on_card_will_show("q", _CARD, kind) == "q"
        assert facts._on_card_will_show("q", None, "reviewQuestion") == "q"

    def test_a_card_without_numbers_is_untouched(self):
        broken = types.SimpleNamespace(id="x")
        assert CardFacts()._on_card_will_show("q", broken, "reviewQuestion") == "q"


class TestInstall:
    def test_install_and_uninstall_leave_no_hook(self):
        hook = anki_compat.gui_hooks().card_will_show
        before = hook.count()
        facts = CardFacts()

        facts.install()
        facts.install()  # idempotent
        assert hook.count() == before + 1
        facts.uninstall()
        facts.uninstall()  # safe

        assert hook.count() == before

    def test_the_web_injector_installs_it(self):
        from omnia.core.reviewer.web_injector import WebInjector

        hook = anki_compat.gui_hooks().card_will_show
        before = hook.count()
        injector = WebInjector()

        injector.install()
        assert hook.count() == before + 1
        injector.uninstall()

        assert hook.count() == before
