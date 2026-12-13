"""The Settings window's usage + keys controller, over a real config repository.

Moved with the controller from the Smart Notes dialog tests: adding and removing an endpoint,
what the reply refreshes, the catalog reader both windows bake from, saving a card for an
endpoint that is gone — and the usage table's read of Smart Notes' rules, which must not stop
the window opening.
"""

from __future__ import annotations

import types
from typing import Any

import pytest

from tests.gui.intelligence.settings.merged_controllers import keys_controllers


def _fake_ctx(**overrides: Any) -> types.SimpleNamespace:
    """A minimal stand-in for ``AiSettingsContext`` (only the helpers a test touches)."""
    ctx = types.SimpleNamespace(
        eval_js=lambda js: None,
        build_hub=lambda: None,
        friendly=lambda exc, prefix: f"{prefix} — see logs.",
    )
    for key, value in overrides.items():
        setattr(ctx, key, value)
    return ctx


class TestAddingAnEndpointFromThePage:
    """The Keys subtab can create and delete the user's own endpoints.

    The reply to both carries the refreshed card list, so the change is on screen as part of the
    click that made it. Refetching instead leaves a window in which the page and the config
    disagree about what exists — and the thing being added is a credential store, which is a
    poor subject for a window of disagreement.
    """

    def _controller(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return keys_controllers(ctx)

    def test_adding_one_returns_the_refreshed_cards(self, config_dir):
        controller = self._controller(config_dir)

        result = controller.on_add_endpoint({"label": "gpu-box"})

        assert result["provider"] == "custom:gpu-box"
        ids = [c["id"] for c in result["providers"]]
        assert "custom:gpu-box" in ids, "the new card was not in the same reply"

    def test_the_new_card_is_marked_removable(self, config_dir):
        controller = self._controller(config_dir)

        cards = controller.on_add_endpoint({"label": "gpu-box"})["providers"]
        card = next(c for c in cards if c["id"] == "custom:gpu-box")

        assert card["custom"] is True

    def test_a_shipped_card_is_not_removable(self, config_dir):
        controller = self._controller(config_dir)

        cards = controller.on_add_endpoint({"label": "gpu-box"})["providers"]
        card = next(c for c in cards if c["id"] == "gemini")

        assert card["custom"] is False

    def test_a_duplicate_name_comes_back_as_a_message_not_a_crash(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "mine"})

        result = controller.on_add_endpoint({"label": "mine"})

        assert "already" in result["error"]
        assert "providers" not in result, "a failed add must not redraw the list"

    def test_a_blank_name_is_refused(self, config_dir):
        controller = self._controller(config_dir)

        assert controller.on_add_endpoint({"label": "   "})["error"]

    def test_removing_one_returns_the_refreshed_cards(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gone"})

        result = controller.on_remove_endpoint({"provider": "custom:gone"})

        assert "custom:gone" not in [c["id"] for c in result["providers"]]

    def test_removing_a_shipped_provider_is_refused(self, config_dir):
        controller = self._controller(config_dir)

        result = controller.on_remove_endpoint({"provider": "gemini"})

        assert result["error"]


class TestTheKeysPageOffersTheAddRow:
    """The JS half: rendering the cards must also render the way to make one."""

    def _js(self) -> str:
        import omnia.gui.intelligence.settings.document as html_module
        from omnia.gui.shell.kit.assets import read_asset

        return read_asset(html_module.__file__, "web", "03-keys.js")

    def test_the_add_row_is_rendered_with_the_cards(self):
        js = self._js()
        render = js[js.index("function renderKeys") :]
        render = render[: render.index("\n  }")]

        assert "addEndpointRow()" in render

    def test_it_sends_the_add_op(self):
        assert 'send("add_endpoint"' in self._js()

    def test_removing_is_confirmed_first(self):
        """It deletes the stored key too, and there is no undo."""
        js = self._js()
        assert "window.confirm" in js
        assert 'send("remove_endpoint"' in js

    def test_only_a_custom_card_gets_a_remove_button(self):
        js = self._js()
        card = js[js.index("function keyCard") :]

        assert "if (card.custom)" in card


class TestAnEndpointChangeRefreshesEverythingItInvalidates:
    """Adding or removing an endpoint changes three things on screen, not one.

    The reply carried only the Keys cards. The default picker is built from a provider
    list baked into the catalog when the dialog opened, so a removed endpoint stayed selectable
    there — and choosing a model for it wrote its section back, resurrecting in Keys an
    endpoint whose stored key had already been shredded. A newly added one, conversely, could
    not be chosen as a default until the dialog was reopened.
    """

    def _controller(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return keys_controllers(ctx)

    def test_a_new_endpoint_is_immediately_selectable_as_a_default(self, config_dir):
        controller = self._controller(config_dir)

        res = controller.on_add_endpoint({"label": "gpu-box"})

        assert "custom:gpu-box" in res["llm_providers"]

    def test_a_new_endpoint_is_immediately_selectable_for_an_image_field(
        self, config_dir
    ):
        """The image picker reads its OWN list — a narrower one — so refreshing three of the
        four keys leaves it holding the list the dialog opened with."""
        controller = self._controller(config_dir)

        res = controller.on_add_endpoint({"label": "gpu-box"})

        assert "custom:gpu-box" in res["image_providers"]

    def test_a_removed_endpoint_leaves_every_picker(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})

        res = controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        assert "custom:gpu-box" not in res["image_providers"]

    def test_a_removed_endpoint_leaves_the_picker(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})

        res = controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        assert "custom:gpu-box" not in res["llm_providers"]

    def test_removing_the_active_one_hands_back_defaults_that_no_longer_name_it(
        self, config_dir
    ):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})
        controller.on_set_default_model(
            {"kind": "text", "provider": "custom:gpu-box", "model": "llama-3.1"}
        )

        res = controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        assert res["defaults"]["text"]["provider"] != "custom:gpu-box"

    def test_choosing_a_model_for_a_removed_endpoint_says_so_instead_of_recreating_it(
        self, config_dir
    ):
        """What a stale picker would send. It must not bring the endpoint back."""
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})
        controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        res = controller.on_set_default_model(
            {"kind": "text", "provider": "custom:gpu-box", "model": "llama-3.1"}
        )

        assert res.get("error")
        assert not any(
            card["id"] == "custom:gpu-box"
            for card in controller.on_account_keys({})["providers"]
        )

    def test_the_keys_cards_still_come_back_too(self, config_dir):
        controller = self._controller(config_dir)

        res = controller.on_add_endpoint({"label": "gpu-box"})

        assert any(card["id"] == "custom:gpu-box" for card in res["providers"])


