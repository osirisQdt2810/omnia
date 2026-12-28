"""Test harness: stub ``aqt``/``anki`` so Omnia imports headless, and shared fixtures.

Anki's GUI (``aqt``) can't run headless, so we inject lightweight fake modules into
``sys.modules`` *before* any ``omnia`` import. Pure logic doesn't touch these; the glue
(ease pipeline install, web injector hooks, entry point) imports cleanly against them.
"""

from __future__ import annotations

import os
import sys
import types
from pathlib import Path
from typing import Optional

import pytest

# --- make `import omnia` resolve to src/omnia ---------------------------------------
#: The checkout's root and its ``src/`` folder. A test reaches the repo through these, never
#: through ``Path(__file__).parents[N]``: that depth changes whenever a test file moves.
REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_ROOT = REPO_ROOT / "src"
if str(SRC_ROOT) not in sys.path:
    sys.path.insert(0, str(SRC_ROOT))

# Mirror Anki's runtime: the add-on's third-party deps come ONLY from the repo-root
# vendor/universal (Anki's bundled Python has no pip packages). Appending it — exactly as the
# deployed add-on does at startup — means a test that imports a runtime dep (pydantic, tomli_w,
# rsa, pyasn1) uses the VENDORED copy, so the suite can't falsely pass on a pip package that
# wouldn't exist in Anki. Only the test RUNNER (pytest) need be installed in the host
# interpreter. See also the hermetic guard in tests/core/intelligence/providers/test_anki_runtime.py,
# which proves this with site-packages stripped.
_VENDOR = REPO_ROOT / "vendor" / "universal"
if _VENDOR.is_dir() and str(_VENDOR) not in sys.path:
    sys.path.append(str(_VENDOR))


def pytest_configure(config: pytest.Config) -> None:
    """Fail fast when CI asks for node (``OMNIA_REQUIRE_NODE=1``) and it is not on PATH.

    The page-script tests skip without node, which is right on a laptop but would let CI go
    green while silently not running them.
    """
    import shutil

    if os.environ.get("OMNIA_REQUIRE_NODE") == "1" and shutil.which("node") is None:
        raise pytest.UsageError("OMNIA_REQUIRE_NODE=1 but node is not on PATH")


class FakeHook:
    """Stand-in for an ``aqt.gui_hooks`` hook: supports append/remove and manual firing."""

    def __init__(self) -> None:
        self._callbacks: list = []

    def append(self, cb) -> None:
        self._callbacks.append(cb)

    def remove(self, cb) -> None:
        if cb in self._callbacks:
            self._callbacks.remove(cb)

    def count(self) -> int:
        return len(self._callbacks)

    def fire(self, *args, **kwargs):
        """Invoke callbacks; for filter hooks, thread the first arg through each return."""
        result = args[0] if args else None
        for cb in list(self._callbacks):
            out = cb(*args, **kwargs)
            if out is not None:
                result = out
        return result


class FakeReviewer:
    """Minimal reviewer whose ``_answerCard`` records the ease it ultimately receives."""

    def __init__(self, card=None) -> None:
        self.card = card
        # Anki's own _answerCard grades only while the answer side is showing.
        self.state = "answer"
        self.answered_with: list = []
        self.enter_calls = 0

    def _answerCard(self, ease: int) -> None:
        self.answered_with.append(ease)

    def onEnterKey(self) -> None:  # mirrors Anki's method name
        self.enter_calls += 1


