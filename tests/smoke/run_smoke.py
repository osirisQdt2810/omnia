r"""Omnia's real-Anki smoke harness — the one place the add-on runs against real aqt/anki/Qt.

``tests/conftest.py`` deliberately STUBS ``aqt`` and ``anki`` so the pytest suite runs headless.
That makes a renamed ``gui_hooks`` signature, a PyQt6 API change, a moved dialog module, or an
import that only fails under Anki's own interpreter invisible to every one of those tests and
visible only here. Moving these checks into pytest would stub away the very thing they exist to
exercise, so this file is named ``run_smoke.py``: pytest collects only ``test_*.py``, so it lives
under ``tests/`` without being collected.

With all seven feature plugins enabled against a throwaway collection holding one forged overdue
card, it asserts behaviour rather than absence-of-exception:

* every plugin activates, and disabling them all leaves no trace — no ease transformer, no
  reviewer asset, no Tools-menu action, and a grade that passes straight through;
* the JS that actually reached the reviewer webview carries each injecting plugin's payload, on
  the side that plugin claims (and not on the other one);
* a real press of an answer button, routed through the live ``Reviewer._answerCard`` patch, comes
  out as the ease the rules say — answer_grading substitutes its staged grade, overdue_guard then
  caps it, in that order;
* each of the seven plugins has a step of its own, driving its real entry point (bridge message,
  menu hook, planner, loopback endpoint, dialog op) — word_lookup gets three, because its
  per-client profile routing and its ONE writing endpoint (with the token and the Origin rule
  that guard it) only exist over a real socket;
* every dialog the settings screen's Configure button can open is constructed, discovered from
  the manager rather than a hard-coded list, plus the two dialogs reached from Anki's own menus.

It is NOT exhaustive over ``gui_hooks`` and does not claim to be: it fires the hooks its
assertions need. It is hermetic — no credentials, no network, no writes outside a temp directory.

Each step is isolated: a failure prints its traceback and the run continues. The exit code is
non-zero if any step failed.

Run with Anki's bundled interpreter (macOS / Linux, the launcher build):
    QT_QPA_PLATFORM=offscreen "<AnkiProgramFiles>/.venv/bin/python" tests/smoke/run_smoke.py

On **Windows** there is no interpreter to invoke — the installer ships an embedded Python behind
``anki.exe``, with no ``python.exe`` beside it. Use a system CPython of the SAME minor version
(3.13 for Anki 25.09+/26.x, so the bundled ``.pyc`` files match) and put Anki's own packages on
the path. ``pywin32`` needs its three extra directories or ``aqt.mpv`` dies on ``pywintypes``:

    # PowerShell — cmd expands %A% when it parses the whole line, so a one-liner there
    # silently sees an empty PYTHONPATH and dies on "No module named 'aqt'".
    $A = "$env:LOCALAPPDATA\Programs\Anki\app_packages"
    $env:PYTHONPATH = "$A;$A\win32;$A\win32\lib;$A\Pythonwin"
    python tests\smoke\run_smoke.py

Leave ``QT_QPA_PLATFORM`` unset there: the dialogs need the real platform plugin, and offscreen
segfaults ``QWebEngineView``. (The guide screenshot harness, ``scripts/dev/guide_shots``, does run
offscreen, on macOS and with Chromium's GPU off: ``--disable-gpu``.)
"""

from __future__ import annotations

import json
import shutil
import socket
import sys
import tempfile
import time
import traceback
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import Any

_REPO = Path(__file__).resolve().parents[2]
# ``import omnia`` must resolve to the SOURCE package, and its third-party deps come ONLY from the
# repo-root vendor tree: Anki's bundled Python has no pip packages, and ``src/omnia`` has no
# ``vendor/`` sibling until install_addon.py assembles one. Without the second line the very first
# plugin import dies on ``No module named 'pydantic'``. Mirrors tests/conftest.py.
sys.path.insert(0, str(_REPO / "src"))
sys.path.append(str(_REPO / "vendor" / "universal"))
sys.path.insert(0, str(_REPO))  # the repo root: ``scripts`` is a package

from scripts.console import Utf8Console  # noqa: E402

# Step labels carry non-ASCII, and Windows sizes stdout to the ANSI codepage — arm the console
# before the first print, or the run does all its work and then dies reporting it.
Utf8Console.enable()

import aqt  # noqa: E402
from anki.collection import Collection  # noqa: E402
from aqt import gui_hooks  # noqa: E402
from aqt.qt import QApplication, QMainWindow, QMenu  # noqa: E402

app = QApplication.instance() or QApplication(sys.argv)

from omnia.core.components.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.core.manager import PluginManager  # noqa: E402
from omnia.core.plugin import AddonPaths  # noqa: E402
from omnia.core.reviewer.ease_pipeline import EasePipeline  # noqa: E402
from omnia.core.reviewer.web_injector import WebInjector, build_message  # noqa: E402

# Anki card states (``card.type``): 0=new 1=learning 2=review 3=relearning.
_CARD_TYPE_REVIEW = 2
# The forged card's scheduling: a 10-day interval reviewed 8 days past due. 8/10 = 0.80 meets
# overdue_guard's default ratio (0.8) and clears its default minimum (2 days) with room to spare,
# so the rule fires on the numbers rather than on a boundary that a clock tick could flip.
_FORGED_IVL_DAYS = 10
_FORGED_LATE_DAYS = 8

_SECONDS_PER_DAY = 86_400

# Ease buttons, named so the grading assertions read as the rules they check.
_AGAIN, _HARD, _GOOD, _EASY = 1, 2, 3, 4

#: Per-side proof that a plugin's payload reached the reviewer CARD webview, keyed by the marker
#: its own asset carries. Only the two plugins that register a ``WebAsset`` appear: the others
#: reach the reviewer by different routes (display_interval writes the bottom bar; overdue_guard
#: and answer_grading grade through the ease pipeline) or do not touch it at all. Listing only
#: what is genuinely injected is the point — claiming more is what made the old docstring wrong.
#: Auto Flip's payload is the shared media watcher, told to report to it.
_REVIEWER_JS_MARKERS: dict[str, dict[str, str]] = {
    "question": {"auto_flip": '})("auto_flip");'},
    "answer": {
        "auto_flip": '})("auto_flip");',
        "answer_grading": 'plugin: "answer_grading"',
    },
}


def _free_port() -> int:
    """Reserve an unused loopback port and return it.

    word_lookup's default port is 8766 — which is exactly the port the developer's OWN Anki is
    already serving while they run this. ``LookupService.start`` reports that failure rather than
    raising, and the plugin still lands in the active set, so an endpoint assertion on the default
    port fails for a reason that has nothing to do with Omnia.
    """
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


class SmokeRunner:
    """Runs labelled steps in isolation and owns the process exit code."""

    def __init__(self) -> None:
        self._failures: list[str] = []
        self._passed = 0

    def step(self, label: str, check: Callable[[], None]) -> None:
        """Run ``check``, reporting OK/FAIL.

        Catching ``Exception`` is what makes a bare ``assert`` a first-class failure mechanism:
        a behavioural step needs no machinery beyond the statement it wants to be true.
        """
        try:
            check()
        except Exception:
            self._failures.append(label)
            print(f"FAIL {label}")
            traceback.print_exc()
            print("-" * 72)
        else:
            self._passed += 1
            print(f"OK   {label}")

    def report(self) -> int:
        """Print the verdict and return the exit code (non-zero if any step failed)."""
        print("=" * 72)
        if self._failures:
            print(f"{len(self._failures)} FAILED step(s): {self._failures}")
            return 1
        print(f"ALL UI SMOKE STEPS PASSED ({self._passed} steps)")
        return 0


