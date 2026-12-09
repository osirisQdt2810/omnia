"""Tests for the plugin itself: the wire contract, the register fallback, and the seam.

The endpoint tests inject a fake checker, so none of this glue was exercised by them — which is
how :func:`as_payload` came to be the one function in the feature with no test at all despite
being the thing both clippers render.

``as_payload`` in particular is worth pinning: the PR's own argument for computing the highlight
runs here rather than in each clipper is that the two panels must not be able to disagree. That
guarantee is only worth anything if the runs are checked to join back to exactly the rewrite.
"""

from __future__ import annotations

import contextlib
import pathlib
import tempfile
from typing import Any, Optional

import pytest
from pydantic import ValidationError

from omnia.core.components import services
from omnia.core.components.config.schema import schema_from_model
from omnia.core.intelligence.providers.presets import AIChoice
from omnia.plugins.intelligence.phrase_check import (
    CHECK_SERVICE,
    PhraseCheckPlugin,
)
from omnia.plugins.intelligence.phrase_check.config import PhraseCheckSettings
from omnia.plugins.intelligence.phrase_check.wording.correction import (
    DEFAULT_FIXES_SHOWN,
    MAX_FIXES_SHOWN,
    MODES,
    SPOKEN,
    WRITTEN,
    parse,
)
from omnia.plugins.intelligence.phrase_check.wording.payload import as_payload


def _correction(payload: Optional[dict[str, Any]] = None, original: str = ""):
    return parse(
        payload
        or {
            "rewritten": "I went to the shop to buy milk.",
            "fixes": [
                {
                    "before": "have went",
                    "after": "went",
                    "why": "A finished action at a stated time takes the simple past.",
                    "kind": "grammar",
                },
                {"before": "for buy", "after": "to buy", "why": "Purpose takes “to”."},
            ],
        },
        original=original or "I have went to the shop for buy milk.",
        mode=WRITTEN,
    )


class TestTheWireContract:
    def test_the_runs_join_back_to_exactly_the_rewrite(self):
        # The whole justification for computing them here. If this can drift, the web panel and
        # the desktop panel will eventually show two different sentences for one answer.
        payload = as_payload(_correction())

        assert (
            "".join(text for text, _new in payload["highlight"]) == payload["rewritten"]
        )

    def test_the_runs_survive_a_rewrite_that_changed_nothing(self):
        payload = as_payload(
            _correction(
                {"rewritten": "I went to the shop.", "fixes": []},
                original="I went to the shop.",
            )
        )

        assert (
            "".join(text for text, _new in payload["highlight"]) == payload["rewritten"]
        )
        assert payload["already_good"] is True
        assert not any(
            new for _text, new in payload["highlight"]
        ), "it marked an unchanged word"

    def test_every_key_a_clipper_reads_is_present(self):
        payload = as_payload(_correction())

        assert set(payload) == {
            "original",
            "rewritten",
            "mode",
            "already_good",
            "translated",
            "changed",
            "fixes",
            "highlight",
            "shown",
        }

    def test_a_fix_carries_everything_its_card_renders(self):
        fix = as_payload(_correction())["fixes"][0]

        assert set(fix) == {"before", "after", "why", "kind", "is_deletion"}
        assert fix["before"] == "have went"
        assert fix["after"] == "went"
        assert fix["is_deletion"] is False

    def test_it_is_json_shaped_all_the_way_down(self):
        # It goes out through json.dumps on the HTTP thread; a dataclass or a tuple surviving
        # into it is a 500 at the moment a user presses the button.
        import json

        payload = as_payload(_correction())

        assert json.loads(json.dumps(payload))["rewritten"] == payload["rewritten"]

    def test_a_deletion_is_marked_as_one(self):
        payload = as_payload(
            _correction(
                {
                    "rewritten": "I went to the shop.",
                    "fixes": [
                        {
                            "before": "very quickly",
                            "after": "",
                            "why": "It adds nothing.",
                        }
                    ],
                },
                original="I went very quickly to the shop.",
            )
        )

        assert payload["fixes"][0]["is_deletion"] is True


