"""Every pane of the settings window survives a language switch, both ways (EN → VI → EN).

A switch draws the settings page anew on the pane that was on screen (``set-language``): the new
page's script opens that pane again (``open-pane``) and draws what Python answers. A script that
fails on the page it redraws leaves the pane blank and the switches, rows and sidebar dead; that
was seen on Note Maintenance. So the REAL page is drawn here (every registered feature, the
shipped samples, Omnia's own panes) in each language, on each of its panes in turn, and the
shipped page script is run on it (``tests/fake_dom.js``). A pane added later is covered without
anyone listing it.

A page with a Save bar of its own, drawn in a pane's frame, is not drawn over while it holds
unsaved changes: the switch shows it and says to save or revert first.

No Qt: the dialog is built with ``__new__``, as the other settings-dialog tests do; the pages a
pane draws in its frame are stand-ins (each real page tests its own ``omniaUnsaved``).
"""

from __future__ import annotations

import json
import re
import shutil
import tempfile
import types
from html.parser import HTMLParser
from pathlib import Path

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.components.config import ConfigLoader, ConfigRepository  # noqa: E402
from omnia.core.language import i18n  # noqa: E402
from omnia.core.language.guides import GuideCatalog  # noqa: E402
from omnia.core.registry import COMPONENT_REGISTRY  # noqa: E402
from omnia.gui.samples.sample_library.pane import SamplePanes  # noqa: E402
from omnia.gui.shell.kit.assets import with_i18n  # noqa: E402
from omnia.gui.shell.kit.embedded import EmbeddedFrames, EmbeddedPage  # noqa: E402
from omnia.gui.shell.settings import dialog as settings_dialog  # noqa: E402
from omnia.gui.shell.settings import document as settings_html  # noqa: E402
from omnia.gui.shell.settings.dialog import SettingsDialog  # noqa: E402
from omnia.gui.shell.settings.form.undo import SettingsUndo  # noqa: E402
from omnia.gui.shell.settings.page.status_lines import StatusLines  # noqa: E402
from omnia.plugins.samples.sample_library.catalog import (  # noqa: E402
    SampleCatalog,
)
from tests.conftest import REPO_ROOT, FakeHost  # noqa: E402


class _FramedPage(EmbeddedPage):
    """What a pane's frame draws here: a stand-in document."""

    def __init__(self, _host) -> None:
        pass

    def html(self) -> str:
        return "<html><head></head><body>framed page</body></html>"

    def ops(self):
        return {}


class _Reader:
    @staticmethod
    def note_types() -> list[str]:
        return ["Basic"]

    @staticmethod
    def same_name(_sample, _names):
        return None

    @staticmethod
    def names_of(_name):
        return None


def _settings_window(config_dir: Path, tools_dir: Path) -> SettingsDialog:
    """The settings window over a real config: every registered feature, the shipped samples."""
    repo = ConfigRepository(ConfigLoader(config_dir))
    plugins = [cls() for cls in COMPONENT_REGISTRY.values()]
    guides = GuideCatalog(REPO_ROOT / "docs" / "guidance")
    window = SettingsDialog.__new__(SettingsDialog)
    window._manager = FakeHost(
        lambda: plugins,
        config=repo,
        is_active=lambda _id: True,
        reload=lambda _id: None,
        provider_view=lambda _id: None,
    )
    window._pane = ""
    window._undo = SettingsUndo()
    window._guide_catalog = guides
    window._status_lines = StatusLines(str)
    window._samples = SamplePanes(
        repo,
        guides,
        catalog=SampleCatalog(REPO_ROOT / "docs" / "samples"),
        tools_dir=tools_dir,
        reader=_Reader(),
    )
    window.setWindowTitle = lambda _title: None
    window.eval_js = lambda _js: None
    # The real window's framed panes, by the same ids, each drawing the stand-in.
    framed = [
        *(
            settings_dialog.SETTINGS_PANE_PREFIX + category
            for category in window._embedded_pages()
        ),
        *window._omnia_pages(),
        *window._feature_pages(),
    ]
    window._frames = EmbeddedFrames(
        {pane: _FramedPage for pane in framed},
        eval_js=window.eval_js,
        parent_widget=lambda: window,
    )
    window._pane_scripts = {}
    return window


_PANE = re.compile(r'<section class="omnia-pane[^"]*" data-pane="([^"]+)"([^>]*)>')


def _panes_drawn() -> list[tuple[str, bool]]:
    """Every pane the real page draws, and whether it is a framed page: read when collected."""
    with tempfile.TemporaryDirectory() as scratch:
        config = Path(scratch) / "config"
        config.mkdir()
        for template in (REPO_ROOT / "config").glob("*.example.toml"):
            shutil.copy(template, config / template.name)
        page = _settings_window(config, Path(scratch) / "tools")._render()
    return [
        (pane, 'data-kind="embedded"' in rest) for pane, rest in _PANE.findall(page)
    ]


_PANES = _panes_drawn()
_FRAMED = [pane for pane, framed in _PANES if framed]


