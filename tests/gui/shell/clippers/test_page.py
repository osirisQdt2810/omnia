"""The Clippers page: what it answers, what it writes, and that it draws in both languages.

The page is built over fakes: the config (Word Lookup's and Phrase Check's sections), Smart
Notes' synced store and the frame around it. Qt is not built; the document is.
"""

from __future__ import annotations

import json
import re
from typing import Any

import pytest

from tests.gui.aqt_stubs import install_gui_stubs

install_gui_stubs()

from omnia.core.language import i18n  # noqa: E402
from omnia.gui.shell.clippers import ClippersPage  # noqa: E402
from omnia.gui.shell.clippers import document  # noqa: E402
from omnia.gui.shell.clippers.installs import ClipperInstalls  # noqa: E402
from omnia.gui.shell.kit.embedded import FrameHost  # noqa: E402
from omnia.plugins.general.word_lookup.config import (  # noqa: E402
    DESKTOP_CLIPPER,
    WEB_CLIPPER,
    WordLookupSettings,
)
from omnia.plugins.intelligence.phrase_check.config import (  # noqa: E402
    PhraseCheckSettings,
)
from omnia.plugins.intelligence.smart_notes.config import (  # noqa: E402
    SmartNotesSettings,
)


def _baked(html: str) -> dict[str, Any]:
    """The payload the page was drawn with (``window.__CLIPPERS``)."""
    start = html.index("window.__CLIPPERS = ") + len("window.__CLIPPERS = ")
    return json.loads(html[start : html.index(";</script>", start)])


class _Repo:
    """Word Lookup's and Phrase Check's sections, kept as the dicts the config would hold."""

    _MODELS = {"word_lookup": WordLookupSettings, "phrase_check": PhraseCheckSettings}

    def __init__(self) -> None:
        self.sections: dict[str, dict[str, Any]] = {
            "word_lookup": {"port": 8766},
            "phrase_check": {},
        }

    @property
    def section(self) -> dict[str, Any]:
        return self.sections["word_lookup"]

    def feature_settings(self, id_: str) -> Any:
        return self._MODELS[id_].parse_obj(self.sections[id_])

    def raw_section(self, id_: str) -> dict[str, Any]:
        return json.loads(json.dumps(self.sections[id_]))

    def update_section(self, id_: str, values: dict[str, Any]) -> None:
        self.sections[id_].update(values)


class _Store:
    """Smart Notes' synced settings, kept as the dict the collection would hold."""

    def __init__(self, raw: dict[str, Any] | None = None) -> None:
        self.raw = raw or {}

    def load(self) -> SmartNotesSettings:
        return SmartNotesSettings.parse_obj(self.raw)

    def save(self, settings: SmartNotesSettings) -> None:
        self.raw = settings.dict()


@pytest.fixture
def page(monkeypatch):
    monkeypatch.setattr(ClipperInstalls, "status_counts", staticmethod(lambda: {}))
    pushed: list[str] = []
    opened: list[tuple[str, str]] = []
    host = FrameHost(
        eval_js=pushed.append,
        set_html=lambda _html: None,
        parent_widget=lambda: None,
        open_pane=lambda pane, script: opened.append((pane, script)),
    )
    store = _Store({"auto_generate_integrations": {"phone_clipper": True}})
    repo = _Repo()
    built = ClippersPage(
        repo,
        host,
        is_active=lambda id_: id_ == "smart_notes",
        store=store,
        names=lambda: {"decks": ["Default", "Words"], "note_types": ["Basic"]},
    )
    built.pushed, built.opened, built.store = pushed, opened, store  # type: ignore[attr-defined]
    built.repo = repo  # type: ignore[attr-defined]
    return built


def _clipper(payload: dict[str, Any], key: str) -> dict[str, Any]:
    return next(c for c in payload["clippers"] if c["key"] == key)