class TestWhichRegister:
    def test_what_the_panel_asked_for_wins(self):
        assert (
            PhraseCheckPlugin._mode(SPOKEN, PhraseCheckSettings(default_mode=WRITTEN))
            == SPOKEN
        )

    def test_no_request_falls_back_to_the_setting(self):
        # The clipper sends '' deliberately when the user has not chosen: the configured default
        # lives HERE, and a clipper guessing would quietly override a setting.
        assert (
            PhraseCheckPlugin._mode("", PhraseCheckSettings(default_mode=SPOKEN))
            == SPOKEN
        )

    def test_a_register_nobody_recognises_falls_back_rather_than_failing(self):
        assert (
            PhraseCheckPlugin._mode("shouted", PhraseCheckSettings(default_mode=SPOKEN))
            == SPOKEN
        )

    def test_the_model_refuses_a_register_that_does_not_exist(self):
        # The fix that matters. `default_mode` was a bare `str` carrying a v2-only choices hint
        # that Pydantic 1.10 swallows without error, so the settings dialog rendered a free-text
        # box: a user could type "speech", have it save without complaint, and get every
        # correction judged in the wrong register with nothing on screen saying so.
        with pytest.raises(ValidationError):
            PhraseCheckSettings(default_mode="prose")

    def test_the_settings_choices_are_the_registers_the_code_knows(self):
        # The annotation has to spell the values out (mypy rejects names inside a Literal), so
        # this is what stops it drifting from `correction.MODES`, which everything else uses.
        fields = {field.key: field for field in schema_from_model(PhraseCheckSettings)}

        assert set(fields["default_mode"].choices) == set(MODES)

    def test_the_settings_form_offers_a_dropdown_rather_than_a_text_box(self):
        # Asserted on the GENERATED schema, not on the annotation: the annotation is only half
        # the mechanism, and it was the other half (how the form derives a choice field) that
        # made the v2 spelling fail silently.
        fields = {field.key: field for field in schema_from_model(PhraseCheckSettings)}

        assert fields["default_mode"].kind == "choice"
        assert set(fields["default_mode"].choices) == {SPOKEN, WRITTEN}

    def test_a_settings_object_that_is_not_one_still_produces_a_usable_register(self):
        # `_mode` reads the value with getattr, so it must survive whatever it is handed —
        # including a model built by `construct()`, which skips validation.
        class NotReallySettings:
            default_mode = "prose"

        assert PhraseCheckPlugin._mode("", NotReallySettings()) == WRITTEN


class TestTheServiceSeam:
    """word_lookup finds the checker by NAME (ADR-019) — so the name has to actually appear."""

    @pytest.fixture(autouse=True)
    def _clean(self):
        services.revoke(CHECK_SERVICE)
        yield
        services.revoke(CHECK_SERVICE)

    def test_enabling_publishes_it_and_disabling_takes_it_away(self):
        plugin = PhraseCheckPlugin()
        assert services.lookup(CHECK_SERVICE) is None

        plugin.on_enable(object())
        assert callable(
            services.lookup(CHECK_SERVICE)
        ), "word_lookup would answer 503 for a feature that is switched on"

        plugin.on_disable(object())
        assert (
            services.lookup(CHECK_SERVICE) is None
        ), "a disabled plugin kept serving the clippers"

    def test_disabling_drops_the_context_so_nothing_can_check_after_it(self):
        from omnia.plugins.intelligence.phrase_check.checking.checker import (
            PhraseCheckError,
        )

        plugin = PhraseCheckPlugin()
        plugin.on_enable(object())
        check = services.lookup(CHECK_SERVICE)
        plugin.on_disable(object())

        # The callable a caller grabbed BEFORE the switch went off. It must refuse rather than
        # reach through a context that is gone.
        with pytest.raises(PhraseCheckError):
            check("I have went.", "", False)

    def test_the_plugin_is_off_by_default_like_every_other(self):
        assert PhraseCheckPlugin.switchable is True
        assert PhraseCheckPlugin.enabled_by_default is False