@pytest.fixture
def window(config_dir, tmp_path, monkeypatch) -> SettingsDialog:
    import aqt

    monkeypatch.setattr(
        aqt, "mw", types.SimpleNamespace(pm=types.SimpleNamespace(profile={}))
    )
    monkeypatch.setattr(
        "omnia.gui.shell.settings.form.choices.collection.CollectionChoices.read",
        lambda: None,
    )
    # Qt writes a shortcut for the platform; the stubbed QKeySequence cannot.
    from omnia.gui.shell.settings.ops import config as config_ops
    from omnia.gui.shell.settings.ops import samples as sample_ops
    from omnia.gui.shell.settings.ops import sections as sections_ops

    for module in (settings_dialog, config_ops, sample_ops, sections_ops):
        monkeypatch.setattr(module, "describe_shortcut", str)
    return _settings_window(config_dir, tmp_path / "tools")


class _Markup(HTMLParser):
    """The page's body as fake-DOM statements (``make``), its scripts and styles left out."""

    _VOID = {"input", "br", "img", "meta", "link", "hr", "source", "col", "wbr"}
    _SKIP = {"script", "style", "template"}
    _FLAGS = ("hidden", "checked", "disabled")

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.lines: list[str] = []
        self._parents = ["document.body"]
        self._made = 0
        self._skipping = 0
        self._in_body = False

    def handle_starttag(self, tag, attrs):
        values = {key: value or "" for key, value in attrs}
        if tag == "body":
            self._in_body = True
            self.lines += [
                f"document.body.setAttribute({json.dumps(k)}, {json.dumps(v)});"
                for k, v in values.items()
            ]
            return
        if tag in self._SKIP:
            self._skipping += 1
        if not self._in_body or self._skipping:
            return
        self._made += 1
        name = f"n{self._made}"
        plain = {k: v for k, v in values.items() if k not in (*self._FLAGS, "value")}
        self.lines.append(
            f"const {name} = make({self._parents[-1]}, {json.dumps(tag)}, {json.dumps(plain)});"
        )
        for flag in self._FLAGS:
            if flag in values:
                self.lines.append(
                    f"{name}.{flag} = true; {name}.setAttribute('{flag}', '');"
                )
        if tag in ("input", "textarea", "select"):
            self.lines.append(f"{name}.value = {json.dumps(values.get('value', ''))};")
        if tag not in self._VOID:
            self._parents.append(name)

    def handle_endtag(self, tag):
        if tag in self._SKIP:
            self._skipping = max(0, self._skipping - 1)
            return
        open_here = self._in_body and not self._skipping and tag not in self._VOID
        if open_here and len(self._parents) > 1:
            self._parents.pop()

    def handle_data(self, data):
        if (
            self._in_body
            and not self._skipping
            and data.strip()
            and len(self._parents) > 1
        ):
            self.lines.append(f"{self._parents[-1]}._text += {json.dumps(data)};")


def _dom(html: str) -> str:
    markup = _Markup()
    markup.feed(html)
    return "\n".join(markup.lines)


#: What fake_dom.js lacks that the settings page script uses (as test_shell_script supplies it).
_BROWSER = """
const _create = document.createElement;
document.createElement = function (tag) {
  const node = _create(tag);
  node.style.setProperty = function (k, v) { node.style[k] = v; };
  node.style.removeProperty = function (k) { delete node.style[k]; };
  return node;
};
document.createTextNode = function (text) {
  const node = _create("#text");
  node.textContent = text;
  return node;
};
Node.prototype.focus = function () {};
Node.prototype.closest = function (selector) {
  for (let node = this; node && node.classList; node = node.parentNode) {
    if (matches(node, selector)) { return node; }
  }
  return null;
};
window.setTimeout = function () {};
window.clearTimeout = function () {};
document.body.dataset = {};
"""

#: Python's bridge: `open-pane` answered as the dialog answered it, every other op with {}.
_BRIDGE = """
const ANSWER = %(answer)s;
pycmd = function (message, cb) {
  const envelope = JSON.parse(message.slice("omnia:".length));
  calls.push(envelope);
  if (cb) { cb(envelope.op === "open-pane" ? ANSWER : {}); }
};
function ops() { return calls.map(function (c) { return c.op; }); }
function paneNode(id) {
  return document.querySelectorAll(".omnia-pane").filter(function (p) {
    return p.getAttribute("data-pane") === id;
  })[0];
}
function shown() {
  const pane = document.querySelectorAll(".omnia-pane").filter(function (p) { return !p.hidden; })[0];
  return pane ? pane.getAttribute("data-pane") : "";
}
function press(lang) {
  fire(document.querySelectorAll('[data-op="set-language"]').filter(function (b) {
    return b.getAttribute("data-lang") === lang;
  })[0], "click");
}
function toastText() {
  const node = document.getElementById("omnia-toast");
  return node && !node.hidden ? node.querySelector(".omnia-toast-text").textContent : "";
}
"""


def _script() -> str:
    return with_i18n(settings_html.page_script())


