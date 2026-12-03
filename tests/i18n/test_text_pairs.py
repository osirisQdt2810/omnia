"""``core/i18n``: the Text pair, the resolvers, the language state and the ``[ui] language`` setting.

Named ``test_text_pairs`` rather than ``test_text``: ``tests/core/test_text.py`` exists, and
test folders are not packages here, so two files of one name cannot both be collected.
"""

from __future__ import annotations

import copy
import json
import logging
import pickle
import shutil
import subprocess
import sys
import types

import pytest

from omnia.core import i18n
from omnia.core.i18n import Text, UiLanguage, message_of, t, tr


class _Repo:
    """The two config calls :class:`UiLanguage` makes, recorded."""

    def __init__(self, sections: dict | None = None, *, fail: bool = False) -> None:
        self.sections = sections or {}
        self.writes: list[tuple[str, dict]] = []
        self.fail = fail

    def raw_section(self, section: str) -> dict:
        return dict(self.sections.get(section, {}))

    def update_section(self, section: str, values: dict) -> None:
        if self.fail:
            raise OSError("disk full")
        self.writes.append((section, values))
        self.sections.setdefault(section, {}).update(values)


class TestText:
    def test_it_is_the_english_string_everywhere_but_tr(self):
        text = Text("Save", "Lưu")

        assert text == "Save"
        assert hash(text) == hash("Save")
        assert str(text) == "Save" and type(str(text)) is str
        assert json.dumps({"label": text}) == '{"label": "Save"}'
        assert f"{text}!" == "Save!"
        assert {"Save": 1}[text] == 1

    def test_it_logs_english(self, caplog):
        with caplog.at_level(logging.INFO):
            logging.getLogger("omnia.test").info("%s", Text("Saved", "Đã lưu"))

        assert "Saved" in caplog.text and "Đã lưu" not in caplog.text

    def test_copies_and_pickles_keep_both_halves(self):
        text = Text("Save", "Lưu")

        for clone in (
            copy.copy(text),
            copy.deepcopy(text),
            pickle.loads(pickle.dumps(text)),
        ):
            assert clone == "Save" and clone.vi == "Lưu"

    def test_format_fills_both_halves(self):
        text = Text("{on} of {total} on", "Bật {on}/{total}").format(on=2, total=5)

        assert text == "2 of 5 on" and text.vi == "Bật 2/5"

    def test_a_text_argument_fills_each_half_with_its_own_language(self):
        grade = Text("Good")
        where = Text("Keys tab", "thẻ Key")
        text = Text("Open the {where} ({grade}, {0})", "Mở {where} ({grade}, {0})")

        filled = text.format(Text("one", "một"), where=where, grade=grade)

        assert filled == "Open the Keys tab (Good, one)"
        assert filled.vi == "Mở thẻ Key (Good, một)"
        i18n.set_language("vi")
        assert t("Saved to {where}", "Đã lưu vào {where}", where=where) == (
            "Đã lưu vào thẻ Key"
        )

    def test_an_error_argument_raised_with_a_pair_fills_the_vietnamese_too(self):
        error = RuntimeError(Text("disk full", "đầy ổ đĩa"))
        text = Text("Install failed: {error}", "Không cài được: {error}")

        filled = text.format(error=error)

        assert filled == "Install failed: disk full"
        assert filled.vi == "Không cài được: đầy ổ đĩa"
        assert text.format(error=KeyError("x")).vi == "Không cài được: 'x'"

    def test_join_keeps_both_halves(self):
        joined = i18n.join("; ", [Text("off", "tắt"), "ai: HTTP 401", Text("on")])

        assert joined == "off; ai: HTTP 401; on"
        assert joined.vi == "tắt; ai: HTTP 401; on"
        assert i18n.join(", ", []) == ""

    def test_text_of_passes_the_pair_on(self):
        pair = Text("Not saved", "Chưa lưu")

        assert i18n.text_of(ValueError(pair)) is pair
        assert i18n.text_of(KeyError("x")) == "'x'"

    def test_a_broken_vietnamese_template_falls_back_to_english_logged_once(
        self, caplog
    ):
        broken = Text("{n} cards", "{count} thẻ")

        with caplog.at_level(logging.WARNING):
            first = broken.format(n=3)
            broken.format(n=4)

        assert first.vi == "3 cards"
        assert caplog.text.count("placeholders do not match") == 1

    def test_concatenation_is_plain_english(self):
        joined = Text("Save", "Lưu") + "!"

        assert joined == "Save!" and not isinstance(joined, Text)