def _install_anki_stubs() -> None:
    if "aqt" in sys.modules:
        return

    gui_hooks = types.SimpleNamespace(
        profile_did_open=FakeHook(),
        profile_will_close=FakeHook(),
        reviewer_did_show_question=FakeHook(),
        reviewer_did_show_answer=FakeHook(),
        card_will_show=FakeHook(),
        reviewer_will_answer_card=FakeHook(),
        reviewer_will_compare_answer=FakeHook(),
        reviewer_did_answer_card=FakeHook(),
        reviewer_will_end=FakeHook(),
        webview_did_receive_js_message=FakeHook(),
        reviewer_will_play_question_sounds=FakeHook(),
        reviewer_will_play_answer_sounds=FakeHook(),
        av_player_did_end_playing=FakeHook(),
        av_player_will_play=FakeHook(),
        av_player_will_play_tags=FakeHook(),
        audio_will_replay=FakeHook(),
        browser_will_show_context_menu=FakeHook(),
        browser_menus_did_init=FakeHook(),
        browser_sidebar_will_show_context_menu=FakeHook(),
        # Bespoke per-feature UIs (smart_notes editor, answer_grading stats, auto_flip decks).
        editor_did_init_buttons=FakeHook(),
        editor_will_show_context_menu=FakeHook(),
        editor_did_load_note=FakeHook(),
        overview_will_render_content=FakeHook(),
        deck_browser_will_show_options_menu=FakeHook(),
        state_did_change=FakeHook(),
        theme_did_change=FakeHook(),
        state_shortcuts_will_change=FakeHook(),
        state_did_undo=FakeHook(),
        webview_did_inject_style_into_page=FakeHook(),
        sync_did_finish=FakeHook(),
        operation_did_execute=FakeHook(),
        day_did_change=FakeHook(),
    )

    aqt = types.ModuleType("aqt")
    aqt.mw = None  # tests that need mw set it themselves
    aqt.gui_hooks = gui_hooks

    reviewer_mod = types.ModuleType("aqt.reviewer")
    reviewer_mod.Reviewer = FakeReviewer
    aqt.reviewer = reviewer_mod

    operations_mod = types.ModuleType("aqt.operations")

    class QueryOp:  # minimal synchronous stand-in
        def __init__(self, *, parent=None, op=None, success=None):
            self._op = op
            self._success = success
            self._failure = None

        def with_progress(self, *_a, **_k):
            return self

        def failure(self, cb):
            self._failure = cb
            return self

        def run_in_background(self):
            try:
                result = self._op(None) if self._op else None
            except Exception as exc:  # route to failure like real QueryOp
                if self._failure:
                    self._failure(exc)
                return
            if self._success:
                self._success(result)

    operations_mod.QueryOp = QueryOp
    aqt.operations = operations_mod

    # aqt.qt: just the Qt symbols Omnia's seams import lazily (Tools-menu action + shortcut).
    qt_mod = types.ModuleType("aqt.qt")

    class _FakeAction:
        def __init__(self, label, _parent=None) -> None:
            self.label = label
            self._checkable = False
            self._checked = False
            self._shortcut = None
            self._handlers: list = []
            self.triggered = types.SimpleNamespace(connect=self._handlers.append)

        def setCheckable(self, value) -> None:
            self._checkable = value

        def setChecked(self, value) -> None:
            self._checked = value

        def isChecked(self) -> bool:
            return self._checked

        def setShortcut(self, value) -> None:
            self._shortcut = value

        # The three below exist so `anki_compat.shortcut_already_taken` can run for real
        # instead of being monkeypatched away: it reads a shortcut off every QAction on the
        # main window and prints the action's text.
        def shortcut(self):
            return self._shortcut

        def text(self) -> str:
            return self.label

        def setText(self, value) -> None:
            self.label = value

        def setParent(self, parent) -> None:
            self.parent = parent
            if parent is None and self in _FakeMainWindow.registry:
                _FakeMainWindow.registry.remove(self)

        def deleteLater(self) -> None:
            self.setParent(None)

        def trigger(self) -> None:
            for handler in list(self._handlers):
                handler()

    class _FakeKeySequence:
        """Enough of ``QKeySequence`` to be compared and asked whether it is empty.

        The previous stub was ``lambda value: value``, which made the real
        ``shortcut_already_taken`` raise on ``.isEmpty()`` and fall into its own blanket
        ``except`` — so the seam looked tested while nothing but the fixture's lambda ran.
        """

        def __init__(self, value="") -> None:
            self.value = "" if value is None else str(value)

        def isEmpty(self) -> bool:
            return not self.value

        def __eq__(self, other) -> bool:
            return isinstance(other, _FakeKeySequence) and other.value == self.value

        def __hash__(self) -> int:
            return hash(self.value)

        def __repr__(self) -> str:
            return f"_FakeKeySequence({self.value!r})"

    class _FakeMainWindow:
        """A stand-in ``mw`` whose Tools menu records actions, like the real parenting does."""

        registry: list = []

        def __init__(self) -> None:
            type(self).registry = []
            menu = types.SimpleNamespace(
                addAction=self._add, removeAction=self._remove, actions=list
            )
            self.form = types.SimpleNamespace(menuTools=menu)
            # An action can also sit on the window itself: its key works, no menu lists it.
            # Both are recorded alike here: a test that must tell a listed action from an
            # unlisted one watches the menu's own call (tests/core/system/anki_compat/test_ui.py).
            self.addAction, self.removeAction = self._add, self._remove

        def _add(self, action) -> None:
            action.parent = self
            type(self).registry.append(action)

        def _remove(self, action) -> None:
            # Qt's removeAction detaches from the MENU and leaves the action parented to the
            # window — which is exactly the leak the disposal in remove_tools_menu_action
            # exists to close, so the fake must not tidy up on its own.
            pass

        def findChildren(self, _cls) -> list:
            return list(type(self).registry)

    qt_mod.QAction = _FakeAction
    qt_mod.QKeySequence = _FakeKeySequence
    qt_mod.FakeMainWindow = _FakeMainWindow

    class _FakeTimer:
        """Stand-in for ``aqt.qt.QTimer``: ``singleShot`` runs the closure inline in tests."""

        @staticmethod
        def singleShot(_ms, fn) -> None:
            fn()

    qt_mod.QTimer = _FakeTimer
    aqt.qt = qt_mod

    # aqt.sound: an av_player whose queue depth tests can set to gate audio-aware arming.
    sound_mod = types.ModuleType("aqt.sound")
    sound_mod.av_player = types.SimpleNamespace(_enqueued=[])
    aqt.sound = sound_mod

    sys.modules["aqt"] = aqt
    sys.modules["aqt.reviewer"] = reviewer_mod
    sys.modules["aqt.operations"] = operations_mod
    sys.modules["aqt.qt"] = qt_mod
    sys.modules["aqt.sound"] = sound_mod

    # anki.hooks: backend (collection) hooks — smart_notes' integration gateway subscribes to
    # note_will_be_added here (fires on every col.add_note, incl. AnkiConnect's addNote).
    anki_mod = types.ModuleType("anki")
    anki_hooks_mod = types.ModuleType("anki.hooks")
    anki_hooks_mod.note_will_be_added = FakeHook()
    # Every render: Memory Stages swaps the reviewer's card for its template copy's render.
    anki_hooks_mod.card_did_render = FakeHook()
    anki_hooks_mod.field_filter = FakeHook()
    anki_mod.hooks = anki_hooks_mod
    # anki.errors: the backend exception a shim has to catch (a deleted note is NOT found).
    anki_errors_mod = types.ModuleType("anki.errors")

    class NotFoundError(Exception):
        """Stand-in for ``anki.errors.NotFoundError``."""

    class InvalidInput(Exception):  # noqa: N818 - its name in Anki
        """Stand-in for ``anki.errors.InvalidInput`` (an undo step that is gone)."""

    anki_errors_mod.NotFoundError = NotFoundError
    anki_errors_mod.InvalidInput = InvalidInput
    anki_mod.errors = anki_errors_mod
    # anki.collection: the OpChanges a CollectionOp must return even when it wrote nothing.
    anki_collection_mod = types.ModuleType("anki.collection")

    class OpChanges:
        """Stand-in for ``anki.collection.OpChanges``: empty is 'nothing changed'."""

        def __init__(self, **changed) -> None:
            self.__dict__.update(changed)

    anki_collection_mod.OpChanges = OpChanges

    class AddNoteRequest:
        """Stand-in for ``anki.collection.AddNoteRequest``: a note and its deck."""

        def __init__(self, note, deck_id):
            self.note, self.deck_id = note, deck_id

    anki_collection_mod.AddNoteRequest = AddNoteRequest
    anki_mod.collection = anki_collection_mod
    sys.modules["anki"] = anki_mod
    sys.modules["anki.hooks"] = anki_hooks_mod
    sys.modules["anki.errors"] = anki_errors_mod
    sys.modules["anki.collection"] = anki_collection_mod