class TestItsOps:
    def test_it_answers_every_op_its_script_sends(self, page):
        script = document.read_asset(document.__file__, "web", "page.js")
        sent = set(re.findall(r'send\("([a-z_]+)"', script))

        assert sent and sent <= set(page.ops())

    def test_a_clippers_toggle_is_merged_into_smart_notes_settings(self, page):
        answer = page.ops()["set_autogen"]({"key": WEB_CLIPPER, "on": True})

        toggles = page.store.load().auto_generate_integrations
        assert answer == {"saved": True}
        # A clipper this build does not know keeps its value (ADR-010).
        assert toggles == {"phone_clipper": True, WEB_CLIPPER: True}

    def test_an_unknown_clipper_is_refused(self, page):
        answer = page.ops()["set_autogen"]({"key": "nope", "on": True})

        assert answer == {"saved": False}
        assert "nope" not in page.store.load().auto_generate_integrations

    def test_discarding_an_unfilled_clip_is_smart_notes_setting(self, page):
        page.ops()["set_discard"]({"on": False})

        assert page.store.load().discard_unfilled_clips is False

    def test_only_the_features_a_clipper_uses_are_opened(self, page):
        page.ops()["open_feature"]({"id": "phrase_check"})
        page.ops()["open_feature"]({"id": "auto_flip"})

        assert page.opened == [("phrase_check", "")]

    def test_the_port_is_applied_through_the_service(self, page):
        answer = page.ops()["apply_port"]({"port": "9100"})

        assert answer["saved"] is True
        assert page.payload()["service"] == {"port": 9100, "state": "stopped"}

    def test_shown_again_it_is_drawn_from_what_is_stored_now(self, page):
        page.ops()["set_autogen"]({"key": DESKTOP_CLIPPER, "on": True})

        page.shown()

        (push,) = page.pushed
        assert push.startswith("window.clippers && window.clippers.update(")
        payload = json.loads(push[push.index("(", 30) + 1 : push.rindex(")")])
        desktop = next(c for c in payload["clippers"] if c["key"] == DESKTOP_CLIPPER)
        assert desktop["autogen"] is True
        assert payload["running"]["smart_notes"] is True

    def test_the_save_boxes_offer_the_collections_names(self, page):
        payload = page.payload()

        assert payload["decks"] == ["Default", "Words"]
        assert payload["note_types"] == ["Basic"]


class TestTheSwitches:
    """Each clipper's five switches, stored per clipper in Word Lookup's section."""

    def test_every_switch_is_on_for_a_clipper_never_set(self, page):
        web = _clipper(page.payload(), WEB_CLIPPER)

        assert web["switches"] == {
            "lookup": True,
            "add_note": True,
            "regenerate": True,
            "fix_phrase": True,
            "translate": True,
        }

    def test_the_translate_switch_is_stored_and_its_feature_can_be_opened(self, page):
        answer = page.ops()["set_switch"](
            {"key": DESKTOP_CLIPPER, "name": "translate", "on": False}
        )
        page.ops()["open_feature"]({"id": "translate"})

        assert answer["saved"] is True
        assert page.repo.section["features"] == {DESKTOP_CLIPPER: {"translate": False}}
        assert page.opened == [("translate", "")]

    def test_a_switch_is_one_clippers_own(self, page):
        answer = page.ops()["set_switch"](
            {"key": WEB_CLIPPER, "name": "fix_phrase", "on": False}
        )

        assert answer["saved"] is True
        assert (
            _clipper(answer["payload"], WEB_CLIPPER)["switches"]["fix_phrase"] is False
        )
        desktop = _clipper(answer["payload"], DESKTOP_CLIPPER)
        assert desktop["switches"]["fix_phrase"] is True
        assert page.repo.section["features"] == {WEB_CLIPPER: {"fix_phrase": False}}

    def test_turning_off_look_up_turns_regenerate_off(self, page):
        page.ops()["set_switch"]({"key": WEB_CLIPPER, "name": "lookup", "on": False})

        switches = _clipper(page.payload(), WEB_CLIPPER)["switches"]
        assert switches["lookup"] is False and switches["regenerate"] is False
        assert page.repo.section["features"][WEB_CLIPPER]["regenerate"] is False

    def test_turning_off_new_notes_turns_regenerate_off(self, page):
        page.ops()["set_switch"](
            {"key": DESKTOP_CLIPPER, "name": "add_note", "on": False}
        )

        switches = _clipper(page.payload(), DESKTOP_CLIPPER)["switches"]
        assert switches["regenerate"] is False

    def test_regenerate_cannot_go_on_without_both_of_its_needs(self, page):
        page.ops()["set_switch"]({"key": WEB_CLIPPER, "name": "add_note", "on": False})

        answer = page.ops()["set_switch"](
            {"key": WEB_CLIPPER, "name": "regenerate", "on": True}
        )

        assert answer["saved"] is False
        assert (
            _clipper(answer["payload"], WEB_CLIPPER)["switches"]["regenerate"] is False
        )

    def test_regenerate_comes_back_once_both_needs_are_on(self, page):
        ops = page.ops()
        ops["set_switch"]({"key": WEB_CLIPPER, "name": "lookup", "on": False})
        ops["set_switch"]({"key": WEB_CLIPPER, "name": "lookup", "on": True})

        answer = ops["set_switch"](
            {"key": WEB_CLIPPER, "name": "regenerate", "on": True}
        )

        assert answer["saved"] is True
        assert (
            _clipper(answer["payload"], WEB_CLIPPER)["switches"]["regenerate"] is True
        )

    @pytest.mark.parametrize(
        "data",
        [
            {"key": "nope", "name": "lookup", "on": False},
            {"key": WEB_CLIPPER, "name": "everything", "on": False},
        ],
    )
    def test_an_unknown_clipper_or_switch_is_refused(self, page, data):
        answer = page.ops()["set_switch"](data)

        assert answer["saved"] is False
        assert "features" not in page.repo.section

    def test_another_clippers_entry_and_unknown_keys_are_kept(self, page):
        page.repo.section["features"] = {
            "phone_clipper": {"lookup": False},
            WEB_CLIPPER: {"from_a_newer_build": 1},
        }

        page.ops()["set_switch"]({"key": WEB_CLIPPER, "name": "lookup", "on": False})

        features = page.repo.section["features"]
        assert features["phone_clipper"] == {"lookup": False}
        assert features[WEB_CLIPPER]["from_a_newer_build"] == 1