class RecordingWeb:
    """Stand-in for an ``AnkiWebView``: records every ``eval`` instead of running it.

    The recorded JS is the assertion surface. "Which plugin's payload actually reached which
    webview" is what a real Anki run would show and what no stubbed test can see — the previous
    harness collected exactly this and threw it away, printing only how many evals it had counted.
    """

    def __init__(self, name: str) -> None:
        self.name = name
        self.evals: list[str] = []

    def eval(self, js: str) -> None:
        self.evals.append(js)

    def clear(self) -> None:
        """Drop everything recorded so far, so the next step asserts on a clean slate."""
        self.evals.clear()

    def joined(self) -> str:
        """Everything recorded since the last :meth:`clear`, as one string to search."""
        return "\n".join(self.evals)


class AnkiStandIn(QMainWindow):
    """Anki's ``mw``, standing in with real Qt over a real throwaway collection.

    A ``QMainWindow`` and not a ``SimpleNamespace``, because ``anki_compat`` builds
    ``QAction(label, mw)`` and PyQt6 rejects a non-``QObject`` parent. That single ``TypeError``
    stopped auto_flip from ever enabling in the previous harness: the manager's plugin-isolation
    boundary swallowed it, ``set_enabled`` returned a False nobody read, and the run reported all
    green with six of the seven features on and one leaking a web asset past teardown.
    """

    def __init__(self, col: Any, note: Any, card: Any, deck_id: int) -> None:
        super().__init__()
        self.col = col
        self.note = note
        self.card = card
        self.deck_id = deck_id
        self.card_web = RecordingWeb("reviewer card")
        self.bottom_web = RecordingWeb("reviewer bottom bar")
        self.web = RecordingWeb("main")
        self.reviewer = SimpleNamespace(
            card=card,
            state="answer",
            web=self.card_web,
            # display_interval writes its label into the PERSISTENT grading bar — a different
            # webview. Without ``bottom``, ``anki_compat.reviewer_bottom_eval`` silently no-ops
            # and the whole feature produces nothing observable.
            bottom=SimpleNamespace(web=self.bottom_web),
            # The pipeline's clamp reads mw.col.sched.answerButtons() through
            # ``anki_compat.answer_button_count``; ``aqt.mw`` is this stand-in (see build()).
            mw=self,
            _showAnswer=lambda: None,
        )
        self.progress = SimpleNamespace(
            timer=lambda ms, cb, repeat, parent=None: SimpleNamespace(
                stop=lambda: None, deleteLater=lambda: None
            ),
            start=lambda **k: None,
            update=lambda **k: None,
            finish=lambda: None,
            want_cancel=lambda: False,
        )
        self.taskman = SimpleNamespace(
            # A no-op background runner is what keeps this harness OFFLINE: an op that would call
            # a provider is built and handed over, then never executed. ``run_on_main`` runs
            # inline so word_lookup's main-thread marshalling resolves for the HTTP worker.
            run_in_background=lambda *a, **k: None,
            run_on_main=lambda cb: cb(),
        )
        self.form = SimpleNamespace(menuTools=QMenu(self))

    # Anki's real ``mw`` counts in-flight background ops around every ``QueryOp``; the counters
    # are bookkeeping for its progress UI, so a stand-in only has to accept the calls — the op
    # itself still dies quietly in the no-op ``taskman`` above.
    def _increase_background_ops(self) -> None:
        return

    def _decrease_background_ops(self) -> None:
        return

    @classmethod
    def build(cls, workdir: Path) -> AnkiStandIn:
        """Create the collection, its single (overdue) card, and point ``aqt.mw`` at the result."""
        col = Collection(str(workdir / "collection.anki2"))
        note = col.new_note(col.models.by_name("Basic"))
        note["Front"], note["Back"] = "front", "back"
        deck_id = col.decks.id("Default")
        col.add_note(note, deck_id)
        card = col.get_card(col.find_cards("")[0])
        cls._forge_overdue(col, card)
        standin = cls(col, note, col.get_card(card.id), deck_id)
        aqt.mw = standin  # what makes anki_compat.main_window() resolve
        return standin

    @staticmethod
    def _forge_overdue(col: Any, card: Any) -> None:
        """Turn the freshly added NEW card into a review card that is well past due.

        overdue_guard measures lateness from the card's last review, and
        ``anki_compat.card_last_review_ms`` reads the newest ``revlog`` row before falling back to
        ``card.mod``. Backdating ``mod`` does not work — ``col.update_card`` restamps it to now —
        so the review is written into ``revlog``, whose row id IS the review time in epoch
        milliseconds. Without this the collection's only card is NEW (``ivl`` 0),
        ``OverdueRule.is_overdue`` returns False for every input, and every overdue_guard
        assertion would pass while proving nothing.
        """
        card.type = _CARD_TYPE_REVIEW
        card.queue = _CARD_TYPE_REVIEW
        card.ivl = _FORGED_IVL_DAYS
        card.due = col.sched.today - _FORGED_LATE_DAYS
        card.reps = 5
        card.factor = 2500
        col.update_card(card)
        elapsed_days = _FORGED_IVL_DAYS + _FORGED_LATE_DAYS
        reviewed_ms = int((time.time() - elapsed_days * _SECONDS_PER_DAY) * 1000)
        # revlog columns: id(=review time ms), cid, usn, ease, ivl, lastIvl, factor, time, type.
        col.db.execute(
            "insert or replace into revlog values (?,?,?,?,?,?,?,?,?)",
            reviewed_ms,
            card.id,
            -1,
            _GOOD,
            _FORGED_IVL_DAYS,
            5,
            2500,
            8000,
            0,
        )