_install_anki_stubs()


# --- shared fixtures ----------------------------------------------------------------
@pytest.fixture(scope="session", autouse=True)
def _temp_files_inside_pytest(tmp_path_factory):
    """Point ``tempfile`` at a folder inside pytest's own base temp for the whole session.

    Code under test makes temp folders it cleans on a teardown a test may never reach (a staged
    media sample is removed on the pane's ``dispose()``). Without this every run left them in the
    system temp folder, thousands after a few weeks; pytest keeps only its last few base temps.
    """
    import tempfile

    before = tempfile.tempdir
    tempfile.tempdir = str(tmp_path_factory.mktemp("tempfile"))
    yield
    tempfile.tempdir = before


@pytest.fixture(autouse=True)
def _clean_service_registry():
    """Leave ``core/components/services``' cross-plugin registry exactly as it was found (ADR-019).

    It is process-global mutable state, so any test that runs a real ``on_enable`` — enabling
    smart_notes publishes ``smart_notes.regeneration`` — leaves that capability resolvable for
    every test that follows, including the ones asserting a consumer degrades when NOBODY
    provides. ADR-019 promised "a fixture that clears it"; the only one lived in
    ``tests/core/components/services/test_registry.py``, which is the single file no other test could dirty.

    Captures the module OBJECT before yielding, so a test that swaps ``sys.modules`` entry for a
    stub (``publish_regeneration`` / ``hide_regeneration``) still gets the real dict restored.
    """
    from omnia.core.components.services import registry as services

    before = dict(services._SERVICES)
    yield
    services._SERVICES.clear()
    services._SERVICES.update(before)


@pytest.fixture(autouse=True)
def _english_interface():
    """Start and end every test in English (``core/language/i18n``'s language is process state).

    A test that switches Omnia to Vietnamese — the settings switch, a VI render test — would
    otherwise leave every test after it asserting English against Vietnamese text.
    """
    from omnia.core.language import i18n

    i18n.set_language(i18n.DEFAULT_LANGUAGE)
    yield
    i18n.set_language(i18n.DEFAULT_LANGUAGE)


