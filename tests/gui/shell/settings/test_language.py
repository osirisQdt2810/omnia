"""The settings page in Omnia's language: the EN | VI switch, the Vietnamese render, the redraw.

The page builder is pure and tested directly; the dialog's ``set-language`` handler through a
subclass that sets the fields Qt would, as the other settings-dialog tests do.
"""

from __future__ import annotations

import json
import re
import shutil
import types

import pytest

from omnia.core.language import i18n
from omnia.core.language.i18n import Text
from omnia.gui.shell.kit.embedded import EmbeddedFrames
from omnia.gui.shell.settings.categories import CATEGORY_STYLES
from omnia.gui.shell.settings.document import build_settings_html
from omnia.gui.shell.settings.page import SYNC
from tests.gui.shell.settings.page.fixtures import feature


def _feature(plugin_id: str = "fake", **kw):
    values = {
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
        "status_line": Text("Question 3 s", "Câu hỏi 3 giây"),
    }
    values.update(kw)
    return feature(plugin_id, **values)


def _page(view: str = "") -> str:
    groups = [("Reviewing", [_feature()]), ("AI", [_feature("other")])]
    return build_settings_html(groups, dark=False, view=view)


def _body(html: str) -> str:
    """The markup without the inlined stylesheet and script."""
    return re.sub(r"<(style|script)>.*?</\1>", "", html, flags=re.S)


class TestTheSwitch:
    def test_it_sits_at_the_foot_of_the_sidebar(self):
        html = _page()

        switch = html.index('class="omnia-lang"')
        assert html.index('class="omnia-side-foot"') < switch
        assert html.index('data-pane="omnia:sync"') < switch < html.index("</aside>")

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

    def test_the_page_saves_a_waiting_change_before_it_switches(self):
        js = _page().split("<script>", 1)[1]
        switch = js[js.index("function setLanguage(") :]

        # Every form on the page: a feature's, or each tab of a settings pane.
        assert "flushAll(function () {" in switch[: switch.index("\n  }\n")]


class TestTheVietnamesePage:
    @pytest.fixture
    def html(self) -> str:
        i18n.set_language("vi")
        return _page()

    def test_plugin_text_is_vietnamese(self, html):
        assert "Làm một việc giả." in html
        assert "Một thứ giả." in html and "Đây là gì" in html
        assert "Bật nó lên." in html
        assert "Câu hỏi 3 giây" in html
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
            assert f">{style.title.vi}<" in body, name

    def test_the_sidebar_and_its_windows_are_vietnamese(self, html):
        body = _body(html)

        assert f'aria-label="{SYNC.label.vi}"' in body
        assert f">{SYNC.label.vi}</h1>" in body  # its pane
        assert ">Tổng quan<" in body
        assert 'placeholder="Tìm trong cài đặt"' in body
        assert "Cài đặt" in body

    def test_the_pane_furniture_is_vietnamese(self, html):
        body = _body(html)
        for english, vietnamese in [
            ("Guide", ">Hướng dẫn<"),
            ("How to use", "Cách dùng"),
            ("Stop", ">Dừng<"),
            ("On", ">Bật<"),
        ]:
            assert vietnamese in body, english
        assert ">Guide<" not in body

    def test_the_overview_count_keeps_its_number_for_the_script(self, html):
        assert '<span class="omnia-ov-on">2</span>' in html
        assert "tính năng đang bật" in html

    def test_the_static_template_carries_its_vietnamese(self, html):
        assert 'data-vi="Không có cài đặt nào khớp.">No setting matches.<' in html


