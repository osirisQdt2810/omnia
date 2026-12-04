"""The settings page in Omnia's language: the EN | VI switch, the Vietnamese render, the redraw.

The page builder is pure and tested directly; the dialog's ``set-language`` handler through a
subclass that sets the fields Qt would, as the other settings-dialog tests do.
"""

from __future__ import annotations

import json
import re
import shutil

import pytest

from omnia.core import i18n
from omnia.core.i18n import Text
from omnia.gui.settings.categories import CATEGORY_STYLES
from omnia.gui.settings.html import (
    HEADER_ACTIONS,
    PluginCardModel,
    build_settings_html,
    category_key,
)


def _card(plugin_id: str = "fake", **kw) -> PluginCardModel:
    values = {
        "id": plugin_id,
        "name": "Fake Feature",
        "description": Text("Does a fake thing.", "Làm một việc giả."),
        "tooltip": Text(
            "**What it is**\n- A fake.\n\n**Example**\nA case.",
            "**Đây là gì**\n- Một thứ giả.\n\n**Ví dụ**\nMột ca.",
        ),
        "enabled": True,
        "active": True,
        "configurable": True,
        "usage": Text("Turn it on.", "Bật nó lên."),
        "has_guide": True,
    }
    values.update(kw)
    return PluginCardModel(**values)


def _page(view: str = "") -> str:
    groups = [("Reviewing", [_card()]), ("AI", [_card("other")])]
    return build_settings_html(groups, dark=False, view=view)


def _body(html: str) -> str:
    """The markup without the inlined stylesheet and script."""
    return re.sub(r"<(style|script)>.*?</\1>", "", html, flags=re.S)


class TestTheSwitch:
    def test_it_sits_in_the_header_before_sync(self):
        html = _page()

        switch = html.index('class="omnia-lang"')
        assert html.index('class="omnia-header-actions"') < switch
        assert switch < html.index('data-action="sync"')

    def test_the_language_the_page_is_in_is_pressed(self):
        english = _page()
        i18n.set_language("vi")
        vietnamese = _page()

        assert 'data-lang="en" aria-pressed="true"' in english
        assert 'data-lang="vi" aria-pressed="false"' in english
        assert 'data-lang="vi" aria-pressed="true"' in vietnamese

    def test_each_button_sends_set_language_and_is_named_in_its_own_language(self):
        html = _page()

        for code, label, name in i18n.LANGUAGES:
            assert re.search(
                rf'data-op="set-language" data-lang="{code}"[^>]*aria-label="{name}">{label}<',
                html,
            )

    def test_the_page_script_bakes_the_language_in(self):
        i18n.set_language("vi")

        assert 'window.__OMNIA_LANG = "vi";' in _page()

    def test_the_page_locks_the_switch_while_a_panel_is_open(self):
        js = _page().split("<script>", 1)[1]

        assert "lockLanguage(true)" in js and "lockLanguage(false)" in js


class TestTheVietnamesePage:
    @pytest.fixture
    def html(self) -> str:
        i18n.set_language("vi")
        return _page()

    def test_plugin_text_is_vietnamese(self, html):
        assert "Làm một việc giả." in html
        assert "Một thứ giả." in html and "Đây là gì" in html
        assert "Bật nó lên." in html
        assert "Does a fake thing." not in html
        assert "Turn it on." not in html

    def test_the_plugin_name_stays_english(self, html):
        assert "Fake Feature" in html

    def test_no_category_shows_its_english_blurb_or_title(self, html):
        body = _body(html)
        for name in ("Reviewing", "AI"):
            style = CATEGORY_STYLES[name]
            assert style.blurb not in body, name
            assert style.blurb.vi in body, name
            assert f">{style.title.vi}<" in body.replace("</h2>", "<"), name

    def test_the_header_and_actions_are_vietnamese(self, html):
        body = _body(html)
        label = HEADER_ACTIONS[0][1]
        assert f"<span>{label.vi}</span>" in body
        assert "Bộ công cụ đa năng" in body
        assert "Cài đặt" in body

    def test_the_card_furniture_is_vietnamese(self, html):
        body = _body(html)
        for english, vietnamese in [
            ("Configure…", "Thiết lập…"),
            ("Back", "Quay lại"),
            ("How to use", "Cách dùng"),
            ("Details →", "Chi tiết →"),
            (">Stop<", ">Dừng<"),
            ("active", "đang chạy"),
        ]:
            assert vietnamese in body, english
        assert "Configure…" not in body and "Details →" not in body

    def test_the_tile_sentence_keeps_its_number_for_the_script(self, html):
        assert '<b class="omnia-tile-on">1</b>/1 đang bật' in html

    def test_the_static_template_carries_its_vietnamese(self, html):
        assert 'data-vi="Hủy">Cancel<' in html
        assert 'data-vi="Lưu">Save<' in html