@pytest.fixture(autouse=True)
def _portable_shortcuts(monkeypatch):
    """Write shortcuts as Windows and Linux do (``Ctrl+Z``) on every CI leg, macOS included.

    ``ShortcutLabel`` follows the computer it runs on, so a test asserting the words a label
    says would pass on two legs and fail on the third. A test about the macOS glyphs names the
    platform itself (``ShortcutLabel("darwin")``) or patches this back.
    """
    from omnia.core.language.i18n import shortcuts

    monkeypatch.setattr(shortcuts, "this_platform", lambda: "linux")


@pytest.fixture
def gui_hooks():
    """The fake ``aqt.gui_hooks`` namespace (reset between tests)."""
    import aqt

    for name, value in list(vars(aqt.gui_hooks).items()):
        if isinstance(value, FakeHook):
            setattr(aqt.gui_hooks, name, FakeHook())
    return aqt.gui_hooks


def _seed_config_dir(dest: Path) -> Path:
    """Copy the tracked ``*.example.toml`` templates into ``dest`` and return it.

    Gives each test an isolated config directory: ``ConfigLoader.ensure_live_files`` then
    creates the live files from these templates, so the fixture is clean and uses NO real
    credentials.
    """
    import shutil

    src = REPO_ROOT / "config"
    for template in src.glob("*.example.toml"):
        shutil.copy(template, dest / template.name)
    return dest


@pytest.fixture
def config_repo(tmp_path):
    """A ConfigRepository over an isolated config dir seeded from the bundled templates."""
    from omnia.core.components.config import ConfigLoader, ConfigRepository

    return ConfigRepository(ConfigLoader(_seed_config_dir(tmp_path)))


class FakeHttpClient:
    """Injectable fake HTTP client: records calls, returns canned/routed responses.

    Pass ``json``/``data`` for a fixed response, or ``responder(method, url, body, headers)``
    for per-call routing (used by the provider sweep).
    """

    def __init__(self, *, json=None, data=b"", responder=None) -> None:
        self.calls: list = []
        self._json = json if json is not None else {}
        self._data = data
        self._responder = responder

    def post_json(self, url, payload, *, headers=None):
        self.calls.append(("post_json", url, payload, headers))
        if self._responder:
            return self._responder("post_json", url, payload, headers)
        return self._json

    def post_form(self, url, fields, *, headers=None):
        self.calls.append(("post_form", url, fields, headers))
        if self._responder:
            return self._responder("post_form", url, fields, headers)
        return self._json

    def post_multipart(self, url, fields, files, *, headers=None):
        self.calls.append(
            ("post_multipart", url, {"fields": fields, "files": files}, headers)
        )
        if self._responder:
            return self._responder("post_multipart", url, fields, headers)
        return self._json

    def post_json_for_bytes(self, url, payload, *, headers=None):
        self.calls.append(("post_json_for_bytes", url, payload, headers))
        if self._responder:
            return self._responder("post_json_for_bytes", url, payload, headers)
        return self._data

    def post_bytes(self, url, body, content_type, *, headers=None):
        self.calls.append(("post_bytes", url, content_type, headers))
        if self._responder:
            return self._responder("post_bytes", url, body, headers)
        return self._data

    def get_bytes(self, url, *, params=None, headers=None):
        self.calls.append(("get_bytes", url, params, headers))
        if self._responder:
            return self._responder("get_bytes", url, params, headers)
        return self._data

    def get_json(self, url, *, params=None, headers=None):
        self.calls.append(("get_json", url, params, headers))
        if self._responder:
            return self._responder("get_json", url, params, headers)
        return self._json

    def post_json_lines(self, url, payload, *, headers=None, timeout=None):
        # ``data`` (or the responder's bytes) is the whole streamed body, split into lines.
        self.calls.append(("post_json_lines", url, payload, headers))
        if self._responder:
            body = self._responder("post_json_lines", url, payload, headers)
        else:
            body = self._data
        return iter(body.splitlines())

    def put_json(self, url, payload, *, headers=None):
        self.calls.append(("put_json", url, payload, headers))
        if self._responder:
            return self._responder("put_json", url, payload, headers)
        return self._json

    def delete_json(self, url, *, headers=None):
        self.calls.append(("delete_json", url, None, headers))
        if self._responder:
            return self._responder("delete_json", url, None, headers)
        return self._json