class TestHowManyFixesAPanelLists:
    """The limit is a display setting, and it must not become a limit on the correction.

    The panel lists a few; the rewrite fixes everything; a saved card keeps every fix. Truncating
    the list before it is stored would lose exactly the fixes nobody had room for — the ones
    worth coming back to, which is what a card is for.
    """

    def test_the_limit_travels_with_the_answer(self):
        payload = as_payload(_correction(), shown=3)

        assert payload["shown"] == 3

    def test_every_fix_travels_whatever_the_limit_says(self):
        payload = as_payload(_correction(), shown=1)

        assert (
            len(payload["fixes"]) == 2
        ), "the answer was truncated before it was stored"

    def test_the_rewrite_is_untouched_by_the_limit(self):
        # It fixes everything that was found; the limit decides what is SHOWN, never what is
        # corrected. A rewrite trimmed to match the visible list would be a sentence that is
        # still wrong in the ways nobody had room to explain.
        full = as_payload(_correction(), shown=99)
        clipped = as_payload(_correction(), shown=1)

        assert clipped["rewritten"] == full["rewritten"]
        assert clipped["highlight"] == full["highlight"]

    def test_a_nonsense_limit_still_produces_a_usable_one(self):
        assert as_payload(_correction(), shown=0)["shown"] == 1
        assert as_payload(_correction(), shown=-4)["shown"] == 1

    def test_it_defaults_rather_than_requiring_a_caller_to_know(self):
        from omnia.plugins.intelligence.phrase_check.wording.correction import (
            DEFAULT_FIXES_SHOWN,
        )

        assert as_payload(_correction())["shown"] == DEFAULT_FIXES_SHOWN


class TestReadingTheLimitFromSettings:
    def test_it_comes_off_the_settings(self):
        assert PhraseCheckPlugin._fixes_shown(PhraseCheckSettings(fixes_shown=3)) == 3

    def test_settings_stored_without_it_fall_back(self):
        # extra="allow", so a config written before the field exists loads fine — and a
        # correction that failed on the first check after an upgrade would be a worse bug.
        settings = PhraseCheckSettings()
        del settings.__dict__["fixes_shown"]

        assert PhraseCheckPlugin._fixes_shown(settings) == DEFAULT_FIXES_SHOWN

    def test_something_that_is_not_a_number_falls_back(self):
        class NotReally:
            fixes_shown = "lots"

        assert PhraseCheckPlugin._fixes_shown(NotReally()) == DEFAULT_FIXES_SHOWN

    def test_it_is_clamped_at_both_ends(self):
        class Silly:
            fixes_shown = 0

        class Sillier:
            fixes_shown = 10_000

        assert PhraseCheckPlugin._fixes_shown(Silly()) == 1
        assert PhraseCheckPlugin._fixes_shown(Sillier()) == MAX_FIXES_SHOWN

    def test_the_model_itself_refuses_an_out_of_range_value(self):
        # The form is a slider between the two bounds, but a hand-edited config is not.
        with pytest.raises(ValidationError):
            PhraseCheckSettings(fixes_shown=0)
        with pytest.raises(ValidationError):
            PhraseCheckSettings(fixes_shown=MAX_FIXES_SHOWN + 1)