class TestWhereAFixedPhraseIsSaved:
    """Each clipper's deck and note type, Phrase Check's own settings their first value."""

    def test_phrase_checks_defaults_when_nothing_was_ever_set(self, page):
        web = _clipper(page.payload(), WEB_CLIPPER)

        assert web["save"] == {
            "deck": "Omnia::Phrase Check",
            "note_type": "Omnia Phrase Check",
        }

    def test_phrase_checks_saved_settings_are_both_clippers_first_ones(self, page):
        page.repo.sections["phrase_check"] = {
            "save_deck": "English::Fixes",
            "save_note_type": "My Fixes",
        }

        payload = page.payload()

        for key in (WEB_CLIPPER, DESKTOP_CLIPPER):
            assert _clipper(payload, key)["save"] == {
                "deck": "English::Fixes",
                "note_type": "My Fixes",
            }

    def test_a_clippers_own_deck_is_its_own(self, page):
        page.repo.sections["phrase_check"] = {"save_deck": "English::Fixes"}

        answer = page.ops()["set_save"](
            {"key": DESKTOP_CLIPPER, "field": "deck", "value": "  Reading::Fixes "}
        )

        assert answer["saved"] is True
        payload = answer["payload"]
        assert _clipper(payload, DESKTOP_CLIPPER)["save"]["deck"] == "Reading::Fixes"
        assert _clipper(payload, WEB_CLIPPER)["save"]["deck"] == "English::Fixes"
        assert page.repo.section["features"] == {
            DESKTOP_CLIPPER: {"save_deck": "Reading::Fixes"}
        }

    def test_a_clippers_note_type_is_stored_by_name(self, page):
        page.ops()["set_save"](
            {"key": WEB_CLIPPER, "field": "note_type", "value": "Phrase cards"}
        )

        assert page.repo.section["features"][WEB_CLIPPER] == {
            "save_note_type": "Phrase cards"
        }

    @pytest.mark.parametrize(
        "data",
        [
            {"key": WEB_CLIPPER, "field": "tags", "value": "x"},
            {"key": WEB_CLIPPER, "field": "deck", "value": 3},
            {"key": WEB_CLIPPER, "field": "deck", "value": "x" * 201},
            {"key": "nope", "field": "deck", "value": "x"},
        ],
    )
    def test_anything_else_is_refused(self, page, data):
        answer = page.ops()["set_save"](data)

        assert answer["saved"] is False
        assert "features" not in page.repo.section


class TestItDraws:
    def test_in_english(self, page):
        html = page.html()

        assert "Connection service" in html and "Notes from the clippers" in html
        assert 'window.__OMNIA_LANG = "en"' in html
        assert '<datalist id="cl-note-types">' in html
        assert "function omniaDeckPicker" in html
        web = _baked(html)["clippers"][0]
        assert web["lookup"].startswith("Searches the whole collection")

    def test_in_vietnamese(self, page):
        i18n.set_language("vi")

        html = page.html()

        assert 'window.__OMNIA_LANG = "vi"' in html
        web = _baked(html)["clippers"][0]
        assert web["lookup"].startswith("Tìm trong cả bộ sưu tập")
        assert web["about"] == "Tiện ích Chrome, cho mọi trang web."
        assert 'data-vi="Dịch vụ kết nối"' in html