class FakeHost(types.SimpleNamespace):
    """A stand-in for ``PluginManager`` in settings-window tests: hosts a list of components.

    ``components`` is the list, or a callable that builds it on every ask (fresh instances).
    ``plugins()`` returns the features among them — a test's own plain stand-in counts as one —
    in the order given; ``components()`` all of them and ``component(id)`` one, as the real
    manager answers. Anything else the window reads (``config``, ``reload``…) is a keyword.
    """

    def __init__(self, components=(), **attrs) -> None:
        super().__init__(**attrs)
        self._components = components

    def components(self) -> list:
        items = self._components() if callable(self._components) else self._components
        return list(items)

    def plugins(self) -> list:
        from omnia.core.plugin import Component, FeaturePlugin

        return [
            c
            for c in self.components()
            if isinstance(c, FeaturePlugin) or not isinstance(c, Component)
        ]

    def component(self, component_id: str):
        return next((c for c in self.components() if c.id == component_id), None)


class FakeCard:
    """A duck-typed card for pure-logic tests."""

    def __init__(
        self, *, ivl: int = 0, mod: int = 0, id: int = 1, type: int = 2
    ) -> None:
        self.ivl = ivl
        self.mod = mod
        self.id = id
        # Anki card state: 0=new 1=learning 2=review 3=relearning (attr really named `type`).
        self.type = type


@pytest.fixture
def fake_card():
    return FakeCard


@pytest.fixture
def deployed_addon(tmp_path, monkeypatch) -> Path:
    """An empty add-on folder that :func:`omnia.addon_dir` answers, as in a deployed install.

    A test puts the siblings it needs (``samples``, ``guidance``, ``models``, the manifest) in
    it. Without this fixture ``addon_dir()`` is ``src/omnia``, the checkout layout.
    """
    import omnia

    addon = tmp_path / "addons21" / "omnia"
    addon.mkdir(parents=True)
    monkeypatch.setattr(omnia, "_ADDON_DIR", addon)
    return addon


@pytest.fixture
def run_in_page():
    """``run(*chunks)``: JavaScript run in node after ``tests/fake_dom.js``; returns its ``out``.

    For the reviewer seams' page scripts (bottom bar, popover, card slot): the chunks are the
    real statements the seam sends, plus a test's own checks pushed onto ``out``. Skips without
    node, as the other script tests do.
    """
    import json
    import shutil
    import subprocess

    node = shutil.which("node")
    if node is None:
        pytest.skip("needs node")
    dom = (Path(__file__).resolve().parent / "fake_dom.js").read_text(encoding="utf-8")

    def run(*chunks: str) -> list:
        script = "\n".join([dom, *chunks, "console.log(JSON.stringify(out));"])
        # on stdin, not `-e`: the script outgrows Windows' 32k command line (WinError 206)
        done = subprocess.run(
            [node, "-"],
            input=script,
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=60,
        )
        assert done.returncode == 0, done.stderr
        return json.loads(done.stdout)

    return run


# --- LLM provider test support ------------------------------------------------------
# The provider "contract" tests (tests/core/intelligence/providers/llm/test_llm.py) run the SAME
# functional assertions against two providers: a FakeLLMProvider (always, free) and the
# REAL configured provider (marked `llm`, auto-skipped without credentials). No flags — both
# subclasses are always collected, so the suite covers every case it can in the current env.
# Imported here (not at top) so the Anki stubs are installed first; base.py is a pure module.
from omnia.core.intelligence.providers.llm.provider import (  # noqa: E402
    LLMProvider as _LLMProvider,
)


class FakeLLMProvider(_LLMProvider):
    """A canned LLMProvider: deterministic, no network. Subclasses the real ABC so the
    contract's ``isinstance(LLMProvider)`` assertion is meaningful."""

    name = "fake"

    def __init__(self, text: str = "pong", image: bytes = b"\x89PNG-fake") -> None:
        self._text = text
        self._image = image

    def generate_text(
        self,
        prompt: str,
        *,
        system: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: Optional[int] = None,
    ) -> str:
        return self._text

    def generate_image(self, prompt: str, *, size: str = "1024x1024") -> bytes:
        return self._image


# Imported here (after the stubs) for the same reason as _LLMProvider; base.py is pure.
from omnia.core.intelligence.providers.tts.provider import (  # noqa: E402
    TTSProvider as _TTSProvider,
)


class FakeTTSProvider(_TTSProvider):
    """A canned TTSProvider: deterministic, no network. Subclasses the real ABC so the TTS
    contract's ``isinstance(TTSProvider)`` assertion is meaningful (the fake context).
    """

    name = "fake"
    audio_ext = "mp3"

    def __init__(self, audio: bytes = b"ID3-fake-audio") -> None:
        self._audio = audio

    def synthesize(
        self,
        text: str,
        *,
        lang: Optional[str] = None,
        voice: Optional[str] = None,
        speed: float = 1.0,
    ) -> bytes:
        return self._audio