class TestReopeningOnAView:
    def test_a_category_handle_opens_that_category(self):
        key = category_key("AI", ["Reviewing", "AI"])

        html = _page(view=key)

        assert 'data-view="category"' in html
        assert re.search(r'id="omnia-landing"[^>]* hidden>', html)
        section = re.search(
            rf'<section class="omnia-category" data-category="{key}"[^>]*>', html
        )
        assert section and " hidden" not in section.group(0)
        other = category_key("Reviewing", ["Reviewing", "AI"])
        assert re.search(
            rf'<section class="omnia-category" data-category="{other}"[^>]* hidden>',
            html,
        )

    @pytest.mark.parametrize("view", ["", "nowhere-9", '"><script>'])
    def test_anything_else_opens_the_landing(self, view):
        html = _page(view=view)

        assert 'data-view="landing"' in html
        assert not re.search(r'id="omnia-landing"[^>]* hidden>', html)
        assert '<script>"' not in html


class _Child:
    def __init__(self) -> None:
        self.relanguaged = 0

    def relanguage(self) -> None:
        self.relanguaged += 1


class _Repo:
    def __init__(self, *, fail: bool = False) -> None:
        self.sections: dict = {}
        self.fail = fail

    def raw_section(self, section: str) -> dict:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict) -> None:
        if self.fail:
            raise OSError("read-only")
        self.sections.setdefault(section, {}).update(values)


@pytest.fixture
def dialog():
    """A SettingsDialog with its fields set directly — no Qt, no webview."""
    from tests.gui.aqt_stubs import install_gui_stubs

    install_gui_stubs()
    from omnia.gui.settings.dialog import SettingsDialog

    class _Dialog(SettingsDialog):
        def __init__(self, repo: _Repo) -> None:  # deliberately NOT SettingsDialog's
            self._manager = type("M", (), {"config": repo})()
            self._jobs_shown = {"x": (1, "", False)}
            self._sync_shown = (5, "tip")
            self._shown_language = i18n.language()
            self.children = [_Child(), object()]
            self.rendered: list[str] = []
            self.titles: list[str] = []
            self.evaluated: list[str] = []

        def _render(self, view: str = "") -> str:
            self.rendered.append(view)
            return "<html>"

        def set_html(self, html: str) -> None:
            pass

        def setWindowTitle(self, title: str) -> None:
            self.titles.append(title)

        def findChildren(self, _cls) -> list:
            return self.children

        def eval_js(self, script: str) -> None:
            self.evaluated.append(script)

    return _Dialog