class OmniaSmoke:
    """Omnia wired up against the stand-in: the config, the two seams, and the manager.

    Owns the ``EasePipeline`` / ``WebInjector`` explicitly instead of letting the manager build
    its own, so the steps assert through the seams' public API rather than reaching into the
    manager's privates. The drive helpers below are the vocabulary the checks are written in:
    show a side, press a button, send a bridge message.
    """

    def __init__(self, anki: AnkiStandIn, workdir: Path) -> None:
        self.anki = anki
        self.repo = self._build_config(workdir)
        self.ease = EasePipeline()
        self.web = WebInjector()
        addon_dir = _REPO / "src" / "omnia"
        self.manager = PluginManager(
            self.repo,
            AddonPaths(addon_dir, addon_dir / "web", workdir),
            ease=self.ease,
            web=self.web,
        )
        self.graded: list[int] = []
        self._install_grade_recorder()

    @staticmethod
    def _build_config(workdir: Path) -> ConfigRepository:
        """A ConfigRepository over an isolated config dir seeded from the TRACKED templates.

        Deliberately hermetic: only ``*.example.toml`` is copied, so the run never reads the
        developer's live ``config/providers.toml`` and can never write to it. This harness
        exercises wiring, not credentials, and no step may start billing an API key.

        The first two writes make otherwise environment-dependent steps deterministic — see
        :func:`_free_port` and :func:`_check_overdue_guard_caps_a_grade`. The third turns on
        Display Interval's label: it is a setting now (ADR-041), always running and drawing
        nothing until "Show the interval" is on, and its step draws the label.
        """
        config_dir = workdir / "config"
        config_dir.mkdir(parents=True, exist_ok=True)
        for template in (_REPO / "config").glob("*.example.toml"):
            shutil.copy(template, config_dir / template.name)
        repo = ConfigRepository(ConfigLoader(config_dir))
        repo.update_section("overdue_guard", {"force_again_after_days": 0})
        repo.update_section("word_lookup", {"port": _free_port()})
        repo.update_section("display_interval", {"show_interval": True})
        return repo

    def _install_grade_recorder(self) -> None:
        """Replace ``Reviewer._answerCard`` with a recorder BEFORE the pipeline wraps it.

        The ease pipeline is a one-time monkeypatch of the ``Reviewer._answerCard`` CLASS
        attribute, not a ``gui_hooks`` subscription: firing ``reviewer_will_answer_card`` can
        never reach it (auto_flip is that hook's only subscriber in the whole add-on, and it
        returns the ease unchanged). Anki's real ``_answerCard`` cannot run against a stand-in
        reviewer — it wants the scheduler, the undo stack and ``_answeredIds`` — so the recorder
        becomes the pipeline's ``orig``. Everything the wrap does then runs for real (the card
        lookup, the answer-button clamp, the fold), and the ease coming out the far end is a value
        a step can assert on.
        """
        from aqt.reviewer import Reviewer

        graded = self.graded
        Reviewer._answerCard = lambda reviewer, ease: graded.append(ease)

    # --- drive helpers ----------------------------------------------------------------
    def plugin_ids(self) -> list[str]:
        """Every registered plugin id, in the settings screen's display order."""
        return [plugin.id for plugin in self.manager.plugins()]

    def active_ids(self) -> set[str]:
        """The ids the manager currently reports as active."""
        return {pid for pid in self.plugin_ids() if self.manager.is_active(pid)}

    def plugin(self, plugin_id: str) -> Any:
        """The live component for ``plugin_id``: a feature, or a section's setting or facility."""
        component = self.manager.component(plugin_id)
        assert component is not None, f"no component is hosted as {plugin_id!r}"
        return component

    def show(self, side: str) -> str:
        """Fire the reviewer show-``side`` hook; return the JS that reached the CARD webview.

        Both recorders are cleared first, so a step reads only what this show produced.
        """
        self.anki.card_web.clear()
        self.anki.bottom_web.clear()
        self.anki.reviewer.state = side
        hook = (
            gui_hooks.reviewer_did_show_question
            if side == "question"
            else gui_hooks.reviewer_did_show_answer
        )
        hook(self.anki.card)
        return self.anki.card_web.joined()

    def grade(self, ease: int) -> int:
        """Press an answer button the way Anki's key handler does; return the ease actually graded."""
        from aqt.reviewer import Reviewer

        before = len(self.graded)
        Reviewer._answerCard(self.anki.reviewer, ease)
        assert len(self.graded) == before + 1, "the ease pipeline swallowed the answer"
        return self.graded[-1]

    def bridge(self, plugin_id: str, op: str, data: dict[str, Any]) -> tuple[bool, Any]:
        """Send a ``pycmd`` bridge message exactly as the reviewer webview does."""
        return gui_hooks.webview_did_receive_js_message(
            (False, None), build_message(plugin_id, op, data), None
        )

    def menu_labels(self, fire: Callable[[QMenu], None]) -> list[str]:
        """Run ``fire`` against a fresh ``QMenu`` and return the action labels it gained."""
        menu = QMenu()
        fire(menu)
        return [action.text() for action in menu.actions()]

    def editor_stub(self) -> SimpleNamespace:
        """A stand-in for Anki's ``Editor`` (field 0 = the note's first field)."""
        return SimpleNamespace(
            note=self.anki.note,
            web=self.anki.web,
            currentField=0,
            parentWindow=None,
            addButton=lambda **kw: "<button>",
            loadNote=lambda: None,
            loadNoteKeepingFocus=lambda: None,
        )


# --- steps ----------------------------------------------------------------------------
def _assert_markers(js: str, side: str) -> None:
    """Assert every plugin that injects into ``side`` left its payload in ``js``."""
    for plugin_id, marker in _REVIEWER_JS_MARKERS[side].items():
        assert marker in js, f"{side} side carries no {plugin_id} payload ({marker!r})"


def _check_setup(smoke: OmniaSmoke) -> None:
    """Installing the seams wraps the REAL ``Reviewer._answerCard`` exactly once."""
    from aqt.reviewer import Reviewer

    smoke.manager.setup()
    assert (
        Reviewer._answerCard.__qualname__ == "EasePipeline.install.<locals>._answerCard"
    ), f"the ease pipeline did not wrap Reviewer._answerCard: {Reviewer._answerCard!r}"


def _check_every_plugin_enables(smoke: OmniaSmoke) -> None:
    """Ticking every feature on must actually activate every feature.

    ``set_enabled``'s return value is the whole point: an ``on_enable`` that raises is swallowed
    by the manager's plugin-isolation boundary, so a discarded False is a feature that silently
    never turned on.
    """
    refused = sorted(
        pid for pid in smoke.plugin_ids() if not smoke.manager.set_enabled(pid, True)
    )
    assert not refused, f"set_enabled returned False for {refused}"
    assert smoke.active_ids() == set(
        smoke.plugin_ids()
    ), f"active {sorted(smoke.active_ids())} != registered {sorted(smoke.plugin_ids())}"
    print(f"     active: {sorted(smoke.active_ids())}")


def _check_question_side_injection(smoke: OmniaSmoke) -> None:
    """The question side carries auto_flip's media watcher — and nothing answer_grading owns."""
    js = smoke.show("question")
    _assert_markers(js, "question")
    assert (
        "window.__omniaMediaWatch" in js
    ), "the shared media watcher (auto_flip's) is missing"
    assert (
        'plugin: "answer_grading"' not in js
    ), "answer_grading's ANSWER-side asset leaked onto the question side"


def _check_answer_side_injection(smoke: OmniaSmoke) -> None:
    """The answer side carries BOTH injecting plugins' payloads, in one eval."""
    js = smoke.show("answer")
    _assert_markers(js, "answer")
    assert (
        "typeans" in js
    ), "answer_grading's asset never reads Anki's typed-answer element"


def _check_display_interval_label(smoke: OmniaSmoke) -> None:
    """display_interval hides its label on the question and renders it on the answer.

    Its output goes to the grading bar, not the card webview, and it consults the ease pipeline
    to do so — so the rendered label is also evidence that overdue_guard's cap reached it.
    """
    smoke.show("question")
    hidden = smoke.anki.bottom_web.joined()
    assert "__TA_NEXT_IVL" in hidden, "no grading-bar JS on the question side"
    assert "interval: " not in hidden, "the label was rendered on the QUESTION side"

    smoke.show("answer")
    shown = smoke.anki.bottom_web.joined()
    assert (
        "__TA_NEXT_IVL" in shown and "interval: " in shown
    ), f"the answer side rendered no interval label: {shown!r}"
    # The preview the label is built from must reflect overdue_guard WITHOUT consuming anything.
    assert smoke.ease.compute_ease(smoke.anki.card, _GOOD, apply=False) == _HARD

    # Second surface: the value handed to card templates through the card_will_show filter.
    exposed = gui_hooks.card_will_show(
        "<div>card</div>", smoke.anki.card, "reviewAnswer"
    )
    assert (
        "window.omniaIntervals" in exposed
    ), "templates were given no interval payload"
    assert f'"current_days": {_FORGED_IVL_DAYS}' in exposed, exposed[:200]
    assert '"state": "review"' in exposed, exposed[:200]
    untouched = gui_hooks.card_will_show(
        "<div>card</div>", smoke.anki.card, "reviewQuestion"
    )
    assert untouched == "<div>card</div>", "the QUESTION html was rewritten"


def _check_overdue_guard_caps_a_grade(smoke: OmniaSmoke) -> None:
    """Pressing Easy on a very overdue card must come back Hard.

    ``force_again_after_days`` is set to 0 in the config so the answer is the rule's own constant
    rather than Anki's SM-2 prediction for a Hard press — that prediction moves with the card's
    due date and would make this assertion flake instead of check.
    """
    assert smoke.grade(_EASY) == _HARD, "overdue_guard did not cap an Easy press"
    assert smoke.grade(_GOOD) == _HARD, "overdue_guard did not cap a Good press"
    # An explicit Again is respected — the rule refuses to upgrade the user's own worst grade.
    assert smoke.grade(_AGAIN) == _AGAIN, "overdue_guard rewrote an explicit Again"