def _real_config_dir() -> Path:
    # The add-on's LIVE config lives under the INSTALLED add-on's user_files/config (ADR-006 —
    # preserved across Anki updates), not under this checkout: scripts.packaging.install_addon
    # creates user_files as a REAL directory inside the assembled addons21/omnia folder (so it
    # survives a re-link from any checkout), never a symlink back to the repo. A repo-root
    # user_files/config some checkouts still carry is a stale manual copy that drifts from the
    # live one (wrong active provider, rotated keys) — reading it silently sent real calls to
    # the wrong provider with a stale key. Resolve the actual Anki profile instead (``ANKI_BASE``
    # wins, same as the installer); set ``OMNIA_TEST_CONFIG`` to use neither.
    from scripts.packaging.anki_folders import AnkiFolders

    return AnkiFolders.addons() / "omnia" / "user_files" / "config"


def llm_sub_has_credentials(provider: str, sub) -> bool:
    """Return True if the ``[llm.<provider>]`` subsection has enough config for a real call."""
    if sub is None:
        return False
    if provider == "gemini_vertex":
        return bool(sub.project) and bool(sub.access_token or sub.credentials_path)
    return bool(getattr(sub, "api_key", ""))


def has_llm_credentials(llm_settings) -> bool:
    """Return True if the active LLM provider has enough config to make a real call."""
    return llm_sub_has_credentials(llm_settings.provider, llm_settings.active())


def _real_repo_and_override():
    """A ConfigRepository over the gitignored live config dir holding real credentials.

    Creds come only from the live ``user_files/config/providers.toml`` (gitignored) — or a config
    directory named by ``OMNIA_TEST_CONFIG`` — never the tracked ``*.example.toml`` templates,
    so secrets are never sourced from a committable file. The returned path is the live
    ``providers.toml`` so callers can gate on its existence.
    """
    from omnia.core.components.config import ConfigLoader, ConfigRepository

    config_dir = (
        Path(os.environ["OMNIA_TEST_CONFIG"])
        if "OMNIA_TEST_CONFIG" in os.environ
        else _real_config_dir()
    )
    repo = ConfigRepository(ConfigLoader(config_dir))
    return repo, config_dir / "providers.toml"


def real_llm_provider_or_skip():
    """Build the REAL configured LLM provider, or ``pytest.skip`` if creds are absent.

    Credentials are read from the gitignored live config only — never from the tracked
    ``*.example.toml`` templates — so a live, billable ``@llm`` run can't be triggered by (or
    leak) the repo's shipped config:

    * env ``OMNIA_TEST_CONFIG`` → a config DIRECTORY holding your live ``providers.toml`` with
      ``[llm.<provider>]`` creds, or
    * the add-on's gitignored ``user_files/config/providers.toml`` (what the running add-on
      writes when you configure providers in Anki).

    The tracked ``providers.example.toml`` still supplies non-secret defaults (provider, model
    ids); only the live credential file decides whether this runs or skips.
    """
    from omnia.core.intelligence.providers import ProviderHub

    repo, user_file = _real_repo_and_override()
    llm = repo.llm_settings()
    if not (user_file.exists() and has_llm_credentials(llm)):
        pytest.skip(
            f"no credentials for LLM provider {llm.provider!r}: put them in the live config — "
            f"set OMNIA_TEST_CONFIG to a config directory with a providers.toml holding "
            f"[llm.{llm.provider}] creds, or configure providers in Anki (writes "
            f"user_files/config/providers.toml) — to run @llm tests"
        )
    _skip_if_endpoint_down(getattr(llm.active(), "base_url", ""))
    return ProviderHub(llm, repo.tts_settings()).llm()


def _skip_if_endpoint_down(base_url: str) -> None:
    """``pytest.skip`` when ``base_url``'s host does not accept a connection.

    A self-hosted endpoint (this machine's omnia-infer, a home server) is often simply not
    running; that is the developer's setup today, not a failure of the code under test, and
    some callers (the Assistant, the language detector) swallow the error into their result,
    so ``call_or_xfail`` cannot see it. One TCP connect decides, before the test runs.
    """
    import socket
    from urllib.parse import urlsplit

    parts = urlsplit(base_url or "")
    if not parts.hostname:
        return
    port = parts.port or (443 if parts.scheme == "https" else 80)
    try:
        socket.create_connection((parts.hostname, port), timeout=3).close()
    except OSError as exc:
        pytest.skip(
            f"the configured endpoint is not reachable ({exc.__class__.__name__})"
        )


def real_llm_subsection_or_skip(provider: str):
    """Return the real ``[llm.<provider>]`` settings subsection, or skip if creds are absent.

    Reads the ACTUAL configured values (model ids, key/project) so tests assert against the
    real config rather than fabricated placeholders.
    """
    repo, user_file = _real_repo_and_override()
    sub = getattr(repo.llm_settings(), provider, None)
    if not (user_file.exists() and llm_sub_has_credentials(provider, sub)):
        pytest.skip(f"no credentials for LLM provider {provider!r}")
    return sub