class TestTheCatalogActuallySeesTheUsersEndpoints:
    """The reader asked the context for a method it does not have.

    `SmartNotesContext` exposes `.repo`; there is no `ctx.llm_settings()`. The call raised
    `AttributeError` into a bare `except Exception` meant for an unparseable config, so it
    returned empty every single time: no custom endpoint ever reached a Provider dropdown, and
    the configured-model merge — the whole reason a self-hosted endpoint's own model id is
    selectable per field — never ran. Nothing failed, which is why nothing showed it.

    Both call sites go through one reader now, so the window's bake and the Keys reply's
    rebuild cannot answer "which providers exist" differently.
    """

    def _ctx(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return ctx

    def test_an_endpoint_the_user_added_is_in_the_catalog(self, config_dir):
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        ctx = self._ctx(config_dir)
        ctx.repo.add_custom_provider("llm", "gpu")

        assert "custom:gpu" in CatalogInputs.read(ctx).catalog()["llm_providers"]

    def test_its_configured_model_is_offered_for_it(self, config_dir):
        """It has no curated ids, so without this the picker offers nothing at all for it."""
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        ctx = self._ctx(config_dir)
        ctx.repo.add_custom_provider("llm", "gpu")
        ctx.repo.set_active_llm("custom:gpu", text_model="qwen2.5-14b")

        catalog = CatalogInputs.read(ctx).catalog()

        assert "qwen2.5-14b" in catalog["text_models"]["custom:gpu"]

    def test_a_shipped_providers_configured_model_is_folded_in_too(self, config_dir):
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        ctx = self._ctx(config_dir)
        ctx.repo.set_active_llm("gemini", text_model="some-local-build")

        catalog = CatalogInputs.read(ctx).catalog()

        assert "some-local-build" in catalog["text_models"]["gemini"]

    def test_a_context_that_cannot_be_read_still_yields_a_catalog(self, config_dir):
        """A providers.toml that will not parse costs the endpoints, not the dialog."""
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        class Broken:
            @property
            def repo(self):
                raise RuntimeError("providers.toml is not valid TOML")

        inputs = CatalogInputs.read(Broken())

        assert inputs.custom_providers == []
        assert inputs.catalog()["llm_providers"]

    def test_the_speech_engines_come_with_it(self, config_dir):
        # The Speech recognition default picker reads them before Per feature is ever opened.
        from omnia.core.intelligence.providers.hub.views.accounts import stt_options
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs

        assert CatalogInputs([], {}, {}).catalog()["stt"] == stt_options()

    def test_the_rebuild_and_the_bake_agree(self, config_dir):
        """One reader, so the Keys reply and the window's bake cannot disagree."""
        from omnia.gui.intelligence.settings.catalog_inputs import CatalogInputs
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        ctx = self._ctx(config_dir)
        res = keys_controllers(ctx).on_add_endpoint({"label": "gpu"})

        baked = CatalogInputs.read(ctx).catalog()
        assert res["llm_providers"] == baked["llm_providers"]
        assert res["text_models"] == baked["text_models"]


class TestSavingACardForAnEndpointThatIsGone:
    """The Keys list is drawn once; a card can outlive the endpoint it belongs to.

    `_provider_table` now refuses to recreate the section, which is what makes removal stick —
    but the save handler caught broad `Exception` and answered "Could not save — see logs.",
    sending the user to a log file to find out that the thing they were editing no longer
    exists. Add and remove already say which endpoint they mean.
    """

    def _controller(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader
        from tests.gui.intelligence.settings.merged_controllers import keys_controllers

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return keys_controllers(ctx)

    def test_the_message_names_the_endpoint(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})
        controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        res = controller.on_set_secrets(
            {
                "provider": "custom:gpu-box",
                "fields": [{"key": "api_key", "type": "secret", "value": "sk-1"}],
            }
        )

        assert "gpu-box" in res["error"]
        assert "logs" not in res["error"]

    def test_it_does_not_bring_the_endpoint_back(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})
        controller.on_remove_endpoint({"provider": "custom:gpu-box"})

        controller.on_set_secrets(
            {
                "provider": "custom:gpu-box",
                "fields": [{"key": "api_key", "type": "secret", "value": "sk-1"}],
            }
        )

        assert not any(
            card["id"] == "custom:gpu-box"
            for card in controller.on_account_keys({})["providers"]
        )

    def test_a_live_card_still_saves(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})

        res = controller.on_set_secrets(
            {
                "provider": "custom:gpu-box",
                "fields": [{"key": "api_key", "type": "secret", "value": "sk-1"}],
            }
        )

        assert res.get("ok")

    def test_a_save_hands_the_other_tabs_what_the_card_now_holds(self, config_dir):
        """An endpoint's speech model saved in Keys was missing from Speech recognition until
        the window was reopened: the reply carries the rebuilt lists and the card's chip.
        """
        controller = self._controller(config_dir)
        controller.on_add_endpoint({"label": "gpu-box"})

        res = controller.on_set_secrets(
            {
                "provider": "custom:gpu-box",
                "fields": [
                    {"key": "base_url", "type": "text", "value": "http://h/v1"},
                    {"key": "stt_model", "type": "model", "value": "whisper-x"},
                ],
            }
        )

        assert "custom:gpu-box" in res["stt"]["providers"]
        assert res["stt_endpoint_models"]["custom:gpu-box"] == ["whisper-x"]
        # By its own name (ADR-073), never a source prefix.
        assert res["provider_labels"]["stt"]["custom:gpu-box"]["label"] == "gpu-box"
        assert res["card"] == {"active": False, "unset": False}