def _drawn_on(window, run_in_page, pane: str, lang: str, *checks: str) -> list:
    """Draw the page in ``lang`` on ``pane``, as a switch does, run its script, then ``checks``."""
    i18n.set_language(lang)
    page = window._render(view=pane)
    answer = window._on_open_pane({"id": pane})
    return run_in_page(
        _BROWSER,
        _dom(page),
        _BRIDGE % {"answer": json.dumps(answer)},
        _script(),
        *checks,
    )


#: Each direction of a switch: the language the page is drawn in, and the one pressed there.
_DIRECTIONS = [("en", "vi"), ("vi", "en")]


class TestWhatIsCovered:
    def test_every_kind_of_pane_is_found_on_the_real_page(self):
        found = {pane for pane, _framed in _PANES}

        # A feature's form, a feature's own page, a category's tabs and page, a sample, the
        # Samples list, the Features pane and Sync: the panes this test exists for are there.
        assert {
            "auto_flip",
            "note_maintenance",
            "word_mastery",
            "smart_notes",
            "settings:Grading",
            "settings:AI",
            "samples:library",
            "samples:features",
            "omnia:sync",
        } <= found
        assert any(pane.startswith("sample:") for pane in found)
        assert {
            "note_maintenance",
            "word_mastery",
            "smart_notes",
            "settings:AI",
        } <= set(_FRAMED)


@pytest.mark.parametrize(("lang", "other"), _DIRECTIONS)
@pytest.mark.parametrize("pane", [pane for pane, _framed in _PANES])
class TestEveryPaneAfterASwitch:
    def test_it_is_drawn_and_the_window_still_answers(
        self, window, run_in_page, pane, lang, other
    ):
        (state,) = _drawn_on(
            window,
            run_in_page,
            pane,
            lang,
            f"const PANE = {json.dumps(pane)};",
            # What the redrawn page shows: its pane, asked for, and its page in its frame.
            "const frame = paneNode(PANE).querySelector('.omnia-embed-frame');"
            "const state = {shown: shown(), view: document.body.dataset.view,"
            " opened: calls.filter(function (c) { return c.op === 'open-pane'; })"
            ".map(function (c) { return c.data.id; }),"
            " framed: frame ? String(frame.srcdoc || '').indexOf('framed page') >= 0 : null};",
            # An edit on its form, when it has one: a change waiting is saved before a switch.
            "const field = paneNode(PANE).querySelectorAll('input').filter(function (i) {"
            " return i.getAttribute('role') !== 'switch' && (i.type === 'text' ||"
            " i.type === 'number'); })[0];"
            "if (field) { field.value = '3'; fire(field, 'input'); fire(field, 'change'); }",
            # A feature's switch on the overview still reaches Python.
            "const toggle = document.querySelectorAll('input[role=\"switch\"]').filter("
            "function (s) { return !!s.closest('.omnia-frow'); })[0];"
            "toggle.checked = !toggle.checked; fire(toggle, 'change');",
            # The other language: asked for, on this pane.
            f"press({json.dumps(other)});"
            "state.ops = ops(); state.switched = calls.filter(function (c) {"
            " return c.op === 'set-language'; }).map(function (c) { return c.data; });"
            "out.push(state);",
        )

        assert state["shown"] == pane and state["view"] == "pane"
        assert state["opened"] == [pane]
        assert state["framed"] in (None, True), "its page was not drawn in its frame"
        assert "toggle" in state["ops"]
        assert [(s["language"], s["view"]) for s in state["switched"]] == [
            (other, pane)
        ]
        saves = [i for i, op in enumerate(state["ops"]) if op.startswith("save-")]
        assert all(i < state["ops"].index("set-language") for i in saves)


@pytest.mark.parametrize(("lang", "other"), _DIRECTIONS)
@pytest.mark.parametrize("pane", _FRAMED)
class TestAFramedPageWithUnsavedChanges:
    def test_the_switch_shows_it_and_waits_until_it_is_saved_or_reverted(
        self, window, run_in_page, pane, lang, other
    ):
        held, released = _drawn_on(
            window,
            run_in_page,
            pane,
            lang,
            f"const PANE = {json.dumps(pane)};",
            # Its page loaded in its frame, with an edit not saved; the overview on screen.
            "let UNSAVED = true;"
            "const frame = paneNode(PANE).querySelector('.omnia-embed-frame');"
            "frame.setAttribute('data-loaded', 'true');"
            "frame.contentWindow = {omniaUnsaved: function () { return UNSAVED; }};"
            "window.omniaSettings.openPane('');",
            f"press({json.dumps(other)});"
            "out.push({shown: shown(), toast: toastText(),"
            " switched: ops().indexOf('set-language') >= 0});",
            # Saved or reverted: the switch goes ahead.
            f"UNSAVED = false; press({json.dumps(other)});"
            "out.push({switched: ops().indexOf('set-language') >= 0});",
        )

        name = re.search(
            rf'id="omnia-pane-title-{re.escape(pane)}"[^>]*>([^<]+)<', window._render()
        )
        assert held["shown"] == pane and held["switched"] is False
        assert name is not None and name.group(1) in held["toast"]
        assert released == {"switched": True}