def real_llm_provider_for_or_skip(provider: str, *, http=None):
    """Build LLM ``provider`` from the real merged config, or skip if its creds are absent.

    Used by the real-provider SWEEP (every credentialed provider is exercised live; others
    skip individually). Pass ``http`` to inject a (fake) HTTP client for an OFFLINE wiring
    test that still uses the real configured model/credentials but makes no network call.
    """
    from omnia.core.intelligence.providers import ProviderHub

    repo, user_file = _real_repo_and_override()
    llm = repo.llm_settings()
    if not (
        user_file.exists()
        and llm_sub_has_credentials(provider, getattr(llm, provider, None))
    ):
        pytest.skip(
            f"no credentials for LLM provider {provider!r} (skip in real sweep)"
        )
    return ProviderHub(
        llm.copy(update={"provider": provider}), repo.tts_settings(), http=http
    ).llm()


def _can_reach(host: str, port: int, timeout: float = 3.0) -> bool:
    """True if a TCP connection to ``host:port`` succeeds (a cheap network/up check)."""
    import socket

    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _tts_unavailable_reason(provider: str, repo, user_file) -> Optional[str]:
    """Why the real ``provider`` TTS can't run here (or None if it can)."""
    if provider == "google_translate":
        # Free, no creds — needs only network (that IS the test); skip if offline.
        return None if _can_reach("translate.google.com", 443) else "no network"
    if provider in ("openai", "openrouter", "openai_compatible"):
        sub = getattr(repo.tts_settings(), provider, None)
        return None if (sub and sub.api_key) else f"no api_key for TTS {provider!r}"
    if provider == "google_cloud":
        gv = repo.llm_settings().gemini_vertex
        ok = user_file.exists() and llm_sub_has_credentials("gemini_vertex", gv)
        return None if ok else "no [llm.gemini_vertex] Google auth for google_cloud TTS"
    if provider == "edge_tts":
        # Free Microsoft Edge voices over a PURE-STDLIB client (no edge-tts pip package, no
        # aiohttp — it ships with the add-on). Needs only network; skip if the host is offline.
        return (
            None
            if _can_reach("speech.platform.bing.com", 443)
            else "no network for edge_tts"
        )
    if provider == "viettts":
        # Local self-hosted open-source server (the user runs `pip install viet-tts`); skip
        # unless a server is actually reachable at the configured base_url.
        from urllib.parse import urlsplit

        base = getattr(repo.tts_settings().viettts, "base_url", "")
        parts = urlsplit(base)
        host, port = parts.hostname or "127.0.0.1", parts.port or 8298
        return (
            None
            if _can_reach(host, port, timeout=1.0)
            else "viet-tts server not running (start it / pip install viet-tts)"
        )
    return f"unknown TTS provider {provider!r}"


def llm_provider_params():
    """Parametrize cases, one per LLM provider (every LLM provider needs an API today)."""
    from omnia.core.intelligence.providers import available_llm_providers

    return [pytest.param(name) for name in available_llm_providers()]


def tts_provider_params():
    """Parametrize cases per TTS provider; mark ``tts`` those needing an API/creds.

    Keyed/cloud providers carry ``@pytest.mark.tts``. The keyless ones that still call a
    third-party service (google_translate, edge_tts) carry ``live_endpoint``: CI runners get
    403s from them (Edge TTS refuses every datacenter connection), and that marker is how CI
    leaves such tests out. Offline ones (piper) stay unmarked and always run.
    """
    from omnia.core.intelligence.providers import (
        available_tts_providers,
        available_tts_providers_requiring_api,
    )

    requiring = set(available_tts_providers_requiring_api())

    def marks(name: str) -> tuple:
        if name in requiring:
            return (pytest.mark.tts,)
        if name in _KEYLESS_NETWORK_TTS:
            return (pytest.mark.live_endpoint,)
        return ()

    return [pytest.param(name, marks=marks(name)) for name in available_tts_providers()]


#: Keyless TTS providers that reach a third-party service rather than synthesising locally.
_KEYLESS_NETWORK_TTS = frozenset({"edge_tts", "google_translate"})


def assert_valid_audio(audio, ext: str) -> None:
    """Assert ``audio`` is real, non-trivial audio in the ``ext`` container (by magic bytes)."""
    assert isinstance(audio, (bytes, bytearray)), f"audio is {type(audio)}"
    assert len(audio) > 500, f"audio too small to be real speech: {len(audio)} bytes"
    if ext == "mp3":
        head = bytes(audio[:3])
        frame_sync = len(audio) > 1 and audio[0] == 0xFF and (audio[1] & 0xE0) == 0xE0
        assert head == b"ID3" or frame_sync, f"not MP3 (head={head!r})"
    elif ext == "wav":
        assert audio[:4] == b"RIFF" and audio[8:12] == b"WAVE", "not a WAV file"