class TestTheUsageTablesOpenWithoutSmartNotes:
    """The window is reached with every AI feature off; its first op must still answer."""

    def _controller(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return keys_controllers(ctx)

    def test_an_unreadable_rules_store_falls_back_to_the_central_defaults(
        self, config_dir, monkeypatch
    ):
        from omnia.plugins.intelligence.smart_notes.generation.records import (
            SmartNotesStore,
        )

        def boom(self):
            raise RuntimeError("no collection yet")

        monkeypatch.setattr(SmartNotesStore, "load", boom)

        res = self._controller(config_dir).on_account_data({})

        assert set(res["models"]) == {"text", "image", "sound"}
        assert all(len(rows) >= 1 for rows in res["models"].values())
        assert "defaults" in res

    def test_smart_notes_pins_are_listed_when_its_rules_can_be_read(
        self, config_dir, monkeypatch
    ):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesFieldConfig,
            SmartNotesNoteTypeConfig,
            SmartNotesSettings,
        )
        from omnia.plugins.intelligence.smart_notes.generation.records import (
            SmartNotesStore,
        )

        rules = SmartNotesSettings(
            note_types=[
                SmartNotesNoteTypeConfig(
                    note_type="Vocab",
                    base_field="Word",
                    fields=[
                        SmartNotesFieldConfig(
                            field="Meaning",
                            type="text",
                            provider="gemini",
                            model="pinned-model",
                        )
                    ],
                )
            ]
        )
        monkeypatch.setattr(SmartNotesStore, "load", lambda self: rules)

        res = self._controller(config_dir).on_account_data({})

        assert "pinned-model" in [row["model"] for row in res["models"]["text"]]