class TestSavingDoesNotFreezeAnki:
    """The two halves of a save run on two threads, and which is which matters.

    Resolving the correction is usually a cache hit but NOT always — a changed model or language
    is a guaranteed miss, an entry can age out, and nothing in the HTTP contract requires a
    phrase to have been checked before it is saved. A miss is a synchronous LLM call.

    Doing that on the Qt main thread froze Anki for the length of it; worse, the marshaller gave
    up after five seconds and reported "nothing was saved" while the main thread went on to add
    the note, so pressing Save again added a duplicate. Frozen UI, a false negative, and two
    cards.
    """

    class _Col:
        """Enough of a collection for `library.save_correction`, recording the thread it ran on."""

        def __init__(self):
            self.thread = None
            self.models = _Models()
            self.decks = _Decks()
            self.added: list = []

        def new_note(self, _model):
            return dict()

        def add_note(self, note, deck_id):
            import threading

            self.thread = threading.current_thread().name
            self.added.append((dict(note), deck_id))

    def _plugin(self, provider_threads):
        """A plugin whose checker records which thread the model call happened on."""
        import json
        import threading

        from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin

        class _Provider:
            def generate_text(self, _prompt, **_kw):
                provider_threads.append(threading.current_thread().name)
                return json.dumps(
                    {
                        "rewritten": "I went.",
                        "fixes": [{"before": "have went", "after": "went"}],
                    }
                )

        class _Hub:
            def llm(self, **_kw):
                return _Provider()

            def preset_choice(self, _kind):
                return AIChoice()

        class _Config:
            def feature_settings(self, _plugin_id):
                return PhraseCheckSettings()

            def llm_settings(self):
                raise RuntimeError("not needed here")

        class _Paths:
            user_files_dir = pathlib.Path(tempfile.mkdtemp())

        class _Ctx:
            providers = _Hub()
            config = _Config()
            paths = _Paths()

        plugin = PhraseCheckPlugin()
        plugin._ctx = _Ctx()
        return plugin

    @staticmethod
    def _elsewhere():
        """A marshaller that runs the work on ANOTHER thread and waits, like the real one.

        Running it inline would make this test unable to fail: "inside the hop" and "outside
        it" would be the same thread, and putting the model call back on the marshalled side
        would look identical. The first version of this test did exactly that and passed while
        sabotaged.
        """
        import threading

        def on_main(work):
            box: dict = {}

            def runner():
                try:
                    box["value"] = work()
                except (
                    BaseException
                ) as exc:  # carried back to the caller, like call_on_main
                    box["error"] = exc

            thread = threading.Thread(target=runner, name="pretend-main")
            thread.start()
            thread.join(10)
            if "error" in box:
                raise box["error"]
            return box["value"]

        return on_main

    @staticmethod
    def _gave_up():
        """A marshaller that has already stopped waiting by the time the work runs.

        What `call_on_main` really does when it times out: it cannot take the closure off Qt's
        queue, so the work runs anyway — after the 503 saying "nothing was saved" has been sent.
        A write that goes ahead there makes that answer a lie about a note that exists, and the
        retry it invites is a duplicate.
        """
        import threading

        def on_main(work):
            abandoned = threading.Event()
            abandoned.set()  # the caller is already gone
            return work(abandoned)

        return on_main

    def test_a_write_the_caller_gave_up_on_does_not_happen(self):
        from omnia.plugins.intelligence.phrase_check import PhraseCheckError

        col = self._Col()
        plugin = self._plugin([])

        with contextlib.suppress(PhraseCheckError):
            # It reports that it did not happen, which is the honest answer; what this test is
            # about is the collection, checked below.
            plugin._save("I have went.", "written", col, self._gave_up())

        assert col.added == [], (
            "the note was written after the caller was told nothing was saved — "
            "which is what made the retry produce a duplicate"
        )

    def test_it_says_the_save_did_not_happen_rather_than_returning_a_fake_one(self):
        from omnia.plugins.intelligence.phrase_check import PhraseCheckError

        plugin = self._plugin([])

        with pytest.raises(PhraseCheckError):
            plugin._save("I have went.", "written", self._Col(), self._gave_up())

    def test_the_model_call_does_not_happen_on_the_marshalled_thread(self):
        # The rule the review asked to see pinned: a save whose checker WOULD call the provider
        # must not do so inside `on_main`. On the Qt main thread that is a frozen Anki.
        import threading

        provider_threads: list[str] = []
        col = self._Col()

        plugin = self._plugin(provider_threads)
        plugin._save("I have went.", "written", col, self._elsewhere())

        assert provider_threads, "the checker never reached the provider"
        assert (
            provider_threads[0] == threading.current_thread().name
        ), "the model was called on the marshalled thread — that is a frozen Anki"
        assert (
            col.thread == "pretend-main"
        ), "the collection was written off the main thread"
        assert col.added, "nothing was written"

    def test_the_write_goes_through_the_marshaller(self):
        provider_threads: list[str] = []
        went_through: list = []
        col = self._Col()

        plugin = self._plugin(provider_threads)
        plugin._save(
            "I have went.",
            "written",
            col,
            lambda work: went_through.append(1) or work(),
        )

        assert went_through == [1], "the collection was written without hopping"

    def test_without_a_marshaller_it_still_writes(self):
        # Headless and in tests there is no Qt loop to hop onto.
        provider_threads: list[str] = []
        col = self._Col()

        plugin = self._plugin(provider_threads)
        result = plugin._save("I have went.", "written", col, None)

        assert col.added
        assert result["deck"]

    def test_a_second_save_of_the_same_phrase_does_not_re_ask_the_model(self):
        # The cache is what makes a save cheap; this pins that it is actually used, since the
        # whole thread split exists because a MISS is expensive.
        provider_threads: list[str] = []
        col = self._Col()
        plugin = self._plugin(provider_threads)

        plugin._save("I have went.", "written", col, None)
        plugin._save("I have went.", "written", col, None)

        assert len(provider_threads) == 1, "the second save asked the model again"
        assert len(col.added) == 2


