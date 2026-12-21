"""AnkiVocabulary's ≈ / ≠ relations: voiced closest first, never the word itself, kept up to date.

The voice is the sample's own ``speak-first-item`` tool, compiled the way Smart Notes compiles
it; the notes are generic (a word, a few synonyms), never anyone's study material.
"""

from __future__ import annotations

import re
from types import SimpleNamespace

import pytest

from omnia.core.components import services
from omnia.plugins.intelligence.smart_notes.engine.tools import (
    NotApplicable,
    Produced,
    ToolRequest,
)
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.library.install.coordinator import SampleLibrary
from omnia.plugins.samples.library.install.installer import (
    InstallMode,
    InstallPlan,
)
from omnia.plugins.samples.library.install.smart_notes_entry import (
    DERIVED_REFRESH_SERVICE,
)
from tests.conftest import REPO_ROOT

SHIPPED = REPO_ROOT / "docs" / "samples"


@pytest.fixture(scope="module")
def sample():
    return SampleCatalog(SHIPPED).get("ankivocabulary")


def _compiled(sample, slug, tmp_path_factory):
    """The sample's tool ``slug``, compiled the way Smart Notes compiles it."""
    from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
        UserToolLoader,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
        UserToolSource,
    )
    from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
        UserToolStore,
    )

    loader = UserToolLoader(UserToolStore(tmp_path_factory.mktemp("tools")))
    return loader.compile_tool(UserToolSource.parse(slug, sample.tools[slug]))()


@pytest.fixture(scope="module")
def speaker(sample, tmp_path_factory):
    return _compiled(sample, "speak-first-item", tmp_path_factory)


class _Voice:
    """A TTS provider that "speaks" by returning the text it was given."""

    audio_ext = "mp3"

    def synthesize(self, text, *, lang=None, voice=None, speed=1.0):
        return text.encode()


class _Hub:
    def tts(self, **_kwargs):
        return _Voice()

    def tts_speed(self):
        return 1.0


_RULE = SimpleNamespace(
    voice="en-US-AvaNeural", provider="edge_tts", model="", speed=0.0, language="en"
)


def _rows(sample):
    return {row["field"]: row for row in sample.smart_notes_entry["fields"]}


def _speak(speaker, sample, field, **fields):
    """What the row ``field`` speaks for a note with ``fields`` (or the outcome, if none)."""
    params = _rows(sample)[field]["tools"][0]["params"]
    ctx = SimpleNamespace(providers=_Hub(), detector=None)
    outcome = speaker.run(ToolRequest(rule=_RULE, fields=fields, params=params), ctx)
    return outcome.result.data.decode() if isinstance(outcome, Produced) else outcome


def _ul(*items):
    return "<ul>" + "".join(f"<li>{item}</li>" for item in items) + "</ul>"


class TestTheFirstItemVoice:
    """The relation and meaning sounds speak the first item of their list."""

    def test_the_closest_synonym_is_the_first_word_that_is_not_the_word(
        self, speaker, sample
    ):
        spoken = _speak(
            speaker,
            sample,
            "Relation (synonym audio)",
            Word="glad",
            Synonyms=_ul(
                "glad (ɡlæd)", "cheerful (ˈtʃɪrfəl) (vui vẻ): brighter", "happy"
            ),
        )

        assert spoken == "cheerful"

    def test_the_closest_antonym_comes_first_too(self, speaker, sample):
        spoken = _speak(
            speaker,
            sample,
            "Relation (antonym audio)",
            Word="glad",
            Antonyms=_ul("sad (sæd) (buồn): low", "upset"),
        )

        assert spoken == "sad"

    def test_a_word_listed_twice_counts_once_and_case_does_not_matter(
        self, speaker, sample
    ):
        spoken = _speak(
            speaker,
            sample,
            "Relation (synonym audio)",
            Word="Glad",
            Synonyms=_ul("glad", "GLAD", "cheerful"),
        )

        assert spoken == "cheerful"

    def test_a_list_of_only_the_word_says_nothing(self, speaker, sample):
        outcome = _speak(
            speaker,
            sample,
            "Relation (synonym audio)",
            Word="glad",
            Synonyms=_ul("glad"),
        )

        assert isinstance(outcome, NotApplicable)

    @pytest.mark.parametrize(
        "meaning, spoken",
        [
            ("kinh khủng, khủng khiếp", "kinh khủng"),
            ("rất <b><u>khủng khiếp</u></b>, kinh khủng", "khủng khiếp"),
            ("vô ý; không chú ý", "vô ý"),
        ],
    )
    def test_the_vietnamese_sound_says_the_main_meaning(
        self, speaker, sample, meaning, spoken
    ):
        assert (
            _speak(
                speaker,
                sample,
                "Meaning (vi, audio)",
                Word="awful",
                **{"Meaning (vi)": meaning},
            )
            == spoken
        )