class TestThePlaygroundAlwaysAnswers:
    """The page shows "Running…" until a result is pushed; an engine that will not load must
    still push one, or the button stays disabled for the life of the window."""

    def test_an_engine_that_cannot_load_answers_with_a_message(self, monkeypatch):
        import sys

        # A `None` entry makes the import raise, as a broken or absent module would.
        monkeypatch.setitem(
            sys.modules, "omnia.plugins.intelligence.smart_notes.engine", None
        )
        evals: list[str] = []
        controller = keys_controllers(_fake_ctx(eval_js=evals.append))

        controller.on_account_test({"kind": "text", "input": "hello"})

        assert len(evals) == 1
        assert evals[0].startswith("window.__snAccountTestResult(")
        assert "Test unavailable" in evals[0]

    def test_an_empty_prompt_is_refused_before_anything_loads(self, monkeypatch):
        import sys

        monkeypatch.setitem(
            sys.modules, "omnia.plugins.intelligence.smart_notes.engine", None
        )
        evals: list[str] = []
        controller = keys_controllers(_fake_ctx(eval_js=evals.append))

        controller.on_account_test({"kind": "text", "input": "  "})

        assert "Type something to test first." in evals[0]


class TestTheCreditFetch:
    def test_it_stays_off_the_collection_thread(self, monkeypatch):
        """Network only: every review and sync queues on the one collection thread."""
        from omnia.core.system import anki_compat

        calls: list[dict] = []
        monkeypatch.setattr(
            anki_compat, "run_in_background", lambda op, **kw: calls.append(kw)
        )
        from omnia.core.components.config.models import LLMSettings

        llm = LLMSettings(provider="gemini")
        llm.gemini.api_key = "k"
        ctx = _fake_ctx(
            build_hub=lambda: object(),
            repo=types.SimpleNamespace(llm_settings=lambda: llm),
        )

        keys_controllers(ctx).on_account_credit({})

        assert calls and calls[0]["uses_collection"] is False

    def test_a_default_not_set_up_is_not_asked_and_says_so_plainly(self, monkeypatch):
        """A fresh profile defaults to Vertex with nothing filled in: asking it built the
        provider and opened the AI settings on "Credit fetch failed: … requires a GCP
        'project'"."""
        import json

        from omnia.core.components.config.models import LLMSettings
        from omnia.core.system import anki_compat

        calls: list[dict] = []
        monkeypatch.setattr(
            anki_compat, "run_in_background", lambda op, **kw: calls.append(kw)
        )
        pushed: list[str] = []
        ctx = _fake_ctx(
            eval_js=pushed.append,
            build_hub=lambda: object(),
            repo=types.SimpleNamespace(llm_settings=LLMSettings),
        )

        keys_controllers(ctx).on_account_credit({})

        assert calls == []
        payload = json.loads(pushed[-1][len("window.__snCreditResult(") : -2])
        assert set(payload) == {"note"} and "Not set up yet" in payload["note"]