def _check_answer_grading_composes_with_overdue_guard(smoke: OmniaSmoke) -> None:
    """The two grading features cooperate through the pipeline, in priority order.

    answer_grading (100) substitutes the ease its staged typing score decided, then overdue_guard
    (200) keeps it: a typed answer is trusted (ADR-094), where a press on this overdue card is
    capped to Hard. One number proves both ran and ran in the right order — and no unit test can
    prove it against real ``aqt``. The staged ease is consumed exactly once, so the identical
    press afterwards produces a different, equally specified answer.
    """
    handled, result = smoke.bridge(
        "answer_grading", "rated", {"ratio": 0.9, "hasGood": True}
    )
    assert (handled, result) == (True, {"ok": True}), (handled, result)

    # Again(1) -> answer_grading substitutes Good(3) -> overdue_guard trusts a typed answer.
    assert (
        smoke.grade(_AGAIN) == _GOOD
    ), "the staged typing grade never reached the pipeline"
    # Nothing staged now: Again stands, because overdue_guard leaves an explicit Again alone.
    assert smoke.grade(_AGAIN) == _AGAIN, "the staged ease was applied more than once"


def _check_auto_flip_surfaces(smoke: OmniaSmoke) -> None:
    """auto_flip's Tools action, its per-deck gear entry, and its HTML5-media bridge."""
    from omnia.core.language.i18n import ShortcutLabel

    tools = [action.text() for action in smoke.anki.form.menuTools.actions()]
    # Named with the key this computer's keyboard shows: ⌘J on macOS.
    assert ShortcutLabel().in_text("Omnia · Auto-Flip (Ctrl+J)") in tools, tools

    gear = smoke.menu_labels(
        lambda menu: gui_hooks.deck_browser_will_show_options_menu(
            menu, smoke.anki.deck_id
        )
    )
    assert "Omnia: Auto-Flip…" in gear, gear

    plugin = smoke.plugin("auto_flip")
    handled, _ = smoke.bridge("auto_flip", "media_busy", {})
    assert handled, "the media_busy pycmd route is not registered"
    assert plugin._audio.media_busy is True, "media_busy did not hold the countdown"
    smoke.bridge("auto_flip", "media_idle", {})
    assert plugin._audio.media_busy is False, "media_idle did not release the countdown"


def _check_note_maintenance_plans_a_change(smoke: OmniaSmoke) -> None:
    """note_maintenance offers its Browser action and plans a real before/after.

    The plan is a proposal — nothing is written — so the note keeps the text the later
    word_lookup step searches for.
    """
    from omnia.plugins.editing.note_maintenance.collection.reader import (
        note_views,
    )

    labels = smoke.menu_labels(
        lambda menu: gui_hooks.browser_will_show_context_menu(
            SimpleNamespace(selectedNotes=lambda: [smoke.anki.note.id]), menu
        )
    )
    assert "🧹 Omnia · Maintain Notes…" in labels, labels

    smoke.repo.update_section(
        "note_maintenance",
        {
            "note_types": {
                "Basic": {
                    "enable": True,
                    "tasks": {
                        "replace_text_all_fields": {
                            "enable": True,
                            "find": "front",
                            "replace": "FRONT",
                        }
                    },
                }
            }
        },
    )
    smoke.manager.reload("note_maintenance")
    planner = smoke.plugin("note_maintenance").build_planner()
    assert planner.has_runnable_note_type, "no note type resolved to a runnable task"

    plan = planner.plan(note_views([smoke.anki.note.id]))
    assert plan.note_count == 1 and plan.field_count == 1, (
        plan.note_count,
        plan.field_count,
    )
    change = plan.notes[0].fields[0]
    assert (change.field, change.before, change.after) == (
        "Front",
        "front",
        "FRONT",
    ), change
    _check_note_maintenance_preview_lays_out(plan)


def _check_note_maintenance_preview_lays_out(plan: Any) -> None:
    """The preview opens, re-lays out after a column resize, and closes — on real PyQt6.

    Its resize handler once called ``QTimer.singleShot(msec, context, slot)``, an overload
    PyQt6 6.9.1 does not have: the ``TypeError`` fired as the dialog laid itself out, so every
    preview opened on Anki's error dialog. A slot's exception reaches ``sys.excepthook``, not
    the caller, so the hook is what this listens on.
    """
    from aqt.qt import QEventLoop, QTimer

    from omnia.gui.editing.note_maintenance.preview_dialog import (
        MaintenancePreviewDialog,
    )

    raised: list[BaseException] = []
    hook = sys.excepthook
    sys.excepthook = lambda _type, value, _tb: raised.append(value)
    try:
        dialog = MaintenancePreviewDialog(plan)
        dialog.show()
        for width in (700, 900, 1100):
            dialog.resize(width, 600)
            loop = QEventLoop()
            QTimer.singleShot(300, loop.quit)  # past the relayout debounce
            loop.exec()
        dialog.close()
        dialog.deleteLater()
    finally:
        sys.excepthook = hook
    assert raised == [], raised


def _lookup_port(smoke: OmniaSmoke) -> int:
    """The port word_lookup's service is actually serving on."""
    return int(smoke.repo.feature_settings("word_lookup").port)


def _get_json(port: int, path: str) -> dict[str, Any]:
    """GET ``path`` off the loopback service and parse the JSON body."""
    import json

    with urllib.request.urlopen(
        f"http://127.0.0.1:{port}{path}", timeout=10
    ) as response:
        return dict(json.loads(response.read().decode("utf-8")))


def _post_json(
    port: int, path: str, body: dict[str, Any], **headers: str
) -> tuple[int, dict[str, Any]]:
    """POST ``body`` as JSON and return ``(status, parsed body)`` — a refusal included.

    ``urllib`` raises on 4xx/5xx, and every interesting answer from the write path IS a 4xx, so
    the error is unwrapped rather than escaping: its status and body are the assertion.
    """
    import json

    request = urllib.request.Request(
        f"http://127.0.0.1:{port}{path}",
        data=json.dumps(body).encode("utf-8"),
        method="POST",
    )
    request.add_header("Content-Type", "application/json")
    for name, value in headers.items():
        request.add_header(name.replace("_", "-"), value)
    try:
        with urllib.request.urlopen(request, timeout=30) as response:
            return response.status, dict(json.loads(response.read().decode("utf-8")))
    except urllib.error.HTTPError as exc:
        return exc.code, dict(json.loads(exc.read().decode("utf-8")))


def _check_word_lookup_endpoint(smoke: OmniaSmoke) -> None:
    """word_lookup answers a real HTTP request from the real collection.

    Asserted over the socket, not just by calling the plugin: the loopback service, its
    main-thread marshalling and its JSON shape are what the companion clipper actually depends
    on, and none of them exist in a stubbed test.
    """
    payload = _get_json(_lookup_port(smoke), "/lookup?word=front")
    assert payload["found"] is True, payload
    assert [card["title"] for card in payload["cards"]] == ["front"], payload
    assert payload["cards"][0]["state"] == "review", payload["cards"][0]

    miss = smoke.plugin("word_lookup").lookup("nosuchword")
    # Reported on every answer, hit or miss, so a clipper reads one shape; their values depend
    # on whether smart_notes is enabled in this profile, which this check does not fix either
    # way — only that the pair is present and that the flag agrees with the reason.
    can_regenerate = miss.pop("can_regenerate")
    reason = miss.pop("regenerate_reason")
    assert isinstance(can_regenerate, bool), can_regenerate
    assert can_regenerate is (reason == ""), (can_regenerate, reason)
    assert miss == {
        "word": "nosuchword",
        "found": False,
        "truncated": False,
        "cards": [],
    }, miss