class TestWhereASaveGoes:
    """The clipper's own deck and note type, else Phrase Check's own two settings."""

    _plugin = TestSavingDoesNotFreezeAnki._plugin

    def test_the_clippers_deck_and_note_type_win(self):
        col = TestSavingDoesNotFreezeAnki._Col()
        plugin = self._plugin([])

        result = plugin._save(
            "I have went.", "written", col, None, deck="Reading::Fixes", note_type="Fx"
        )

        assert result["deck"] == "Reading::Fixes"
        assert result["note_type"] == "Fx"

    def test_empty_ones_fall_back_to_phrase_checks_settings(self):
        col = TestSavingDoesNotFreezeAnki._Col()
        plugin = self._plugin([])

        result = plugin._save(
            "I have went.", "written", col, None, deck="", note_type=""
        )

        assert result["deck"] == PhraseCheckSettings().save_deck
        assert result["note_type"] == PhraseCheckSettings().save_note_type


class _Models:
    def __init__(self):
        self.models: dict = {}

    def by_name(self, name):
        return self.models.get(name)

    def new(self, name):
        return {"name": name, "flds": [], "tmpls": [], "css": ""}

    def new_field(self, name):
        return {"name": name}

    def add_field(self, model, field):
        model["flds"].append(field)

    def new_template(self, name):
        return {"name": name}

    def add_template(self, model, template):
        model["tmpls"].append(template)

    def add(self, model):
        self.models[model["name"]] = model


class _Decks:
    def __init__(self):
        self.by_id: dict = {}

    def id(self, name):
        for did, existing in self.by_id.items():
            if existing == name:
                return did
        did = len(self.by_id) + 2
        self.by_id[did] = name
        return did

    def get(self, did):
        name = self.by_id.get(did)
        return {"name": name} if name else None


class TestTheTooltipDescribesWhatItActuallyDoes:
    """The settings card renders `plugin.tooltip` verbatim, and it is read before enabling.

    It used to end "nothing is written to your collection — it only reads what you selected",
    which stopped being true the moment Save existed: the first press creates a note type, a deck
    and a note, all of which sync. The one sentence a cautious user reads before switching on an
    AI feature was the one that was wrong, and wrong specifically about writes.
    """

    def _tooltip(self) -> str:
        from omnia.plugins.intelligence.phrase_check import PhraseCheckPlugin

        return PhraseCheckPlugin.tooltip

    def test_it_does_not_claim_to_write_nothing(self):
        text = self._tooltip().lower()

        assert "nothing is written to your collection" not in text

    def test_it_says_saving_adds_a_note(self):
        text = self._tooltip().lower()

        assert "save" in text
        assert "note" in text

    def test_it_still_says_a_check_alone_changes_nothing(self):
        # The distinction is the useful part: reading is free, keeping is not.
        assert "changes nothing" in self._tooltip().lower()


class TestTheTargetLanguageSetting:
    """What the corrected phrase comes back in, kept apart from what the reasons are written in.

    The explanation-language field used to be the only language control, and it read like the
    target — so a user set it to their own language and expected corrections back in it.
    """

    def test_it_defaults_to_english(self):
        assert PhraseCheckSettings().target_language == "English"

    def test_a_config_saved_before_the_field_existed_loads(self):
        # ADR-010: an older Omnia's blob has no such key, and must load rather than fail.
        settings = PhraseCheckSettings.parse_obj(
            {"language": "Vietnamese", "default_mode": "written", "model": ""}
        )

        assert settings.target_language == "English"
        assert settings.language == "Vietnamese"

    def test_it_is_free_text_not_a_fixed_list(self):
        # ADR-010: no Literal on a persisted field read per request.
        assert PhraseCheckSettings(
            target_language="Bahasa Indonesia"
        ).target_language == ("Bahasa Indonesia")

    def test_it_is_the_first_language_control_in_the_form(self):
        fields = schema_from_model(PhraseCheckSettings)
        keys = [field.key for field in fields]

        assert keys.index("target_language") < keys.index("language")

    def test_the_two_language_fields_say_which_is_which(self):
        fields = {field.key: field for field in schema_from_model(PhraseCheckSettings)}

        target, explain = fields["target_language"], fields["language"]
        assert target.kind == "choice"
        assert target.label == "Correct into (language)"
        assert "any language" in target.help
        assert explain.label == "Explain in (language)"
        assert explain.help.startswith("Only sets the language the reasons")
        assert "always corrected as English" not in explain.help

    def test_the_setting_reaches_the_prompt(self):
        import json

        prompts: list[str] = []

        class _Provider:
            def generate_text(self, prompt, **_kw):
                prompts.append(prompt)
                return json.dumps({"rewritten": "Je suis allé.", "fixes": []})

        class _Hub:
            def llm(self, **_kw):
                return _Provider()

            def preset_choice(self, _kind):
                return AIChoice()

        class _Config:
            def feature_settings(self, _plugin_id):
                return PhraseCheckSettings(target_language="fr", language="vi")

        class _Paths:
            user_files_dir = pathlib.Path(tempfile.mkdtemp())

        class _Ctx:
            providers = _Hub()
            config = _Config()
            paths = _Paths()

        plugin = PhraseCheckPlugin()
        plugin._ctx = _Ctx()

        plugin._check("I has gone.")

        assert "'rewritten' is always written in French" in prompts[0]
        assert "Write every 'why' in Vietnamese" in prompts[0]

    def test_an_empty_target_means_english(self):
        from omnia.plugins.intelligence.phrase_check.wording.prompt import language_name

        assert language_name(
            PhraseCheckSettings(target_language="").target_language
        ) == ("English")

    def test_a_translation_travels_to_the_clipper(self):
        correction = parse(
            {
                "translated": True,
                "rewritten": "I went to the shop.",
                "fixes": [
                    {
                        "before": "Tôi đi chợ.",
                        "after": "I went to the shop.",
                        "kind": "translation",
                        "why": "Translated from Vietnamese.",
                    }
                ],
            },
            original="Tôi đi chợ.",
        )

        payload = as_payload(correction)

        assert payload["translated"] is True
        assert payload["already_good"] is False
        assert payload["fixes"][0]["kind"] == "translation"