class TestTheFamilyForms:
    """wordweb's family row reads Word (family), with or without the IPA the prompt now asks for."""

    @pytest.fixture(scope="class")
    def picker(self, sample, tmp_path_factory):
        return _compiled(sample, "pick-relation", tmp_path_factory)

    def _forms(self, picker, family):
        params = {
            "part": "family",
            "source_field": "Word (family)",
            "word_field": "Word",
        }
        request = ToolRequest(
            rule=_RULE, fields={"Word": "evoke", "Word (family)": family}, params=params
        )
        outcome = picker.run(request, SimpleNamespace(providers=None, detector=None))
        return outcome.result.text if isinstance(outcome, Produced) else outcome

    def test_the_ipa_and_a_nested_gloss_do_not_hide_a_form(self, picker):
        family = _ul(
            "Noun: evocation (ˌɛvəˈkeɪʃən) (sự gợi nhớ)",
            "Verb: evoke (ɪˈvoʊk) (gợi lên)",
            "Adjective: evocative (ɪˈvɑkətɪv) (gợi (cảm xúc))",
            "Related: reevoke (gợi lại)",
        )

        assert self._forms(picker, family) == "noun: evocation · adjective: evocative"

    def test_the_old_shape_still_reads(self, picker):
        family = _ul("Noun: evocation (sự gợi nhớ)", "Verb: evoke (gợi lên)")

        assert self._forms(picker, family) == "noun: evocation"


class TestTheSmartNotesEntry:
    def test_the_cheap_derived_rows_follow_their_sources(self, sample):
        for name, row in _rows(sample).items():
            tools = {tool["tool"] for tool in row["tools"]}
            if tools & {"user:pick-relation"}:
                assert row["depends_on"], name
                assert all(dep.get("recompute") for dep in row["depends_on"]), name

    def test_the_relation_voices_follow_their_list(self, sample):
        rows = _rows(sample)
        for kind, source in (
            ("synonym", "Synonyms"),
            ("antonym", "Antonyms"),
            ("family", "Relation (family)"),
        ):
            row = rows[f"Relation ({kind} audio)"]
            assert row["depends_on"] == [
                {"auto": False, "field": source, "kind": "hard", "recompute": True}
            ]

    def test_the_ai_rows_never_follow(self, sample):
        # Following an AI row would spend an LLM request on every change of its source.
        for name in ("Word (quiz)", "Synonyms", "Antonyms"):
            assert not any(
                dep.get("recompute") for dep in _rows(sample)[name]["depends_on"]
            )

    def test_the_quiz_reads_both_lists_closest_first(self, sample):
        row = _rows(sample)["Word (quiz)"]
        assert "{{Synonyms}}" in row["prompt"] and "{{Antonyms}}" in row["prompt"]
        assert "the first one is the right answer" in row["prompt"]
        assert {"auto": False, "field": "Synonyms", "kind": "hard"} in row["depends_on"]

    def test_the_lists_never_hold_the_word_and_rank_by_fit_closest_first(self, sample):
        rows = _rows(sample)
        for name in ("Synonyms", "Antonyms"):
            prompt = rows[name]["prompt"]
            assert 'Never list "{{Word}}" itself' in prompt, name
            assert "Rank strictly closest first" in prompt, name
        assert 'best replace "{{Word}}" in the Example' in rows["Synonyms"]["prompt"]
        assert "when put in its place in the Example" in rows["Antonyms"]["prompt"]

    def test_the_lists_hold_three_to_five_explained_items_or_nothing(self, sample):
        rows = _rows(sample)
        synonyms, antonyms = rows["Synonyms"]["prompt"], rows["Antonyms"]["prompt"]
        assert "Give 5 items whenever 5 good ones exist" in synonyms
        assert "Give 3 or 4 only when no more truly fit" in synonyms
        assert "list up to 5 English words or phrases" in antonyms
        for name, kind in (("Synonyms", "synonym"), ("Antonyms", "antonym")):
            prompt = rows[name]["prompt"]
            # an empty list on two lines: one line gives gemma's broken "<ul</ul>"
            assert "<ul> on one line and </ul> on the next" in prompt, name
            assert f"<li>{kind} (IPA) (short Vietnamese meaning): why</li>" in prompt
            assert "one <li> per line" in prompt, name
        assert 'Never write a sentence such as "No true opposite found"' in antonyms

    def test_the_lists_ask_for_the_sense_the_part_of_speech_and_true_relations(
        self, sample
    ):
        rows = _rows(sample)
        for name in ("Synonyms", "Antonyms"):
            prompt = rows[name]["prompt"]
            assert "Same part of speech and the same sense as the Definition" in prompt
            assert "{{Example 1}}" in prompt and "{{Meaning (vi)}}" in prompt, name
        synonyms, antonyms = rows["Synonyms"]["prompt"], rows["Antonyms"]["prompt"]
        assert "any word built from it" in synonyms
        assert "Never a merely related word" in synonyms
        assert "True opposites only" in antonyms
        assert "A negated form of the word itself" in antonyms
        assert "Many words have no true opposite" in antonyms

    def test_the_lists_follow_every_field_their_prompt_reads(self, sample):
        rows = _rows(sample)
        for name in ("Synonyms", "Antonyms"):
            deps = {dep["field"] for dep in rows[name]["depends_on"]}
            read = set(re.findall(r"\{\{(.*?)\}\}", rows[name]["prompt"])) - {"Word"}
            assert read <= deps, (name, read - deps)

    def test_the_lists_are_cleaned_and_antonyms_wait_for_the_synonyms(self, sample):
        rows = _rows(sample)
        assert rows["Synonyms"]["list_cleanup"] == {
            "exclude_field": "",
            "head_field": "",
        }
        assert rows["Antonyms"]["list_cleanup"]["exclude_field"] == "Synonyms"
        assert {"auto": False, "field": "Synonyms", "kind": "soft"} in rows["Antonyms"][
            "depends_on"
        ]

    def test_installed_copies_are_offered_this_update(self, sample):
        assert sample.manifest.is_newer_than("1.6.1")
        assert sample.manifest.changes.get(sample.manifest.version) is not None

    def test_the_cards_walk_both_lists_from_the_front(self, sample):
        for template in sample.note_type.templates:
            for side in (template.front, template.back):
                assert 'entries(".rlAnt").reverse()' not in side