def _check_word_lookup_per_client_profile(smoke: OmniaSmoke) -> None:
    """A profile saved AFTER the plugin started is served to that client on the next request.

    Two things no stubbed test reaches: the ``client=`` parameter routing through the real
    socket, and the settings being re-read per request. The profile is written straight to the
    config with NO ``manager.reload()`` — which is exactly what the Integrations “Lookup…”
    dialog does, and what used to mean "restart Anki before your change does anything".
    """
    smoke.repo.update_section(
        "word_lookup",
        {
            "clients": {
                "web_clipper": {"note_types": ["Basic"], "hidden_fields": ["Front"]}
            }
        },
    )
    port = _lookup_port(smoke)

    web = _get_json(port, "/lookup?word=front&client=web_clipper")
    assert web["found"] is True, web
    # "Front" is hidden for this clipper, so "Back" is all that is left to title the card.
    assert [card["title"] for card in web["cards"]] == ["back"], web

    # A client with no profile of its own is untouched by the one just written.
    other = _get_json(port, "/lookup?word=front")
    assert [card["title"] for card in other["cards"]] == ["front"], other


def _check_word_lookup_generate_endpoint(smoke: OmniaSmoke) -> None:
    """The write path over the real socket: its two guards, then a real answer.

    Deliberately ordered BEFORE the smart_notes step: no generation rules are saved for "Basic"
    yet, so the run cannot reach a provider — and the answer proves the other half, that a
    whole-note request on an unconfigured note type reports one status per field instead of the
    empty ``results`` list that left both clippers with nothing to show and nothing to say.
    """
    port = _lookup_port(smoke)
    token = smoke.repo.feature_settings("word_lookup").token
    assert token, "no clipper token was issued"
    note_id = smoke.anki.note.id

    status, body = _post_json(port, "/generate", {"note_id": note_id})
    assert status == 401, (status, body)

    status, body = _post_json(
        port,
        "/generate",
        {"note_id": note_id},
        X_Omnia_Token=token,
        Origin="https://evil.example",
    )
    assert status == 403, (status, body)
    assert "web page" in body.get("error", ""), body

    status, body = _post_json(
        port,
        "/generate",
        {"note_id": note_id, "client": "desktop_clipper"},
        X_Omnia_Token=token,
    )
    assert status == 200, (status, body)
    assert body["note_id"] == note_id, body
    results = {result["field"]: result["status"] for result in body["results"]}
    assert results == {"Front": "no_rule", "Back": "no_rule"}, body


def _check_smart_notes_surfaces(smoke: OmniaSmoke) -> None:
    """smart_notes' editor button, its two context menus, and its dialog's offline ops.

    Auto-smart and generation are deliberately NOT driven: they call a real provider off-thread.
    Only the synchronous, network-free ops go through the same ``_on_cmd`` envelope the webview
    uses, and the saved rules are read back through the store that owns them.
    """
    from omnia.gui.intelligence.smart_notes.dialog import SmartNotesDialog
    from omnia.plugins.intelligence.smart_notes.generation.records import (
        SmartNotesStore,
    )

    buttons: list[Any] = []
    gui_hooks.editor_did_init_buttons(buttons, smoke.editor_stub())
    assert buttons, "smart_notes added no editor button"

    browser = smoke.menu_labels(
        lambda menu: gui_hooks.browser_will_show_context_menu(
            SimpleNamespace(selectedNotes=lambda: [smoke.anki.note.id]), menu
        )
    )
    assert "✨ Omnia · Generate Smart Fields…" in browser, browser

    sidebar = smoke.menu_labels(
        lambda menu: gui_hooks.browser_sidebar_will_show_context_menu(
            SimpleNamespace(),
            menu,
            SimpleNamespace(
                item_type=SimpleNamespace(name="DECK"),
                full_name="Default",
                name="Default",
            ),
            0,
        )
    )
    assert "✨ Omnia · Generate Smart Fields…" in sidebar, sidebar

    field_menu = smoke.menu_labels(
        lambda menu: gui_hooks.editor_will_show_context_menu(
            SimpleNamespace(editor=smoke.editor_stub()), menu
        )
    )
    assert "✨ Omnia · Generate this field" in field_menu, field_menu

    dialog = SmartNotesDialog(smoke.repo, None)

    def op(name: str, data: dict[str, Any]) -> Any:
        return dialog._on_cmd(build_message("smart_notes", name, data))

    names = op("list_note_types", {})
    assert names and "Basic" in names, names
    loaded = op("load", {"note_type": "Basic"})
    assert loaded["base_field"] == "Front", loaded
    assert [row["field"] for row in loaded["rows"]] == ["Back"], loaded
    assert loaded["providers"], "no LLM providers listed"
    rebased = op("set_base_field", {"note_type": "Basic", "base_field": "Back"})
    assert [row["field"] for row in rebased["rows"]] == ["Front"], rebased
    created = op("create_field", {"note_type": "Basic", "field_name": "Example"})
    assert "Example" in created.get("all_fields", []), created
    saved = op(
        "save",
        {
            "note_type": "Basic",
            "base_field": "Front",
            "rows": [
                {
                    "field": "Back",
                    "enabled": True,
                    "type": "text",
                    "prompt": "Define {{Front}}",
                },
                {
                    "field": "Example",
                    "enabled": True,
                    "type": "text",
                    "prompt": "Use {{Front}}",
                },
            ],
        },
    )
    assert saved == {"ok": True}, saved

    # Rules persist in the COLLECTION (synced), so the round-trip reads back through the store.
    config = SmartNotesStore().load().note_type_config("Basic")
    assert config is not None and config.base_field == "Front", config
    assert {rule.field for rule in config.generatable_fields()} == {
        "Back",
        "Example",
    }, config


def _check_every_configure_dialog(smoke: OmniaSmoke) -> None:
    """Exercise what the settings screen's Configure button produces, for EVERY plugin.

    Mirrors ``SettingsDialog._on_configure``, which now answers two different ways: a plugin that
    owns a bespoke dialog still gets one CONSTRUCTED here (that is the part only real Qt can
    check), and a plugin whose settings are declared fields is answered with a payload the
    settings page renders in place — so that half is checked by building the payload and
    asserting every field came out with a control the page knows how to draw.

    Driven off ``manager.plugins()`` rather than a hard-coded id list, so plugin number eight is
    covered the day it is registered — a hard-coded tuple of three is exactly how "constructs
    every dialog" quietly stopped being true.
    """
    from omnia.gui.shell.settings.form import CONTROLS, panel_payload

    built: dict[str, str] = {}
    for plugin in smoke.manager.plugins():
        if plugin.has_custom_config_dialog():
            dialog = plugin.custom_config_dialog(smoke.repo, None)
            assert (
                dialog is not None
            ), f"{plugin.id}: custom_config_dialog returned None"
        else:
            schema = plugin.config_schema()
            assert (
                schema
            ), f"{plugin.id}: no custom dialog and no config schema to render"
            settings = smoke.repo.feature_settings(plugin.id)
            payload = panel_payload(
                plugin_id=plugin.id,
                name=plugin.name or plugin.id,
                fields=schema,
                values=settings.dict() if settings is not None else {},
            )
            assert len(payload["fields"]) == len(schema), plugin.id
            for field in payload["fields"]:
                # A control the page has no renderer for draws as nothing at all, and a settings
                # row that is simply absent is the hardest kind of missing to notice.
                assert field["control"] in CONTROLS, (plugin.id, field)
            dialog = None
            built[plugin.id] = f"panel({len(payload['fields'])} fields)"
            continue
        built[plugin.id] = type(dialog).__name__
    assert set(built) == set(smoke.plugin_ids()), sorted(built)
    print(f"     {built}")