class TestReopeningOnAView:
    def test_a_features_id_opens_its_pane(self):
        html = _page(view="other")

        assert 'data-view="pane" data-pane="other"' in html
        assert re.search(r'id="omnia-overview"[^>]* hidden>', html)
        assert re.search(
            r'<section class="omnia-pane" data-pane="other"[^>]*[^n]>', html
        )
        assert re.search(
            r'<section class="omnia-pane" data-pane="fake"[^>]* hidden>', html
        )

    @pytest.mark.parametrize("view", ["", "nowhere", '"><script>'])
    def test_anything_else_opens_the_overview(self, view):
        html = _page(view=view)

        assert 'data-view="overview" data-pane=""' in html
        assert not re.search(r'id="omnia-overview"[^>]* hidden>', html)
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
    from omnia.gui.shell.settings.dialog import SettingsDialog

    class _Dialog(SettingsDialog):
        def __init__(self, repo: _Repo) -> None:  # deliberately NOT SettingsDialog's
            self._manager = type("M", (), {"config": repo})()
            self._pane = ""
            self._samples = types.SimpleNamespace(sample_of_pane=lambda _id: None)
            self._jobs_shown = {"x": (1, "", False)}
            self._sync_shown = (5, "tip")
            self.children = [_Child(), object()]
            self.rendered: list[str] = []
            self.open_samples: list[str] = []
            self.places: list = []
            self.titles: list[str] = []
            self.evaluated: list[str] = []
            self._frames = EmbeddedFrames(
                {}, eval_js=self.evaluated.append, parent_widget=lambda: self
            )
            self._pane_scripts = {"settings:AI": "window.aiSettings.showTab('keys');"}

        def _render(self, view: str = "", open_sample: str = "", place=None) -> str:
            self.rendered.append(view)
            self.open_samples.append(open_sample)
            self.places.append(place)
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
        from omnia.gui.shell.settings.dialog import HANDLERS, SettingsDialog

        assert callable(getattr(SettingsDialog, HANDLERS["set-language"], None))

    def test_it_switches_remembers_and_redraws_on_the_same_view(self, dialog):
        repo = _Repo()
        window = dialog(repo)

        window._on_set_language({"language": "vi", "view": "auto_flip"})

        assert i18n.language() == "vi"
        assert repo.sections == {"ui": {"language": "vi"}}
        assert window.rendered == ["auto_flip"]
        assert window.titles == ["Omnia — Bộ công cụ đa năng"]
        assert [c.relanguaged for c in window.children[:1]] == [1]

    def test_what_was_pushed_into_the_old_page_is_pushed_again(self, dialog):
        window = dialog(_Repo())

        window._on_set_language({"language": "vi", "view": ""})

        assert window._jobs_shown == {}
        assert window._sync_shown == (None, "")
        assert window._pane_scripts == {}  # it was for a page that is gone

    def test_a_failed_write_still_switches(self, dialog):
        window = dialog(_Repo(fail=True))

        window._on_set_language({"language": "vi", "view": ""})

        assert i18n.language() == "vi"
        assert window.rendered == [""]

    def test_the_sample_nested_under_samples_stays_after_the_switch(self, dialog):
        window = dialog(_Repo())

        window._on_set_language(
            {"language": "vi", "view": "auto_flip", "sample": "sample:vocab"}
        )

        assert window.rendered == ["auto_flip"]
        assert window.open_samples == ["sample:vocab"]

    def test_the_place_the_reader_was_at_is_handed_to_the_new_page(self, dialog):
        window = dialog(_Repo())
        place = {
            "tab": "grading_status",
            "scroll": 120,
            "guide": {"id": "grading_status", "pages": [{"path": "", "tab": 1}]},
        }

        window._on_set_language(
            {"language": "vi", "view": "settings:Grading", "place": place}
        )

        assert window.places == [place]

    @pytest.mark.parametrize("place", ["here", None, 3, ["x"]])
    def test_a_place_that_is_not_one_opens_at_the_top(self, dialog, place):
        window = dialog(_Repo())

        window._on_set_language({"language": "vi", "view": "", "place": place})

        assert window.places == [None]

    @pytest.mark.parametrize("sample", ["auto_flip", "", None, 3])
    def test_only_a_samples_pane_is_nested(self, dialog, sample):
        window = dialog(_Repo())

        window._on_set_language({"language": "vi", "view": "", "sample": sample})

        assert window.open_samples == [""]

    @pytest.mark.parametrize("code", ["fr", "", None])
    def test_an_unknown_language_changes_nothing(self, dialog, code):
        repo = _Repo()
        window = dialog(repo)

        window._on_set_language({"language": code, "view": ""})

        assert i18n.language() == "en"
        assert repo.sections == {} and window.rendered == []

    def test_a_window_opened_from_the_page_cannot_switch_the_language(self, dialog):
        # One EN | VI, the page's own (decision item 12): nothing redraws after a window.
        window = dialog(_Repo())

        class _Plugin:
            id = "word_mastery"

            def custom_config_dialog(self, _repo, _parent):
                class _Modal:
                    def exec(self) -> bool:
                        return False

                return _Modal()

        window._open_custom_dialog(_Plugin())

        assert window.evaluated == []
        assert not hasattr(window, "_language_changed_elsewhere")


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestTheControlsShowChoiceLabels:
    """settings.js draws `choiceLabels` and saves `choices` — the shipped functions, in node."""

    def _run(self, field: dict, lang: str = "en") -> dict:
        from tests.gui.shell.settings.test_document import _DOM_STUB, _extract, _run_js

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