class TestTheSpeechRecognitionDefault:
    """Omnia's default speech-to-text engine is picked on its own subtab (ADR-034)."""

    def _controller(self, config_dir):
        from omnia.core.components.config.repository import ConfigRepository
        from omnia.core.components.config.storage.loader import ConfigLoader

        ctx = _fake_ctx()
        ctx.repo = ConfigRepository(ConfigLoader(config_dir))
        return keys_controllers(ctx)

    def test_it_is_one_of_the_defaults(self, config_dir):
        res = self._controller(config_dir).on_account_data({})

        # Speech recognition starts with no default (D5): every engine is reached over the
        # network, and a fresh profile has set none of them up.
        assert res["defaults"]["stt"] == {"provider": "", "model": "", "mode": ""}

    def test_picking_one_writes_the_engine_and_its_model(self, config_dir):
        controller = self._controller(config_dir)

        res = controller.on_set_default_model(
            {"kind": "stt", "provider": "openai", "model": "whisper-1"}
        )

        assert res["defaults"]["stt"] == {
            "provider": "openai",
            "model": "whisper-1",
            "mode": "",
        }
        stored = controller._ctx.repo._loader.read_file("providers.toml")["stt"]
        assert (
            stored["provider"] == "openai" and stored["openai"]["model"] == "whisper-1"
        )

    def test_an_endpoints_model_is_saved_with_its_mode(self, config_dir):
        controller = self._controller(config_dir)
        controller._ctx.repo.add_custom_provider("llm", "gpu")

        res = controller.on_set_default_model(
            {"kind": "stt", "provider": "custom:gpu", "model": "w", "mode": "gpu"}
        )

        assert res["defaults"]["stt"] == {
            "provider": "custom:gpu",
            "model": "w",
            "mode": "gpu",
        }
        stored = controller._ctx.repo._loader.read_file("providers.toml")["stt"]
        assert (stored["endpoint_model"], stored["endpoint_mode"]) == ("w", "gpu")

    def test_the_sound_voice_switches_auto_detect_on_and_off(self, config_dir):
        # "(model's own voice)" is a voice said: it switches Auto-detect off.
        controller = self._controller(config_dir)
        sound = {"kind": "sound", "provider": "edge_tts", "model": ""}

        on = controller.on_set_default_model({**sound, "voice": "auto_voices"})
        off = controller.on_set_default_model({**sound, "voice": ""})

        assert on["defaults"]["sound"]["voice"] == "auto_voices"
        assert off["defaults"]["sound"]["voice"] != "auto_voices"
        assert controller._ctx.repo.tts_settings().auto_detect_voice is False

    def test_a_text_default_on_an_endpoint_keeps_its_mode_on_the_card(self, config_dir):
        controller = self._controller(config_dir)
        controller._ctx.repo.add_custom_provider("llm", "gpu")

        res = controller.on_set_default_model(
            {"kind": "text", "provider": "custom:gpu", "model": "q", "mode": "cpu"}
        )

        assert res["defaults"]["text"] == {
            "provider": "custom:gpu",
            "model": "q",
            "mode": "cpu",
        }
        card = controller._ctx.repo.llm_settings().subsection("custom:gpu")
        assert (card.text_model, card.text_mode) == ("q", "cpu")

    def test_a_mode_for_a_cloud_api_is_ignored(self, config_dir):
        controller = self._controller(config_dir)

        res = controller.on_set_default_model(
            {"kind": "stt", "provider": "openai", "model": "whisper-1", "mode": "gpu"}
        )

        assert res["defaults"]["stt"]["mode"] == ""

    @pytest.mark.parametrize("kind", ["text", "image"])
    def test_a_cloud_default_writes_no_mode_beside_its_model(self, config_dir, kind):
        controller = self._controller(config_dir)

        controller.on_set_default_model(
            {
                "kind": kind,
                "provider": "gemini",
                "model": "gemini-2.5-flash",
                "mode": "",
            }
        )

        stored = controller._ctx.repo._loader.read_file("providers.toml")["llm"]
        assert stored["gemini"][f"{kind}_model"] == "gemini-2.5-flash"
        assert f"{kind}_mode" not in stored["gemini"]

    def test_an_endpoints_blank_mode_still_clears_the_one_stored(self, config_dir):
        controller = self._controller(config_dir)
        controller._ctx.repo.add_custom_provider("llm", "gpu")
        controller.on_set_default_model(
            {"kind": "text", "provider": "custom:gpu", "model": "q", "mode": "gpu"}
        )

        controller.on_set_default_model(
            {"kind": "text", "provider": "custom:gpu", "model": "q", "mode": ""}
        )

        card = controller._ctx.repo.llm_settings().subsection("custom:gpu")
        assert card.text_mode == ""

    def test_a_blank_model_only_switches_the_engine(self, config_dir):
        controller = self._controller(config_dir)
        controller.on_set_default_model(
            {"kind": "stt", "provider": "groq", "model": "whisper-large-v3"}
        )
        controller.on_set_default_model({"kind": "stt", "provider": "openai"})

        res = controller.on_set_default_model(
            {"kind": "stt", "provider": "groq", "model": ""}
        )

        assert res["defaults"]["stt"] == {
            "provider": "groq",
            "model": "whisper-large-v3",
            "mode": "",
        }