def _check_shortcut_capture(_smoke: OmniaSmoke) -> None:
    """The settings page's shortcut recorder, driven with real Qt key events.

    It stores Qt's portable text whatever the platform writes on screen, and gives Esc and
    Backspace their usual meaning instead of recording them. Only real Qt can say this: the
    unit tests have no ``QKeySequenceEdit`` to press keys into.
    """
    from aqt.qt import Qt
    from PyQt6.QtTest import QTest

    from omnia.gui.shell.settings.form.controls.shortcut_capture import (
        ShortcutCaptureDialog,
    )

    keys, mods = Qt.Key, Qt.KeyboardModifier

    def record(current: str, *presses: tuple) -> ShortcutCaptureDialog:
        dialog = ShortcutCaptureDialog(current, "Record shortcut", taken=lambda _v: [])
        dialog.show()
        for key, modifiers in presses:
            QTest.keyClick(dialog._edit, key, modifiers)
        return dialog

    chord = record("", (keys.Key_R, mods.ControlModifier | mods.ShiftModifier))
    assert chord.captured().value == "Ctrl+Shift+R", chord.captured()
    assert chord.captured().display, "no native spelling for Ctrl+Shift+R"
    chord.close()
    cleared = record("F9", (keys.Key_Backspace, mods.NoModifier))
    assert cleared.captured().value == "", cleared.captured()
    cleared.close()
    cancelled = record("F9", (keys.Key_Escape, mods.NoModifier))
    assert not cancelled.isVisible(), "Esc did not close the recorder"
    print(f"     Ctrl+Shift+R shows as {chord.captured().display!r}")


def _check_menu_reached_dialogs(smoke: OmniaSmoke) -> None:
    """The two dialogs reached from Anki's own menus rather than from Configure."""
    from omnia.core.intelligence.providers import ProviderHub
    from omnia.gui.intelligence.smart_notes.prompt import CustomPromptDialog
    from omnia.gui.reviewing.auto_flip.deck_options import AutoFlipDeckDialog
    from omnia.gui.shell.settings.dialog import SettingsDialog

    AutoFlipDeckDialog(
        smoke.anki.deck_id, smoke.repo.feature_settings("auto_flip"), None
    )
    CustomPromptDialog(
        ProviderHub(config=smoke.repo, scope="smart_notes"),
        kind="text",
        note_type="Basic",
        field_names=["Front", "Back"],
        target_field="Back",
        on_save=lambda _value: None,
        parent=None,
    )
    SettingsDialog(smoke.manager, None)


def _check_settings_panes(smoke: OmniaSmoke) -> None:
    """A category's settings, and Sync, as panes of the settings window, built on real Qt.

    Grading's settings are tabs of a pane (ADR-041): no card, a tab each, and a save through the
    window's own op writes the tab and re-applies its plugin. The AI settings are a page of their
    own drawn in a pane's frame: its document comes with its bridge, once, and a message it sends
    is answered by its own controllers.
    """
    import json as _json

    from omnia.gui.shell.settings.dialog import SettingsDialog

    window = SettingsDialog(smoke.manager, None)
    try:
        payload = window._on_open_pane({"id": "settings:Grading"})
        tabs = [tab["id"] for tab in payload["tabs"]]
        assert tabs == ["display_interval", "grading_status"], tabs
        answer = window._on_save_sections(
            {"sections": {"display_interval": {"show_interval": True}}}
        )
        assert answer == {}, answer
        assert smoke.repo.feature_settings("display_interval").show_interval is True
        assert smoke.manager.is_active("display_interval")

        page = window._on_open_pane({"id": "settings:AI"})["embed"]
        assert "parent.omniaEmbed.send" in page and "window.__SN_CATALOG" in page
        assert window._on_open_pane({"id": "settings:AI"}) == {}, "built twice"
        message = "omnia:" + _json.dumps(
            {"plugin": "ai_settings", "op": "account_data", "data": {}}
        )
        account = window._on_embed({"id": "settings:AI", "message": message})
        assert isinstance(account, dict) and "defaults" in account, account

        sync = window._on_open_pane({"id": "omnia:sync"})["embed"]
        assert "sync-page" in sync and "parent.omniaEmbed.send" in sync, sync[:200]
        copy = "omnia:" + _json.dumps(
            {"plugin": "sync", "op": "copy", "data": {"text": "168 191 591 45"}}
        )
        copied = window._on_embed({"id": "omnia:sync", "message": copy})
        assert copied == {"ok": True}, copied

        notes = window._on_open_pane({"id": "smart_notes"})["embed"]
        assert "sn-shell" in notes and "parent.omniaEmbed.send" in notes, notes[:200]
        listing = "omnia:" + _json.dumps(
            {"plugin": "smart_notes", "op": "list_note_types", "data": {}}
        )
        names = window._on_embed({"id": "smart_notes", "message": listing})
        assert names and "Basic" in names, names

        # Memory Stages' settings page: drawn whether it runs or not, its editor and its
        # check answered from the throwaway collection.
        stages = window._on_open_pane({"id": "memory_stage"})["embed"]
        assert "window.__MS" in stages and "parent.omniaEmbed.send" in stages
        editor = window._on_embed(
            {
                "id": "memory_stage",
                "message": "omnia:"
                + _json.dumps(
                    {
                        "plugin": "memory_stage",
                        "op": "note_type",
                        "data": {"name": "Basic"},
                    }
                ),
            }
        )
        assert [t["name"] for t in editor["templates"]] == ["Card 1"], editor
        assert isinstance(editor["checks"], list), editor

        # Note Maintenance's settings page: drawn whether it runs or not, a note type's tasks
        # answered from the throwaway collection's fields.
        upkeep = window._on_open_pane({"id": "note_maintenance"})["embed"]
        assert "window.__NM" in upkeep and "parent.omniaEmbed.send" in upkeep
        tasks = window._on_embed(
            {
                "id": "note_maintenance",
                "message": "omnia:"
                + _json.dumps(
                    {
                        "plugin": "note_maintenance",
                        "op": "note_type",
                        "data": {"name": "Basic"},
                    }
                ),
            }
        )
        assert tasks["tasks"] and tasks["missing"] is False, tasks

        # Cultivation's pane draws its page while it is off too (its settings can be set up
        # then), and its page builds on real Qt from the registered plugin.
        from omnia.gui.progress.cultivation.page import CultivationPage
        from omnia.gui.shell.kit.embedded import FrameHost

        if not smoke.manager.is_active("cultivation"):
            off = window._on_open_pane({"id": "cultivation"})
            assert "cv-page" in off.get("embed", ""), "nothing drawn while off"
        cards = CultivationPage(
            smoke.plugin("cultivation"),
            FrameHost(
                eval_js=lambda js: None,
                set_html=lambda html: None,
                parent_widget=lambda: window,
            ),
        )
        assert "cv-page" in cards.html() and set(cards.ops()) == {
            "refresh",
            "start_over",
            "start_date",
            "include_suspended",
        }
        cards.close()

        # A sample's pane: its state and buttons, its features' forms, from the shipped samples.
        sample = window._on_open_pane({"id": "sample:interview-speaking"})["sample"]
        # Not installed in the throwaway collection: Install only (Update shows for an update).
        assert [a["op"] for a in sample["actions"]] == ["install"], sample
        features = [f["id"] for f in sample["features"]]
        assert features == [
            "lesson_walk",
            "teacher_note",
            "thread_view",
            "step_through",
        ], sample
    finally:
        window.close()
    print(
        f"     Grading tabs: {tabs}; AI settings page {len(page)} chars and Sync's"
        f" {len(sync)} chars, each answering its ops; Interview Speaking's pane:"
        f" {sample['status']['label']}"
    )