class TestSetLanguage:
    def test_it_is_routed(self, dialog):
        from omnia.gui.settings.dialog import HANDLERS, SettingsDialog

        assert callable(getattr(SettingsDialog, HANDLERS["set-language"], None))

    def test_it_switches_remembers_and_redraws_on_the_same_view(self, dialog):
        repo = _Repo()
        window = dialog(repo)

        window._on_set_language({"language": "vi", "view": "ai-1"})

        assert i18n.language() == "vi"
        assert repo.sections == {"ui": {"language": "vi"}}
        assert window.rendered == ["ai-1"]
        assert window.titles == ["Omnia — Bộ công cụ đa năng"]
        assert [c.relanguaged for c in window.children[:1]] == [1]

    def test_what_was_pushed_into_the_old_page_is_pushed_again(self, dialog):
        window = dialog(_Repo())

        window._on_set_language({"language": "vi", "view": ""})

        assert window._jobs_shown == {}
        assert window._sync_shown == (None, "")

    def test_a_failed_write_still_switches(self, dialog):
        window = dialog(_Repo(fail=True))

        window._on_set_language({"language": "vi", "view": ""})

        assert i18n.language() == "vi"
        assert window.rendered == [""]

    @pytest.mark.parametrize("code", ["fr", "", None])
    def test_an_unknown_language_changes_nothing(self, dialog, code):
        repo = _Repo()
        window = dialog(repo)

        window._on_set_language({"language": code, "view": ""})

        assert i18n.language() == "en"
        assert repo.sections == {} and window.rendered == []

    def test_a_mirror_pressed_in_a_modal_window_redraws_the_page_after_it(self, dialog):
        window = dialog(_Repo())

        class _Plugin:
            id = "word_mastery"

            def custom_config_dialog(self, _repo, _parent):
                class _Modal:
                    def exec(self) -> bool:
                        i18n.set_language("vi")  # its EN / VI was pressed
                        return False

                return _Modal()

        window._open_custom_dialog(_Plugin())

        assert window.evaluated == ['window.omniaSettings.rerender("vi");']

    def test_another_window_switching_asks_the_page_to_redraw(self, dialog):
        window = dialog(_Repo())
        i18n.set_language("vi")

        window._language_changed_elsewhere()

        assert window.evaluated == [
            "window.omniaSettings.rerender(" + json.dumps("vi") + ");"
        ]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestTheControlsShowChoiceLabels:
    """settings.js draws `choiceLabels` and saves `choices` — the shipped functions, in node."""

    def _run(self, field: dict, lang: str = "en") -> dict:
        from tests.gui.settings.test_html import _DOM_STUB, _extract, _run_js

        script = (
            _DOM_STUB
            + f"window.__OMNIA_LANG = {json.dumps(lang)};\n"
            + _extract("labelFor", "segmentedControl")
            + f"""
const built = segmentedControl({json.dumps(field)});
console.log(JSON.stringify({{texts: built.node.children.map((b) => b.textContent),
                            read: built.read()}}));
"""
        )
        return _run_js(script)

    def test_a_label_is_shown_and_the_stored_value_saved(self):
        out = self._run(
            {
                "value": "semi_auto",
                "choices": ["auto", "semi_auto", ""],
                "choiceLabels": ["Tự động", "Bán tự động", ""],
            }
        )

        assert out == {
            "texts": ["Tự động", "Bán tự động", "Omnia’s default"],
            "read": "semi_auto",
        }

    def test_the_empty_choice_reads_in_the_pages_language(self):
        out = self._run({"value": "", "choices": [""], "choiceLabels": [""]}, "vi")

        assert out["texts"] == ["Mặc định của Omnia"]

    def test_a_payload_without_labels_shows_the_values(self):
        out = self._run({"value": "a", "choices": ["a", "b"]})

        assert out["texts"] == ["a", "b"]


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestASwitchMadeElsewhereWaitsForTheOpenPanel:
    """settings.js keeps a language chosen while a config panel is open — shipped source, node."""

    def test_it_is_applied_once_the_panel_closes(self):
        from tests.gui.settings.test_html import _extract, _run_js

        script = (
            """
const sent = [];
const timers = [];
const buttons = [{disabled: true}];
const window = {setTimeout(cb) { timers.push(cb); }};
const document = {
  body: {dataset: {view: "config"}},
  querySelectorAll: () => buttons,
  querySelector: () => ({getAttribute: () => "grading-1"}),
};
function send(op, data) { sent.push([op, data]); }
let pendingLang = "";
"""
            + _extract("currentView", "setLanguage", "lockLanguage", "releaseLanguage")
            + """
setLanguage("vi");                       // another window switched; the panel is open
const whileOpen = sent.length;
releaseLanguage();                       // the panel closes...
document.body.dataset.view = "category"; // ...and its caller shows the category again
timers.forEach((cb) => cb());
releaseLanguage();                       // a second close has nothing left to apply
timers.slice(1).forEach((cb) => cb());
console.log(JSON.stringify({whileOpen, sent, unlocked: !buttons[0].disabled}));
"""
        )

        out = _run_js(script)

        assert out["whileOpen"] == 0
        assert out["sent"] == [
            ["set-language", {"language": "vi", "view": "grading-1"}]
        ]
        assert out["unlocked"]