class TestAnEndpointCardsHeader:
    """The name and its chip on the left; status, ✕ Remove and Save together on the right.

    The ✕ used to carry its own ``margin-left: auto`` beside the actions' one, so the free space
    split between them and the ✕ floated in the middle of the header.
    """

    _CARD = {"id": "custom:gpu", "label": "gpu-box", "custom": True, "active": True}

    @pytest.fixture(scope="class")
    def script(self) -> str:
        from omnia.gui.intelligence.settings.document import build_ai_settings_html

        page = build_ai_settings_html(dark=False, catalog={}, tab="keys", account={})
        chunks = page.split("<script>")[1:]
        return "\n".join(chunk.split("</script>", 1)[0] for chunk in chunks)

    def _head(self, run_in_page, script, card: dict, lang: str = "en") -> list:
        import json

        from tests.gui.intelligence.settings.test_default_save_bar import _PAGE

        (seen,) = run_in_page(
            _PAGE,
            "const _bare = document.createElement;"
            "document.createElement = function (tag) {"
            "  const node = _bare(tag); node.dataset = {}; return node; };",
            f"reply = {json.dumps({'providers': [card]})};",
            # The page's own `__OMNIA_LANG = "en"` comes first in it: switch it as it loads.
            script.replace(
                'window.__OMNIA_LANG = "en"',
                f"window.__OMNIA_LANG = {json.dumps(lang)}",
                1,
            ),
            "const head = document.getElementById('sn-keys')"
            "  .querySelector('.sn-key-head');"
            "const remove = head.querySelector('.sn-key-remove');"
            "out.push({"
            "  head: head.children.map(function (c) { return c.className; }),"
            "  actions: head.querySelector('.sn-key-actions').children"
            "    .map(function (c) { return c.className; }),"
            "  label: remove && [remove.title, remove.getAttribute('aria-label')]});",
        )
        return seen

    def test_remove_sits_just_before_save_at_the_right(self, run_in_page, script):
        seen = self._head(run_in_page, script, self._CARD)

        assert seen["head"] == ["sn-key-title", "sn-key-chip", "sn-key-actions"]
        assert seen["actions"] == [
            "sn-key-status",
            "sn-iconbtn sn-key-remove",
            "sn-btn sn-btn-primary sn-key-save",
        ]
        assert seen["label"] == ["Remove this endpoint", "Remove this endpoint"]

    def test_its_label_is_translated(self, run_in_page, script):
        seen = self._head(run_in_page, script, self._CARD, lang="vi")

        assert seen["label"] == ["Gỡ endpoint này", "Gỡ endpoint này"]

    def test_a_shipped_provider_has_only_status_and_save(self, run_in_page, script):
        shipped = {"id": "gemini", "label": "Gemini", "active": False}
        seen = self._head(run_in_page, script, shipped)

        assert seen["head"] == ["sn-key-title", "sn-key-actions"]
        assert seen["actions"] == ["sn-key-status", "sn-btn sn-btn-primary sn-key-save"]
        assert seen["label"] is None