def _check_guides_in_panes_and_one_language(smoke: OmniaSmoke) -> None:
    """A guide is answered to its pane as tabs; no window keeps a language switch of its own.

    Decision items 12, 14 and 15, on real Qt: the settings window answers Auto Flip's guide as
    one tab per section, and a sample's study guide likewise — its four sections, nothing added
    after them — and the windows that had an EN | VI (Memory Stages, a guide window) are built
    without one.
    """
    from aqt.qt import QPushButton

    from omnia.gui.shell.guides.dialog import open_plugin_guide
    from omnia.gui.shell.settings.dialog import SettingsDialog

    window = SettingsDialog(smoke.manager, None)
    try:
        guide = window._on_guide({"id": "auto_flip"})
        titles = [tab["title"] for tab in guide["tabs"]]
        assert titles[:2] == ["What it does", "Where"], titles
        assert all(tab["html"] for tab in guide["tabs"]), "an empty tab"
        assert "data:image/png;base64," in guide["tabs"][0]["html"], "no picture"
        study = window._on_guide({"id": "sample:ankivocabulary"})
        sections = [tab["title"] for tab in study["tabs"]]
        assert sections == [
            "How to use",
            "Watch out",
            "When something looks wrong",
            "Where",
        ], sections
        assert "data:image/png;base64," in study["tabs"][0]["html"], "no picture"
        assert not any("Recommended setup" in tab["html"] for tab in study["tabs"])
    finally:
        window.close()

    dialogs = [
        smoke.plugin("memory_stage").custom_config_dialog(smoke.repo, None),
        open_plugin_guide(smoke.plugin("auto_flip"), None),
    ]
    for dialog in dialogs:
        labels = {button.text() for button in dialog.findChildren(QPushButton)}
        assert not {"EN", "VI"} & labels, (type(dialog).__name__, sorted(labels))
        dialog.close()
    print(
        f"     Auto Flip's guide: {len(titles)} tabs; AnkiVocabulary's: {len(sections)};"
        f" {len(dialogs)} windows, no EN | VI"
    )


def _check_sample_feature_on_its_note_type(smoke: OmniaSmoke) -> None:
    """Conversation View, a sample feature (ADR-040): on the sample's note type and nowhere else.

    The Interview Speaking note type goes into the throwaway collection through the library's own
    installer, a thread note is added, and the library (always on, the features' host) restarts.
    That note's card gets the 💬 button; the Basic card, tagged as the same thread, does not —
    until Basic is switched on for it, through the library's own settings model.
    """
    from omnia.core.system import anki_compat
    from omnia.gui.samples.library.feature_settings import FeatureSettings
    from omnia.plugins.samples.library.catalog import SampleCatalog
    from omnia.plugins.samples.library.install.installer import (
        InstallMode,
        SampleInstaller,
    )
    from omnia.plugins.samples.sample import (
        ConversationViewFeature,
        FeatureDeclarations,
    )

    anki = smoke.anki
    col = anki.col
    catalog = SampleCatalog(_REPO / "docs" / "samples")
    installer = SampleInstaller(catalog.get("interview-speaking"))
    installer.apply(col, installer.plan(col, InstallMode.CREATE))
    # The question card a collection keeps from the sample's versions 1.x.
    model = col.models.by_name("Interview Speaking")
    col.models.add_field(model, col.models.new_field("Answer"))
    ask = col.models.new_template("Ask")
    ask["qfmt"], ask["afmt"] = "{{#Answer}}{{Prompt}}{{/Answer}}", "{{Answer}}"
    col.models.add_template(model, ask)
    col.models.update_dict(model)
    note = col.new_note(col.models.by_name("Interview Speaking"))
    note["Prompt"], note["Answer"] = "Why us?", "Because."
    note.tags = ["thread::mock", "thread-step::1", "thread-part::1"]
    col.add_note(note, anki.deck_id)
    # Read afresh: an earlier step may have changed Basic's fields since the stand-in kept it.
    basic = col.get_note(anki.note.id)
    basic.tags = ["thread::mock", "thread-step::2", "thread-part::1"]
    col.update_note(basic)
    basic_card = col.get_card(anki.card.id)

    def drawn(card: Any) -> str:
        anki.card_web.clear()
        anki.reviewer.state = "question"
        gui_hooks.reviewer_did_show_question(card)
        return anki.card_web.joined()

    smoke.manager.reload("sample_library")
    assert smoke.manager.is_active("sample_library")
    assert "omniaThreadView.render(" in drawn(
        note.cards()[0]
    ), "no button on the sample"
    assert "omniaThreadView.render(" not in drawn(basic_card), "a button on Basic"

    settings = FeatureSettings(
        ConversationViewFeature,
        FeatureDeclarations(catalog, smoke.repo, anki_compat.note_type_names(col)),
        smoke.repo,
    )
    rows = {**settings.rows(), "Basic": settings.new_row(["Front", "Back"])}
    rows["Basic"].update(question_field="Front", answer_field="Back")
    assert settings.save(settings.values(), rows, []) == ""
    smoke.manager.reload("sample_library")
    assert "omniaThreadView.render(" in drawn(basic_card), "Basic was switched on"
    handled, reply = smoke.bridge(
        "thread_view", "load", {"args": [str(note.id), "answer"]}
    )
    assert handled and reply["ok"], reply
    questions = [turn["questions"] for turn in reply["turns"]]
    assert questions == [["Why us?"], ["front"]], questions
    print(f"     turns read across note types: {questions}")


def _check_ankivocabulary_html5_audio_update(smoke: OmniaSmoke) -> None:
    """AnkiVocabulary 1.8.0 (ADR-102) against a real collection: migrate, Check Media, undo.

    The note type is installed, then given back a 1.7 shape (its ``Word (audio filename)``
    field, a note holding ``[sound:]`` + the file name). The library's update turns the note's
    audio into ``<audio src>``, removes the filename field, writes the templates exactly as the
    sample has them, and Check Media finds the file neither missing nor unused. Anki clears its
    undo queue on the schema change, which is why the dialog takes a backup first.
    """
    from omnia.core.language.notes import AudioTag
    from omnia.plugins.samples.library.catalog import SampleCatalog
    from omnia.plugins.samples.library.install.installer import (
        InstallMode,
        SampleInstaller,
    )

    col = smoke.anki.col
    sample = SampleCatalog(_REPO / "docs" / "samples").get("ankivocabulary")
    installer = SampleInstaller(sample)
    installer.apply(col, installer.plan(col, InstallMode.CREATE))
    model = col.models.by_name("AnkiVocabulary")
    col.models.add_field(model, col.models.new_field("Word (audio filename)"))
    col.models.update_dict(model)
    note = col.new_note(col.models.by_name("AnkiVocabulary"))
    note["Word"] = "resilient"
    note["Word (audio)"] = "[sound:smoke word.mp3]"
    note["Word (audio filename)"] = "smoke word.mp3"
    col.add_note(note, smoke.anki.deck_id)
    Path(col.media.dir(), "smoke word.mp3").write_bytes(b"ID3")

    plan = installer.plan(col, InstallMode.UPDATE)
    assert plan.diff.fields_to_remove == ("Word (audio filename)",), plan.diff
    installer.apply(col, plan)

    model = col.models.by_name("AnkiVocabulary")
    assert "Word (audio filename)" not in col.models.field_names(model)
    stored = {t["name"]: (t["qfmt"], t["afmt"]) for t in model["tmpls"]}
    assert stored == {t.name: (t.front, t.back) for t in sample.note_type.templates}
    assert col.get_note(note.id)["Word (audio)"] == AudioTag.html5("smoke word.mp3")
    assert col.get_note(note.id).cards()[0].question_av_tags() == []
    check = col.media.check()
    assert "smoke word.mp3" not in check.unused, check.unused
    assert "smoke word.mp3" not in check.missing, check.missing

    # Removing a field is a schema change, and Anki clears its undo queue on one: the way back
    # is the backup the dialog takes first (ADR-102), not Edit → Undo.
    assert not col.undo_status().undo, col.undo_status()
    print("     1.7 shape -> 1.8.0: converted, field gone, Check Media clean")


