"""The main window, hooks and guarded hook subscription (``core/system/anki_compat/hooks``)."""

from __future__ import annotations

import sys
import types

from omnia.core.system.anki_compat import (
    subscribe_hook,
    unsubscribe_hook,
)
from omnia.core.system.anki_compat.hooks import _guard


class TestHookGuard:
    """The single logging guard behind subscribe/unsubscribe (findings: ghost + filter guard)."""

    def test_resubscribe_after_failed_teardown_leaves_no_ghost(self, gui_hooks):
        # A double-subscribe (a failed teardown left the first wrapper, then a reload re-enabled)
        # must fully clear on the next disable — the earlier wrapper must not linger and keep firing.
        fired: list[int] = []

        def cb() -> None:
            fired.append(1)

        subscribe_hook("reviewer_did_show_question", cb)  # first (never unsubscribed)
        subscribe_hook("reviewer_did_show_question", cb)  # after reload
        unsubscribe_hook("reviewer_did_show_question", cb)  # must remove BOTH wrappers

        gui_hooks.reviewer_did_show_question.fire()
        assert fired == []
        assert gui_hooks.reviewer_did_show_question.count() == 0

    def test_guarded_filter_hook_returns_passthrough_on_error(self, gui_hooks):
        # Filter hooks are now guarded too: an exception must not crash the chain; the threaded
        # value passes straight through (grading/pycmd keep working).
        def boom(value, *_a):
            raise RuntimeError("feature bug")

        subscribe_hook("reviewer_will_answer_card", boom)
        result = gui_hooks.reviewer_will_answer_card.fire("PASSTHROUGH")
        assert result == "PASSTHROUGH"

    def test_guard_reraises_passthrough_arg_on_exception(self):
        def boom(x):
            raise RuntimeError("nope")

        sentinel = object()
        assert _guard("reviewer_will_answer_card", boom)(sentinel) is sentinel

    def test_guard_returns_none_when_no_args_on_exception(self):
        def boom():
            raise RuntimeError("nope")

        assert _guard("some_notify_hook", boom)() is None

    def test_guard_passes_through_return_value_on_success(self):
        assert _guard("some_hook", lambda a: a + 1)(41) == 42


class TestAnkisLanguage:
    def test_headless_it_is_unknown(self):
        from omnia.core.system import anki_compat

        assert anki_compat.anki_ui_language() == ""

    def test_it_reads_the_current_value(self, monkeypatch):
        from omnia.core.system import anki_compat

        lang = types.ModuleType("anki.lang")
        lang.current_lang = "vi_VN"
        anki = types.ModuleType("anki")
        anki.__path__ = []  # a package, so "anki.lang" resolves to the module below
        monkeypatch.setitem(sys.modules, "anki", anki)
        monkeypatch.setitem(sys.modules, "anki.lang", lang)

        assert anki_compat.anki_ui_language() == "vi_VN"
        lang.current_lang = "en"
        assert anki_compat.anki_ui_language() == "en"