class TestResolvers:
    def test_tr_picks_the_current_language(self):
        text = Text("Save", "Lưu")

        assert tr(text) == "Save"
        i18n.set_language("vi")
        assert tr(text) == "Lưu"
        assert type(tr(text)) is str

    def test_tr_falls_back_and_passes_other_values_through(self):
        i18n.set_language("vi")

        assert tr(Text("Save")) == "Save"
        assert tr("plain") == "plain"
        assert tr(None) == ""
        assert tr(3) == "3"

    def test_t_is_eager_and_fills_placeholders(self):
        assert t("{n} cards", "{n} thẻ", n=3) == "3 cards"
        i18n.set_language("vi")
        assert t("{n} cards", "{n} thẻ", n=3) == "3 thẻ"
        assert t("Save", "") == "Save"

    def test_message_of_resolves_a_text_message(self):
        error = ValueError(Text("Not saved", "Chưa lưu"))
        i18n.set_language("vi")

        assert str(error) == "Not saved"
        assert message_of(error) == "Chưa lưu"
        assert message_of(KeyError("x")) == "'x'"

    def test_an_unknown_language_is_refused(self):
        with pytest.raises(ValueError):
            i18n.set_language("fr")
        assert i18n.language() == "en"

    def test_the_languages(self):
        assert i18n.LANGUAGE_CODES == ("en", "vi")
        assert i18n.LANGUAGES[0][0] == i18n.DEFAULT_LANGUAGE == "en"


class TestUiLanguage:
    def test_a_stored_language_wins(self):
        repo = _Repo({"ui": {"language": "en"}, "guides": {"language": "vi"}})

        assert UiLanguage(repo, fallback=lambda: "vi_VN").get() == "en"

    @pytest.mark.parametrize(
        ("section", "key"),
        [
            ("guides", "language"),
            ("word_mastery", "help_language"),
            ("sample_library", "guide_language"),
        ],
    )
    def test_any_legacy_vietnamese_is_the_first_guess(self, section, key):
        assert UiLanguage(_Repo({section: {key: "vi"}})).get() == "vi"

    def test_then_ankis_language(self):
        assert UiLanguage(_Repo(), fallback=lambda: "vi_VN").get() == "vi"
        assert UiLanguage(_Repo(), fallback=lambda: "de_DE").get() == "en"
        assert UiLanguage(_Repo()).get() == "en"

    def test_a_fresh_install_seeded_from_the_template_still_falls_back(self, tmp_path):
        # A stored "en" in the shipped template would win over the legacy keys and Anki's
        # language for every file-backed install — the template leaves the key unset.
        from pathlib import Path

        from omnia.core.config.loader import TomlConfigLoader

        templates = Path(__file__).resolve().parents[2] / "config"
        loader = TomlConfigLoader(tmp_path, template_dir=templates)

        class _Seeded:
            def raw_section(self, section):
                return dict(loader.load_merged().get(section) or {})

        assert UiLanguage(_Seeded(), fallback=lambda: "vi_VN").get() == "vi"
        assert UiLanguage(_Seeded(), fallback=lambda: "en_US").get() == "en"

    @pytest.mark.parametrize("junk", ["fr", "", None, 3, ["vi"]])
    def test_junk_stored_is_ignored(self, junk):
        assert UiLanguage(_Repo({"ui": {"language": junk}})).get() == "en"

    def test_set_writes_only_ui_language_and_only_when_it_changes(self):
        repo = _Repo(
            {"ui": {"language": "en"}, "word_mastery": {"help_language": "en"}}
        )
        store = UiLanguage(repo)

        store.set("en")
        store.set("vi")
        store.set("vi")

        assert repo.writes == [("ui", {"language": "vi"})]

    def test_set_refuses_an_unknown_language(self):
        repo = _Repo()
        with pytest.raises(ValueError):
            UiLanguage(repo).set("fr")
        assert repo.writes == []

    def test_choose_switches_even_when_the_write_fails(self):
        with pytest.raises(OSError):
            UiLanguage(_Repo(fail=True)).choose("vi")

        assert i18n.language() == "vi"


class TestLegacyKeysMatchTheirOwners:
    """ADR-027: :data:`UiLanguage.LEGACY` restates two plugins' keys as raw JSON."""

    def test_word_mastery_help_language(self):
        from omnia.plugins.word_mastery.config import WordMasterySettings

        assert ("word_mastery", "help_language") in UiLanguage.LEGACY
        assert (
            WordMasterySettings.parse_obj({"help_language": "vi"}).help_language == "vi"
        )

    def test_sample_library_guide_language(self):
        from omnia.plugins.sample_library.config import SampleLibrarySettings

        assert ("sample_library", "guide_language") in UiLanguage.LEGACY
        assert (
            SampleLibrarySettings.parse_obj({"guide_language": "vi"}).guide_language
            == "vi"
        )


class TestPydanticKeepsTheVietnamese:
    def test_field_title_and_description_reach_the_schema_as_text(self):
        from pydantic import Field

        from omnia.core.config.base import PersistedModel
        from omnia.core.config.schema import schema_from_model

        class Model(PersistedModel):
            ratio: float = Field(
                0.5,
                title=Text("Ratio", "Tỉ lệ"),
                description=Text("How much.", "Bao nhiêu."),
            )

        (field,) = schema_from_model(Model)

        assert isinstance(field.label, Text) and field.label.vi == "Tỉ lệ"
        assert isinstance(field.help, Text) and field.help.vi == "Bao nhiêu."