def _check_every_plugin_disables(smoke: OmniaSmoke) -> None:
    """Untick everything: a disabled feature must leave NO trace behind.

    This is the enforcement point for the teardown rule in CONVENTIONS Part 2 — and it cannot be
    checked anywhere else, because the traces are a real ``QMenu``, real ``gui_hooks`` and the
    live seams.
    """
    for plugin_id in smoke.plugin_ids():
        smoke.manager.set_enabled(plugin_id, False)

    assert smoke.active_ids() == set(), sorted(smoke.active_ids())
    assert not smoke.ease.has_transformers(), "an ease transformer outlived its plugin"
    assert (
        smoke.web.collect_js("question") == ""
    ), "a question-side asset was left behind"
    assert smoke.web.collect_js("answer") == "", "an answer-side asset was left behind"
    assert (
        smoke.anki.form.menuTools.actions() == []
    ), "a Tools-menu action was left behind"
    assert smoke.show("answer") == "", "the reviewer still receives JS"
    assert smoke.anki.bottom_web.evals == [], smoke.anki.bottom_web.evals
    assert smoke.grade(_EASY) == _EASY, "a grade is still being rewritten"


#: The run, in order. Later steps depend on earlier ones (the features must be on before their
#: surfaces exist; the staged typing grade must outlive no show-question, which clears it).
#: A picture the back of a card shows; Anki swaps ``#qa`` only once it has loaded.
_TINY_SVG = (
    "data:image/svg+xml;base64,"
    "PHN2ZyB4bWxucz0naHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmcnLz4="
)


def _check_voice_answer_survives_a_slow_back(_smoke: OmniaSmoke) -> None:
    """Voice Answer's answer side lands in the card Anki swaps in after its images load.

    Real Chromium and Anki's own ``reviewer.js``: ``_showAnswer`` swaps ``#qa`` in a queued
    action, only after the back's images and ``@import`` sheets have loaded. Anything appended
    right after ``reviewer_did_show_answer`` was wiped, and the Pronunciation check's button
    never appeared on a back with a picture. The snippets now join Anki's queue.
    """
    from aqt.qt import QEventLoop, QTimer, QUrl
    from aqt.utils import aqt_data_path
    from PyQt6.QtWebEngineCore import QWebEnginePage

    from omnia.plugins.reviewing.voice_answer.panel.pronunciation_view import (
        PronunciationView,
    )
    from omnia.plugins.reviewing.voice_answer.panel.view import VoiceView

    page = QWebEnginePage()

    def wait(ms: int, until: Any = None) -> None:
        loop = QEventLoop()
        if until is not None:
            until.connect(lambda *_a: loop.quit())
        QTimer.singleShot(ms, loop.quit)
        loop.exec()

    def ask(js: str) -> Any:
        seen: dict[str, Any] = {}
        loop = QEventLoop()
        page.runJavaScript(js, lambda value: (seen.update(value=value), loop.quit()))
        QTimer.singleShot(5000, loop.quit)
        loop.exec()
        return seen.get("value")

    page.setHtml(
        "<html><head><script>window.MathJax={startup:{promise:Promise.resolve()},"
        "typesetClear:function(){},typesetPromise:function(){return Promise.resolve();}};"
        # Anki's page bridges both names; reviewer.js calls bridgeCommand once a card shows.
        "window.pycmd=function(){};window.bridgeCommand=window.pycmd;</script>"
        "<script src='reviewer.js'></script></head>"
        "<body><div id='qa'></div></body></html>",
        QUrl.fromLocalFile(str(aqt_data_path() / "web" / "js") + "/"),
    )
    wait(10_000, page.loadFinished)
    answer_side = (
        VoiceView.render_js(
            {"transcript": "it will pay off", "coverage": None, "pending": []}
        )
        + PronunciationView.button_js()
    )
    backs = {
        "an image": f"<div>BACK</div><img src='{_TINY_SVG}'>",
        "an @import": "<style>@import url('missing.css');</style><div>BACK</div>",
    }
    for name, back in backs.items():
        page.runJavaScript(f"_showQuestion({json.dumps('<div>Q</div>')}, '', 'card');")
        wait(300)
        page.runJavaScript(f"_showAnswer({json.dumps(back)});")
        page.runJavaScript(answer_side)  # the web injector's eval, right after the hook
        wait(1200)
        drawn = ask(
            "[!!document.getElementById('omnia-voice-panel'),"
            " !!document.getElementById('omnia-pron-open')]"
        )
        assert drawn == [True, True], f"a back with {name}: panel, button = {drawn}"


_STEPS: tuple[tuple[str, Callable[[OmniaSmoke], None]], ...] = (
    ("manager.setup() (seams installed on real aqt)", _check_setup),
    ("enable EVERY plugin (active set)", _check_every_plugin_enables),
    ("web injector · question side = auto_flip only", _check_question_side_injection),
    (
        "web injector · answer side = auto_flip + answer_grading",
        _check_answer_side_injection,
    ),
    (
        "display_interval · grading-bar label + template payload",
        _check_display_interval_label,
    ),
    ("overdue_guard · caps a real grade", _check_overdue_guard_caps_a_grade),
    (
        "answer_grading + overdue_guard · composed through the pipeline",
        _check_answer_grading_composes_with_overdue_guard,
    ),
    ("auto_flip · Tools action, deck gear, media bridge", _check_auto_flip_surfaces),
    (
        "note_maintenance · Browser action + planned change",
        _check_note_maintenance_plans_a_change,
    ),
    ("word_lookup · loopback endpoint answers", _check_word_lookup_endpoint),
    (
        "word_lookup · per-client profile, live (no reload)",
        _check_word_lookup_per_client_profile,
    ),
    (
        "word_lookup · POST /generate (401 / 403 / 200)",
        _check_word_lookup_generate_endpoint,
    ),
    ("smart_notes · editor/menus + dialog ops", _check_smart_notes_surfaces),
    ("Configure dialog for EVERY plugin", _check_every_configure_dialog),
    ("AutoFlip deck / CustomPrompt / Settings dialogs", _check_menu_reached_dialogs),
    ("settings · a shortcut is recorded by pressing it", _check_shortcut_capture),
    (
        "voice_answer · panel + Pronunciation check survive a back with an image",
        _check_voice_answer_survives_a_slow_back,
    ),
    (
        "settings · Grading, AI, Sync, Smart Notes, Memory Stages, Note Maintenance,"
        " sample panes",
        _check_settings_panes,
    ),
    (
        "guides · read in their pane; one EN | VI switch",
        _check_guides_in_panes_and_one_language,
    ),
    (
        "sample_library · Conversation View on its note types only",
        _check_sample_feature_on_its_note_type,
    ),
    (
        "sample_library · AnkiVocabulary 1.8.0 audio update + Check Media",
        _check_ankivocabulary_html5_audio_update,
    ),
    ("disable EVERY plugin (no trace left)", _check_every_plugin_disables),
)


def main() -> int:
    """Run every step against a throwaway collection; return the process exit code."""
    workdir = Path(tempfile.mkdtemp(prefix="omnia-smoke-"))
    anki = AnkiStandIn.build(workdir)
    smoke = OmniaSmoke(anki, workdir)
    runner = SmokeRunner()
    for label, check in _STEPS:
        runner.step(label, lambda check=check: check(smoke))
    anki.col.close()
    return runner.report()


# Guarded so the module can be IMPORTED for its stand-in and dialog-building helpers without
# running the whole smoke as a side effect. Running the file directly is unchanged.
if __name__ == "__main__":
    sys.exit(main())
