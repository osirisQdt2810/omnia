"""``TemplateReplay``: Anki's replay calls the template's ``window.omniaReplay`` (ADR-102)."""

from __future__ import annotations

import types

from omnia.core.reviewer.template_replay import TemplateReplay
from omnia.core.system import anki_compat


class _Card:
    def __init__(self, question=(), answer=()):
        self._q, self._a = list(question), list(answer)

    def question_av_tags(self):
        return self._q

    def answer_av_tags(self):
        return self._a


class _Web:
    def __init__(self, fail=False):
        self.evals: list[str] = []
        self._fail = fail

    def eval(self, js):
        if self._fail:
            raise RuntimeError("deleted")
        self.evals.append(js)


class TestTheScript:
    def test_it_calls_the_template_only_when_it_has_one(self):
        assert TemplateReplay.script() == (
            'if (typeof window.omniaReplay === "function") { window.omniaReplay(); }'
        )


class TestWanted:
    def test_a_side_without_av_tags_wants_it(self):
        assert TemplateReplay.wanted(_Card(), True)
        assert TemplateReplay.wanted(_Card(question=["x"]), False)

    def test_a_side_with_its_own_sound_is_anki_s(self):
        assert not TemplateReplay.wanted(_Card(question=["x"]), True)
        assert not TemplateReplay.wanted(_Card(answer=["x"]), False)

    def test_no_card_or_a_strange_one_does_not(self):
        assert not TemplateReplay.wanted(None, True)
        assert not TemplateReplay.wanted(types.SimpleNamespace(), True)


class TestTheHook:
    def test_it_evals_the_script_on_a_side_without_sound(self):
        web = _Web()
        TemplateReplay()._on_audio_will_replay(web, _Card(), True)
        assert web.evals == [TemplateReplay.script()]

    def test_it_leaves_a_side_with_sound_to_anki(self):
        web = _Web()
        TemplateReplay()._on_audio_will_replay(web, _Card(question=["x"]), True)
        assert web.evals == []

    def test_no_webview_or_a_closed_one_is_safe(self):
        TemplateReplay()._on_audio_will_replay(None, _Card(), True)
        TemplateReplay()._on_audio_will_replay(_Web(fail=True), _Card(), False)


class TestInstall:
    def test_install_and_uninstall_leave_no_hook(self):
        hook = anki_compat.gui_hooks().audio_will_replay
        before = hook.count()
        replay = TemplateReplay()

        replay.install()
        replay.install()  # idempotent
        assert hook.count() == before + 1
        replay.uninstall()
        replay.uninstall()  # safe

        assert hook.count() == before

    def test_the_web_injector_installs_it(self):
        from omnia.core.reviewer.web_injector import WebInjector

        hook = anki_compat.gui_hooks().audio_will_replay
        before = hook.count()
        injector = WebInjector()

        injector.install()
        assert hook.count() == before + 1
        injector.uninstall()

        assert hook.count() == before