class TestAnkisLanguage:
    def test_headless_it_is_unknown(self):
        from omnia.core import anki_compat

        assert anki_compat.anki_ui_language() == ""

    def test_it_reads_the_current_value(self, monkeypatch):
        from omnia.core import anki_compat

        lang = types.ModuleType("anki.lang")
        lang.current_lang = "vi_VN"
        anki = types.ModuleType("anki")
        anki.__path__ = []  # a package, so "anki.lang" resolves to the module below
        monkeypatch.setitem(sys.modules, "anki", anki)
        monkeypatch.setitem(sys.modules, "anki.lang", lang)

        assert anki_compat.anki_ui_language() == "vi_VN"
        lang.current_lang = "en"
        assert anki_compat.anki_ui_language() == "en"


class TestPagesGetTheLanguage:
    def test_with_i18n_bakes_the_language_in_when_the_page_is_built(self):
        from omnia.gui.assets import with_i18n

        english = with_i18n("run();")
        i18n.set_language("vi")
        vietnamese = with_i18n("run();")

        assert english.startswith('window.__OMNIA_LANG = "en";')
        assert vietnamese.startswith('window.__OMNIA_LANG = "vi";')
        assert "function t(en, vi, params)" in vietnamese
        assert vietnamese.index("applyStaticText(document.body);") < vietnamese.index(
            "run();"
        )


@pytest.mark.skipif(shutil.which("node") is None, reason="needs node")
class TestTheBrowserHalf:
    """``web/i18n.js`` in node, with just enough of a DOM for the static-text pass."""

    _FAKE_DOM = """
    function Node(attrs) {
      this.attrs = attrs; this.textContent = "EN"; this.innerHTML = "EN";
      this.getAttribute = (k) => this.attrs[k];
      this.setAttribute = (k, v) => { this.attrs[k] = v; };
      this.hasAttribute = (k) => k in this.attrs;
    }
    const nodes = [new Node({"data-vi": "Lưu"}), new Node({"data-vi-title": "Mẹo",
      "title": "Tip"}), new Node({"data-vi": ""}), new Node({"data-vi-alt": "Ảnh",
      "alt": "Image"})];
    const root = {querySelectorAll: (sel) => nodes.filter(
      (n) => sel.slice(1, -1) in n.attrs)};
    """

    def _run(self, lang: str, body: str) -> str:
        import omnia.gui.settings_html as page
        from omnia.gui.assets import read_asset

        script = (
            "const window = {__OMNIA_LANG: "
            + json.dumps(lang)
            + "};\n"
            + read_asset(page.__file__, "web", "i18n.js")
            + self._FAKE_DOM
            + body
        )
        result = subprocess.run(
            ["node", "-e", script], capture_output=True, encoding="utf-8", timeout=60
        )
        assert result.returncode == 0, result.stderr
        return result.stdout.strip()

    def test_t_picks_the_half_and_fills_placeholders(self):
        body = (
            'console.log(JSON.stringify([t("{n} on", "Bật {n}", {n: 2}),'
            ' t("Save", ""), t("Save", "Lưu")]));'
        )

        assert json.loads(self._run("vi", body)) == ["Bật 2", "Save", "Lưu"]
        assert json.loads(self._run("en", body)) == ["2 on", "Save", "Save"]

    def test_static_text_is_replaced_only_in_vietnamese(self):
        body = (
            "applyStaticText(root); console.log(JSON.stringify([nodes[0].textContent,"
            " nodes[1].attrs.title, nodes[2].textContent, nodes[3].attrs.alt]));"
        )

        assert json.loads(self._run("vi", body)) == ["Lưu", "Mẹo", "EN", "Ảnh"]
        assert json.loads(self._run("en", body)) == ["EN", "Tip", "EN", "Image"]


class TestChoiceLabelsReachTheSchema:
    def test_a_declared_label_rides_on_the_field(self):
        from pydantic import Field

        from omnia.core.config.base import PersistedModel
        from omnia.core.config.schema import schema_from_model

        class Model(PersistedModel):
            mode: str = Field(
                "auto",
                choices=("auto", "semi_auto"),
                choice_labels={"semi_auto": Text("Semi-auto", "Bán tự động")},
            )
            other: str = Field("x", choice_labels="not a mapping")

        mode, other = schema_from_model(Model)

        assert mode.choice_labels == {"semi_auto": "Semi-auto"}
        assert mode.choice_labels["semi_auto"].vi == "Bán tự động"
        assert other.choice_labels is None


class TestErrorDetailsStayPairs:
    """An error folded into another error's message keeps both halves (logs read English)."""

    def test_a_piper_download_reason_keeps_its_english_half_in_vietnamese(self):
        from omnia.core import i18n
        from omnia.core.i18n import Text
        from omnia.core.providers.tts.voice_models import _reason

        i18n.set_language("vi")
        reason = _reason(
            OSError(Text("network is unreachable", "mạng không kết nối được"))
        )
        outer = Text("Could not download: {why}", "Không tải được: {why}").format(
            why=reason
        )

        assert str(outer) == "Could not download: network is unreachable"
        assert i18n.tr(outer) == "Không tải được: mạng không kết nối được"