class TestTheUpdateRefreshesExistingNotes:
    @pytest.fixture
    def refresher(self):
        asked: list[str] = []
        published = SimpleNamespace(
            refresh_note_type=lambda name: asked.append(name) or True
        )
        services.provide(DERIVED_REFRESH_SERVICE, published)
        yield asked
        services.revoke(DERIVED_REFRESH_SERVICE)

    @staticmethod
    def _plan(mode):
        return InstallPlan(
            "ankivocabulary", mode, "My Vocab", diff=None, smart_notes=None
        )

    def test_an_update_asks_smart_notes_to_refresh_its_note_type(
        self, sample, refresher
    ):
        assert SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.UPDATE)
        )
        assert refresher == ["My Vocab"]

    def test_a_fresh_install_has_no_notes_to_refresh(self, sample, refresher):
        assert not SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.CREATE)
        )
        assert refresher == []

    def test_nothing_happens_while_smart_notes_is_off(self, sample):
        assert not SampleLibrary.refresh_derived_fields(
            sample, self._plan(InstallMode.UPDATE)
        )

    def test_the_service_name_is_smart_notes_own(self):
        from omnia.plugins.intelligence.smart_notes.generation.derived import (
            DERIVED_REFRESH_SERVICE as SMART_NOTES_NAME,
        )

        assert DERIVED_REFRESH_SERVICE == SMART_NOTES_NAME


class TestTheWordFamilysSentenceAudio:
    """1.10.0 (ADR-124): ``family-cloze-audio`` hands cloze_audio the quiz's word family
    sentence with its gap marked as the cloze, so a beep sounds where the form goes and the
    form itself is never spoken."""

    @pytest.fixture
    def tool(self, sample, tmp_path_factory):
        return _compiled(sample, "family-cloze-audio", tmp_path_factory)

    @pytest.fixture
    def handed(self, monkeypatch):
        from omnia.plugins.intelligence.smart_notes.toolbox.cloze_audio.tool import (
            ClozeAudioTool,
        )

        seen: list = []
        monkeypatch.setattr(
            ClozeAudioTool,
            "run",
            lambda self, request, ctx: seen.append(request) or Produced(None),
        )
        return seen

    def _quiz(self, family) -> str:
        import json

        return json.dumps({"syn": {"answer": "tough"}, "family": family})

    def test_the_gap_becomes_the_cloze_and_a_beep_replaces_it(self, tool, handed):
        quiz = self._quiz({"sentence": "Her ___ surprised us.", "answer": "resilience"})
        request = ToolRequest(
            _RULE, {"Word (quiz)": quiz}, {"quiz_field": "Word (quiz)"}
        )

        outcome = tool.run(request, SimpleNamespace())

        assert isinstance(outcome, Produced)
        (given,) = handed
        source = given.params["source_field"]
        assert given.fields[source] == "Her {{c1::resilience}} surprised us."
        assert (given.params["mode"], given.params["beep_ms"]) == ("beep", 250.0)
        # The note's own fields are still there; nothing is written back into them.
        assert given.fields["Word (quiz)"] == quiz

    def test_no_word_family_sentence_is_nothing_to_say(self, tool, handed):
        for quiz in (self._quiz({"answer": "resilience"}), "not json", ""):
            request = ToolRequest(_RULE, {"Word (quiz)": quiz}, {})

            assert isinstance(tool.run(request, SimpleNamespace()), NotApplicable)
        assert handed == []