def test_both_language_settings_are_dropdowns_of_the_prompt_languages():
    from omnia.core.components.config.schema import schema_from_model
    from omnia.plugins.intelligence.phrase_check.config import PhraseCheckSettings
    from omnia.plugins.intelligence.phrase_check.wording.prompt import (
        LANGUAGE_CHOICES,
        language_name,
    )

    fields = {f.key: f for f in schema_from_model(PhraseCheckSettings)}
    for key in ("target_language", "language"):
        assert fields[key].kind == "choice"
        assert fields[key].choices == LANGUAGE_CHOICES
    assert LANGUAGE_CHOICES[0] == "English"
    # Every offered name passes through the prompt unchanged.
    assert all(language_name(name) == name for name in LANGUAGE_CHOICES)


class TestItsModelIsChosenPerFeature:
    """The model moved to Settings → Per feature; the old field is read, never offered."""

    _ACTIVE = {"text": "openai", "image": "openai", "stt": "faster_whisper"}

    def test_it_declares_text_work(self):
        assert [need.kind for need in PhraseCheckPlugin.ai_needs] == ["text"]

    def test_its_older_model_becomes_that_model_on_omnias_provider(self):
        assert PhraseCheckPlugin.legacy_ai_choices(
            {"model": "gpt-4o"}, self._ACTIVE
        ) == {"text": AIChoice("openai", "gpt-4o")}

    @pytest.mark.parametrize("section", [{}, {"model": ""}, {"model": "  "}])
    def test_no_older_model_is_no_choice(self, section):
        assert PhraseCheckPlugin.legacy_ai_choices(section, self._ACTIVE) == {}

    def test_the_field_stays_on_the_model_for_older_builds(self):
        assert PhraseCheckSettings(model="gpt-4o").dict()["model"] == "gpt-4o"

    def test_a_check_asks_for_the_choice_its_hub_resolves(self):
        import json

        asked: list[tuple[str, str]] = []

        class _Provider:
            def generate_text(self, _prompt, **_kw):
                return json.dumps({"rewritten": "I went.", "fixes": []})

        class _Hub:
            def llm(self, *, provider="", model="", **_kw):
                asked.append((provider, model))
                return _Provider()

            def preset_choice(self, kind):
                assert kind == "text"
                return AIChoice("gemini", "flash")

        class _Config:
            def feature_settings(self, _plugin_id):
                return PhraseCheckSettings()

        class _Paths:
            user_files_dir = pathlib.Path(tempfile.mkdtemp())

        class _Ctx:
            providers = _Hub()
            config = _Config()
            paths = _Paths()

        plugin = PhraseCheckPlugin()
        plugin._ctx = _Ctx()

        plugin._check("I has went.")

        assert asked == [("gemini", "flash")]