def real_tts_subsection_or_skip(provider: str):
    """Return the real ``[tts.<provider>]`` settings subsection, or skip if it can't run here."""
    repo, user_file = _real_repo_and_override()
    reason = _tts_unavailable_reason(provider, repo, user_file)
    if reason:
        pytest.skip(reason)
    return getattr(repo.tts_settings(), provider, None)


def real_tts_provider_for_or_skip(provider: str, *, http=None):
    """Build TTS ``provider`` from the real merged config, or skip if it can't run here.

    Pass ``http`` to inject a (fake) client for an OFFLINE wiring test that uses the real
    configured values/credentials but makes no network call.
    """
    from omnia.core.intelligence.providers import ProviderHub

    repo, user_file = _real_repo_and_override()
    reason = _tts_unavailable_reason(provider, repo, user_file)
    if reason:
        pytest.skip(f"{reason} (skip in real TTS sweep)")
    return ProviderHub(
        repo.llm_settings(),
        repo.tts_settings().copy(update={"provider": provider}),
        http=http,
    ).tts()


# A real call failed because of a transient/quota/budget LIMIT (not a wiring bug) if its
# status is 402/429/5xx, or the message names a quota/rate/token/billing/no-text condition. Per
# the user: such cases are `xfail` (we still record the test + the case), not hard failures —
# a provider declining for billing (OpenRouter at $0 credit → HTTP 402) is an environmental
# constraint, not a code bug, so it must not red the suite.
# (HTTP 402/429/5xx are matched by STATUS CODE below — not as bare "402"/"503" substrings, which
# would false-xfail any message that merely contains those digits.)
_LIMIT_STATUS = frozenset({402, 429, 500, 502, 503, 504})
_LIMIT_MARKERS = (
    "quota",
    "rate limit",
    "rate-limit",
    "resource_exhausted",
    "resource exhausted",
    "max_tokens",
    "max tokens",
    "returned no text",
    "timed out",
    "timeout",
    "temporarily",
    "overloaded",
    "network error",
    "connection refused",
    "connection reset",
    "insufficient",
    "insufficient_quota",
    "payment required",
    "billing",
    "credit",
)


def is_provider_limit_error(exc: Exception) -> bool:
    """True if ``exc`` is a transient/quota/token limit rather than a wiring bug."""
    if getattr(exc, "status_code", None) in _LIMIT_STATUS:
        return True
    msg = str(exc).lower()
    return any(marker in msg for marker in _LIMIT_MARKERS)


def call_or_xfail(fn, *args, **kwargs):
    """Run a real provider call; ``pytest.xfail`` on a quota/rate/token/transient limit.

    The user's policy: a real provider hitting quota or a token-budget limit is a KNOWN,
    expected case — record it as ``xfail`` (the test still exists and ran) rather than failing
    the suite. Genuine errors (bad payload, auth bug, malformed response) still raise → fail.
    """
    from omnia.core.intelligence.providers import ProviderError

    try:
        return fn(*args, **kwargs)
    except ProviderError as exc:
        if is_provider_limit_error(exc):
            pytest.xfail(
                f"provider limit (quota/rate/token/transient): {str(exc)[:200]}"
            )
        raise


@pytest.fixture
def config_dir(tmp_path):
    """A temp directory holding the repo's ``*.example.toml``, for a real ConfigRepository.

    Six fixtures grew their own copy of this, and four pointed at ``src/omnia/config`` — a path
    that has not existed since the non-source data moved to the repo root. ``Path.glob`` on a
    missing directory yields nothing and raises nothing, so those two seeded no templates and
    ran against a bare directory while describing themselves as running against a real config
    dir. They passed either way, which is what made it invisible.

    One copy of the path now, and it refuses to be wrong quietly.
    """
    import shutil

    src = REPO_ROOT / "config"
    templates = sorted(src.glob("*.example.toml"))
    assert templates, f"no config templates under {src}"
    # Its own subdirectory, as in the add-on (`config/` beside the package), so `tmp_path`
    # stays free for the scratch files a test brings — a credential to import, a second store.
    target = tmp_path / "config"
    target.mkdir()
    for template in templates:
        shutil.copy(template, target / template.name)
    return target


@pytest.fixture(autouse=True)
def _forget_prompt_support():
    """Each test asks a server afresh whether its model reads a prompt (a class-level cache)."""
    from omnia.core.intelligence.providers.stt.openai_compatible.api import (
        PromptSupport,
    )

    PromptSupport.forget()
    yield
    PromptSupport.forget()


@pytest.fixture(autouse=True)
def _forget_upload_refusals():
    """Each test starts with no server known to refuse FLAC or scoring (class-level sets)."""
    from omnia.core.intelligence.providers.infer.hearing import ScoreSupport
    from omnia.core.intelligence.providers.stt.upload import FlacSupport

    FlacSupport.forget()
    ScoreSupport.forget()
    yield
    FlacSupport.forget()
    ScoreSupport.forget()
