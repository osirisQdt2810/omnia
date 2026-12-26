"""The samples that actually ship under ``samples/``.

The catalog SKIPS a broken sample with a log line — right for a user, silent for a developer.
So the shipped folder is held to the stricter standard here: nothing in it may be broken, the
Smart Notes entry must parse with Smart Notes' OWN model (the library carries it as raw JSON
and cannot check that itself), and every shipped tool must compile with Smart Notes' own
loader — a tool that fails there installs cleanly and then fails every generation.
"""

from __future__ import annotations

import json
import re

import pytest

from omnia.core.intelligence.assistant.guard import Verdict
from omnia.plugins.samples.library.catalog import SampleCatalog
from omnia.plugins.samples.library.catalog.document import (
    DOCUMENT_FILE,
    SampleDocument,
)
from tests.conftest import REPO_ROOT
from tests.core.intelligence.assistant.corpus import shipped_guard

SHIPPED = REPO_ROOT / "docs" / "samples"
#: Every Omnia feature that can set or show a card's grade: each guide sets them all up in its
#: first step.
_GRADERS = (
    "Answer Grading",
    "Memory Stages",
    "Voice Answer",
    "Auto Flip",
    "Overdue Guard",
    "Grading Status",
)
#: The samples that ship a study guide.
_GUIDED = ["ankivocabulary", "interview-speaking", "learning-quiz"]
#: Samples that install others (ADR-107): a guide and a version of their own.
_BUNDLES = ["interview-prep", "ielts"]
_WITH_A_GUIDE = [*_GUIDED, *_BUNDLES]
#: Every shipped sample, a bundle's members included (each has a pane of its own).
_SHIPPED_IDS = sorted(p.parent.name for p in SHIPPED.glob(f"*/{DOCUMENT_FILE}"))
#: The guides whose pictures are the screenshot harness's (a bundle's are its own figures).
_PICTURED = [*_GUIDED, "ielts"]
#: A sample guide's top-level sections, in order: one tab each (ADR-066). How to use is the
#: worked study flow, setup included; Where is last. A course bundle whose members ship no
#: guide has one tab per member instead (ADR-130, :func:`_tabs`).
_SECTIONS = {
    "en": (
        "## How to use",
        "## Watch out",
        "## When something looks wrong",
        "## Where",
    ),
    "vi": (
        "## Cách dùng",
        "## Lưu ý",
        "## Khi có gì đó không đúng",
        "## Ở đâu",
    ),
}
#: A tab is read without scrolling much: at most this many non-blank source lines (How to use,
#: with its screenshots, the table of the cards a note makes and a timeline, gets more).
_FLOW_LINES = 75
#: How to use walks through every card a note can make, one step (and one screenshot) each.
_MAX_STEPS = 9
_TAB_LINES = 30
_STEP = re.compile(r"^\d+\. \*\*", re.M)
_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)]+)\)")
#: A link (not a picture) and its target.
_LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")


@pytest.fixture(scope="module")
def catalog():
    return SampleCatalog(SHIPPED)


def _declared_defaults() -> list:
    """Each shipped bundle's own defaults for a feature (ADR-128), as a test case."""
    return [
        pytest.param(
            decl.feature_id, dict(decl.defaults), id=f"{sample.id}-{decl.feature_id}"
        )
        for sample in SampleCatalog(SHIPPED).samples(include_hidden=True)
        for decl in sample.manifest.features
        if decl.defaults
    ]


class TestTheShippedLibrary:
    def test_nothing_shipped_is_broken(self, catalog):
        assert catalog.broken == {}

    def test_every_sample_says_its_summary_in_vietnamese_too(self, catalog):
        """A Vietnamese learner read every summary in English in the Samples list."""
        for sample in catalog.samples():
            summary = sample.manifest.summary
            assert summary.vi and summary.vi != str(summary), sample.id

    def test_ankivocabulary_is_listed_and_installable(self, catalog):
        visible = catalog.get("ankivocabulary")

        assert visible in catalog.samples()
        assert visible.installable
        assert visible.note_type.name == "AnkiVocabulary"
        assert [t.name for t in visible.note_type.templates] == [
            "word2mean",
            "mean2word",
            "wordweb",
        ]

    def test_interview_prep_installs_both_and_brings_study_path(self, catalog):
        prep = catalog.get("interview-prep")

        assert prep.is_bundle and prep.installable and prep.note_type is None
        assert [m.id for m in catalog.members(prep)] == [
            "learning-quiz",
            "interview-speaking",
        ]
        assert catalog.bundle_of(catalog.get("interview-speaking")) is prep
        (decl,) = [d for d in prep.manifest.features if d.feature_id == "study_path"]
        assert decl.default_on
        assert decl.for_member("learning-quiz").note_type == {"role": "learn"}
        assert decl.for_member("interview-speaking").note_type == {
            "role": "practice",
            "card_roles": {"Mock": "mock"},
        }

    def test_every_bundle_says_what_each_member_is_for(self, catalog):
        for bundle in [s for s in catalog.samples(include_hidden=True) if s.is_bundle]:
            roles = bundle.manifest.member_roles
            assert set(roles) == set(bundle.manifest.members), bundle.id
            for role in roles.values():
                assert role.title.vi != str(role.title)
                assert role.help.vi != str(role.help)
                # One or two sentences, with an example.
                assert "example" in str(role.help).lower()
                assert str(role.help).count(". ") <= 2

    def test_interview_speaking_is_listed_and_installable(self, catalog):
        speaking = catalog.get("interview-speaking")

        assert speaking in catalog.samples()
        assert not speaking.manifest.hidden
        assert speaking.installable
        assert speaking.note_type.name == "Interview Speaking"
        assert [t.name for t in speaking.note_type.templates] == [
            "Ask",
            "Order",
            "Shadow",
            "Run",
            "Mock",
        ]
        for field in ("Answer", "KeyPhrases", "Options", "Section", "Topic", "Cue"):
            assert field in speaking.note_type.fields
        for name in ("guide.md", "guide.vi.md"):
            text = (SHIPPED / "interview-speaking" / name).read_text(encoding="utf-8")
            for gone in ("coming soon", "sắp có", "guide only", "nothing to install"):
                assert gone not in text.lower(), (name, gone)

    def test_every_interview_top_row_ends_with_conversation_views_slot(self, catalog):
        # ADR-038: the 💬 button sits at the right end of the chips row, on both sides.
        from omnia.core.reviewer.placement.card_slot import CardSlot

        slot = CardSlot("thread_view").html
        sample = catalog.get("interview-speaking")
        for template in sample.note_type.templates:
            for side in (template.front, template.back):
                rows = re.findall(r'<div class="iv-top">(.*?)</div>', side, re.S)
                assert rows, template.name
                for row in rows:
                    assert row.rstrip().endswith(slot), (template.name, row)
        assert ".iv-top .omnia-slot { margin-left: auto; }" in sample.note_type.css
        assert sample.manifest.is_newer_than(
            "1.0.0"
        )  # installed copies offer the update

    def test_interview_speaking_declares_conversation_view_on_its_fields(self, catalog):
        # ADR-040: the manifest declares the feature; it is on for the installed note type.
        decl, _step = catalog.get("interview-speaking").manifest.features
        assert (decl.feature_id, decl.default_on) == ("thread_view", True)
        assert dict(decl.note_type) == {
            "question_field": "Prompt",
            "answer_field": "Answer",
            "fallback_field": "Back",
        }

    def test_interview_speaking_declares_step_through_on_its_fields(self, catalog):
        _thread, decl = catalog.get("interview-speaking").manifest.features
        assert (decl.feature_id, decl.default_on) == ("step_through", True)
        assert dict(decl.note_type) == {
            "parts_field": "Parts",
            "answer_field": "Answer",
            "key_phrases_field": "KeyPhrases",
        }

    def test_every_declared_feature_exists_and_names_real_fields(self, catalog):
        from omnia.core.components.config.schema import schema_from_model
        from omnia.plugins.samples.sample import (
            SAMPLE_FEATURE_REGISTRY,
        )

        for sample in catalog.samples(include_hidden=True):
            for decl in sample.manifest.features:
                feature = SAMPLE_FEATURE_REGISTRY.get(decl.feature_id)
                assert feature is not None, (sample.id, decl.feature_id)
                kinds = {
                    f.key: f.kind for f in schema_from_model(feature.note_type_model)
                }
                for key, value in decl.note_type.items():
                    assert key in kinds, (sample.id, key)
                    if kinds[key] == "note_field":
                        assert value in sample.note_type.fields, (sample.id, value)

    def test_interview_speaking_has_no_template_quizzing_the_ask_card(self, catalog):
        # The Ask card is asked by the overlay; a template reporting its own score there would
        # turn the panel off (two quizzes). Order reports its taps, and is meant to.
        from omnia.core.reviewer.answer_events import reports_quiz

        templates = {
            t.name: t for t in catalog.get("interview-speaking").note_type.templates
        }
        assert not reports_quiz(templates["Ask"].front + templates["Ask"].back)
        assert reports_quiz(templates["Order"].front)

    def test_the_interview_guide_describes_the_memory_stages_design(self, catalog):
        guide = catalog.get("interview-speaking").guide

        for template in ("**Ask**", "**Order**", "**Shadow**", "**Run**"):
            assert template in guide
        assert "▶ Mock interview" in guide

    @pytest.mark.parametrize(
        ("name", "language"), [("guide.md", "en"), ("guide.vi.md", "vi")]
    )
    def test_the_interview_guide_quotes_the_panel_as_drawn(self, name, language):
        # The words the panel shows come from the overlay's own labels, in each language.
        from omnia.plugins.reviewing.memory_stage.overlay.builder import LABELS

        guide = (SHIPPED / "interview-speaking" / name).read_text(encoding="utf-8")
        for key in ("show_answer",):
            label = LABELS[key].vi if language == "vi" else str(LABELS[key])
            assert label in guide, (name, key)

    @pytest.mark.parametrize("name", ["guide.md", "guide.vi.md"])
    def test_the_interview_guides_cued_example_is_what_the_panel_shows(self, name):
        from omnia.plugins.reviewing.memory_stage.quiz import (
            AnswerText,
            HintMaker,
            HintStyle,
        )

        answer = (
            "I enjoy my current team, but I want to own a product end to end, and this "
            "role gives me that."
        )
        # The guide shows the first-and-last-letter style, the whole answer hinted.
        cue = HintMaker().hint(
            HintStyle.FIRST_LAST, AnswerText(answer).first_spelling, "seed"
        )
        guide_text = (SHIPPED / "interview-speaking" / name).read_text(encoding="utf-8")
        guide = " ".join(guide_text.split())
        assert " ".join(cue.split()).split(" ,")[0] in guide

    def test_the_interview_grading_order_is_the_ease_pipelines(self):
        # The guide numbers the graders; the pipeline orders them by their priorities.
        from omnia.plugins.grading import answer_grading, overdue_guard
        from omnia.plugins.reviewing import voice_answer

        # Memory Stages grades nothing (ADR-094): it has no step.
        priorities = {
            "Answer Grading": answer_grading._PRIORITY,
            "Voice Answer": voice_answer._PRIORITY,
            "Overdue Guard": overdue_guard._PRIORITY,
        }
        for name in ("guide.md", "guide.vi.md"):
            text = (SHIPPED / "interview-speaking" / name).read_text(encoding="utf-8")
            steps = {
                match[1]: int(match[0])
                for match in re.findall(
                    r"^\s*\| (\d) \| \*\*([^*]+)\*\* \|", text, re.M
                )
            }
            assert set(priorities) <= set(steps), (name, steps)
            by_step = sorted(priorities, key=steps.__getitem__)
            assert by_step == sorted(priorities, key=priorities.__getitem__), name

    def test_the_guide_covers_every_card_and_points_to_speaking(self, catalog):
        flow = _section(catalog.get("ankivocabulary").guide, "## How to use")

        for card in ("word2mean", "mean2word", "wordweb"):
            assert f"**{card}**" in flow
        assert "**Interview Speaking**" in flow

    def test_the_memory_numbers_it_quotes_are_memory_stages_defaults(self, catalog):
        # Each number the guide quotes is named as the default of the setting that changes it.
        from omnia.plugins.reviewing.memory_stage.asking.forms import FormPolicy
        from omnia.plugins.reviewing.memory_stage.asking.template_spec import (
            DEFAULT_DAILY_UNLOCK_CAP,
        )
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings

        policy = FormPolicy()
        flow = " ".join(
            _section(catalog.get("ankivocabulary").guide, "## How to use").split()
        )

        for quoted in (
            f"from {policy.type_stability_days:g} days' stability and "
            f"{policy.type_retrievability:.0%} recall",
            f"secure ({policy.secure_stability_days:g} days and "
            f"{policy.secure_retrievability:.0%})",
            f"**Notes unlocked per day** ({DEFAULT_DAILY_UNLOCK_CAP} by default)",
            f"From {policy.type_stability_days:g} days' stability and "
            f"{policy.type_retrievability:.0%} recall",
            f"**Hold back below** ({MemoryStageSettings().hold_below:.2f} by default)",
        ):
            assert quoted in flow, quoted

    def test_the_guide_explains_how_answers_are_graded(self, catalog):
        from omnia.plugins.grading.answer_grading.config import AnswerGradingSettings
        from omnia.plugins.grading.overdue_guard.config import OverdueGuardSettings

        guide = catalog.get("ankivocabulary").guide
        watch_out = " ".join(_section(guide, "## Watch out").split())
        guard = OverdueGuardSettings()

        # the numbers it quotes are the plugins' defaults, each named by its setting
        slow = AnswerGradingSettings().choice_slow_seconds
        for fact in (
            f"**Slower than** ({slow:g} s a question by default)",
            f"**And at least** ({guard.min_days} days by default)",
            f"**Late by at least** ({guard.ratio:g} of its interval by default)",
            "**Trusted answers** (a click on a choice or a quiz, by default)",
            f"**Late Hard waits at most** ({guard.hard_cap_factor:g}× by default)",
        ):
            assert fact in watch_out, fact
        pass_mark = (
            f"**Pass mark** ({AnswerGradingSettings().threshold:.0%} by default)"
        )
        assert pass_mark in _section(guide, "## How to use")
        for plugin in (
            "Answer Grading",
            "Memory Stages",
            "Overdue Guard",
            "Auto Flip",
        ):
            assert plugin in guide

    @pytest.mark.parametrize("sample_id", _WITH_A_GUIDE)
    def test_every_guide_has_a_vietnamese_version_of_the_same_shape(
        self, catalog, sample_id
    ):
        sample = catalog.get(sample_id)

        assert sample.languages == ("en", "vi")
        english, vietnamese = sample.guide_in("en"), sample.guide_in("vi")
        assert vietnamese != english
        # same structure: the same number of sections and sub-sections, tables and rows
        for prefix in ("# ", "## ", "### ", "| "):
            assert _count_lines(vietnamese, prefix) == _count_lines(english, prefix)
        # ...and the same headings in the same order
        assert _heading_levels(vietnamese) == _heading_levels(english)

    @pytest.mark.parametrize("sample_id", _WITH_A_GUIDE)
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_guide_has_the_learner_first_sections_in_order(
        self, catalog, sample_id, language
    ):
        # Decision 14: one tab per top-level section, so the set and order are the tabs.
        sample = catalog.get(sample_id)
        guide = sample.guide_in(language)

        assert [line for line in guide.splitlines() if line.startswith("## ")] == _tabs(
            catalog, sample, language
        )

    @pytest.mark.parametrize("sample_id", _GUIDED)
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_tab_is_short_and_in_its_shape(self, catalog, sample_id, language):
        guide = catalog.get(sample_id).guide_in(language)
        flow, watch_out, trouble, where = (
            _section(guide, heading) for heading in _SECTIONS[language]
        )

        # How to use: numbered steps, one screenshot each, at most one second flow
        steps = _STEP.findall(flow)
        assert 3 <= len(steps) <= _MAX_STEPS, len(steps)
        assert len(_IMAGE.findall(flow)) == len(steps)
        assert flow.count("\n### ") <= 1
        assert _body_lines(flow) <= _FLOW_LINES, _body_lines(flow)
        # Watch out: short bullets, no boxes
        assert len(re.findall(r"^- ", watch_out, re.M)) <= 10
        assert "\n>" not in watch_out
        # troubleshooting: one short table
        rows = [line for line in trouble.splitlines() if line.startswith("|")]
        assert 3 <= len(rows) <= 12, len(rows)  # header + rule + up to 10
        assert len(re.findall(r"^- ", where, re.M)) <= 5
        for tab in (watch_out, trouble, where):
            assert "\n### " not in tab
            assert _body_lines(tab) <= _TAB_LINES, _body_lines(tab)

    @pytest.mark.parametrize("sample_id", _PICTURED)
    def test_both_languages_show_the_same_screenshots(self, catalog, sample_id):
        sample = catalog.get(sample_id)
        english = _IMAGE.findall(sample.guide_in("en"))
        vietnamese = _IMAGE.findall(sample.guide_in("vi"))

        assert [src.replace(".vi.", ".") for src in vietnamese] == english
        for src in [*english, *vietnamese]:
            assert (sample.directory / src).is_file(), src

    @pytest.mark.parametrize("sample_id", _PICTURED)
    def test_every_picture_shipped_is_shown(self, catalog, sample_id):
        # A dark picture is shown through its light partner.
        sample = catalog.get(sample_id)
        shown = {
            src.split("/")[-1]
            for language in ("en", "vi")
            for src in _IMAGE.findall(sample.guide_in(language))
        }
        folder = sample.directory / "images"
        shipped = {p.name.replace(".dark.", ".") for p in folder.glob("*.png")}

        assert shipped <= shown, sorted(shipped - shown)

    @pytest.mark.parametrize("sample_id", _WITH_A_GUIDE)
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_guide_starts_by_installing_its_sample(
        self, catalog, sample_id, language
    ):
        sample = catalog.get(sample_id)
        flow = _section(sample.guide_in(language), _tabs(catalog, sample, language)[0])
        first = flow.split("\n2. ", 1)[0]

        assert "**Samples**" in first and f"**{sample.title}**" in first
        assert ("**Install**" if language == "en" else "**Cài**") in first

    @pytest.mark.parametrize("sample_id", _GUIDED)
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_guide_sets_up_every_grader_in_its_first_step(
        self, catalog, sample_id, language
    ):
        flow = _section(
            catalog.get(sample_id).guide_in(language), _SECTIONS[language][0]
        )
        first = flow.split("\n2. ", 1)[0]

        for grader in _GRADERS:
            assert f"**{grader}" in first, grader

    @pytest.mark.parametrize("sample_id", _WITH_A_GUIDE)
    @pytest.mark.parametrize("language", ["en", "vi"])
    def test_every_link_opens_a_guide_page_at_its_heading(
        self, catalog, sample_id, language
    ):
        # The settings window reads a study guide's links from the samples' folder, beside the
        # guides: a term or a feature guide opens in place, on the heading its anchor names.
        from omnia.core.language.guides import GuideCatalog, GuideSections

        guides = GuideCatalog(REPO_ROOT / "docs" / "guidance")
        sample = catalog.get(sample_id)
        page = f"{sample_id}/{sample.manifest.guide_files[language]}"
        for href in _LINK.findall(sample.guide_in(language)):
            link = guides.follow_beside(SHIPPED.name, page, href)
            assert link.document is not None, (page, href)
            anchor = href.partition("#")[2]
            if anchor:
                found = [
                    GuideSections.find(link.document.texts[code], anchor)
                    for code in link.document.languages
                ]
                assert (link.section, link.heading) in found, (page, href)

    def test_the_vietnamese_guide_keeps_the_card_names_and_the_numbers(self, catalog):
        guide = catalog.get("ankivocabulary").guide_in("vi")

        for kept in ("word2mean", "mean2word", "wordweb", "FSRS", "Auto Flip", "0.85"):
            assert kept in guide

    def test_the_chain_and_the_asking_card_match_the_redesign(self, catalog):
        tables = catalog.get("ankivocabulary").manifest.memory_stage.templates

        assert tables["word2mean"] == {
            "back_swaps": [
                {"from": "Definition (audio)", "to": "Example 1 (audio)", "with": []},
                {"from": "Definition (audio)", "to": "Example 2 (audio)", "with": []},
            ]
        }
        assert tables["mean2word"]["answer_field"] == "Word"
        assert tables["mean2word"]["choices_field"] == "Word (quiz)"
        # The definition's audio and cloze go with it, written out as linked pairs.
        assert tables["mean2word"]["front_swaps"] == [
            {
                "from": "Definition",
                "to": "Example 1",
                "with": [
                    {"from": "Definition (audio)", "to": "Example 1 (audio)"},
                    {"from": "Definition (cloze)", "to": "Example 1 (cloze)"},
                    {
                        "from": "Definition (cloze audio)",
                        "to": "Example 1 (cloze audio)",
                    },
                ],
            }
        ]
        assert tables["mean2word"]["unlocks_after"] == "word2mean"
        assert tables["wordweb"] == {"unlocks_after": "mean2word"}


class TestTheShippedDocuments:
    """Each ``sample.md`` is exactly what the writer writes: a re-export of an unchanged note
    type leaves ``git diff`` empty, and a hand edit the next export would not keep fails here
    rather than vanishing on the next refresh."""

    @pytest.mark.parametrize("sample_id", _SHIPPED_IDS)
    def test_each_document_is_what_the_writer_writes(self, sample_id):
        path = SHIPPED / sample_id / DOCUMENT_FILE

        assert SampleDocument.read(path).render().encode("utf-8") == path.read_bytes()


class TestTheVocabularyNoteTypeWorksInAnki:
    def test_the_first_field_is_the_word(self, catalog):
        # Anki refuses a note whose FIRST field is empty, and checks duplicates on it; with an
        # empty "Note ID" first, the Add dialog would refuse every new word.
        sample = catalog.get("ankivocabulary")

        assert sample.note_type.fields[0] == "Word"
        assert sample.note_type.sort_field == "Word"
        assert sample.smart_notes_entry["base_field"] == "Word"
        assert "Note ID" in sample.note_type.fields


class TestNothingPrivateShips:
    """A sample goes to strangers: no one's own endpoint, prompt URL, layout or decks."""

    @pytest.fixture(scope="class")
    def public(self):
        from omnia.plugins.samples.library.publishing.exporter import (
            public_provider_names,
        )

        return public_provider_names()

    @pytest.mark.parametrize("sample_id", ["ankivocabulary", "interview-speaking"])
    def test_every_row_uses_the_default_or_a_public_provider(
        self, catalog, public, sample_id
    ):
        for row in catalog.get(sample_id).smart_notes_entry["fields"]:
            provider = row.get("provider", "")
            assert provider == "" or provider in public, row["field"]
            assert not provider.startswith("custom:"), row["field"]
            assert "http" not in row.get("prompt", ""), row["field"]

    @pytest.mark.parametrize("sample_id", ["ankivocabulary", "interview-speaking"])
    def test_no_layout_and_no_decks(self, catalog, sample_id):
        entry = catalog.get(sample_id).smart_notes_entry

        assert entry.get("node_positions", {}) == {}
        assert entry.get("decks", []) == []


class TestAgainstSmartNotes:
    def test_the_entry_parses_with_smart_notes_own_model(self, catalog):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesNoteTypeConfig,
        )

        entry = catalog.get("ankivocabulary").smart_notes_entry
        config = SmartNotesNoteTypeConfig.parse_obj(entry)

        assert config.note_type == "AnkiVocabulary"
        assert config.base_field == "Word"

    @pytest.mark.parametrize(
        "slug",
        [
            "pick-relation",
            "relation-audio-pack",
            "speak-first-item",
        ],
    )
    def test_each_tool_compiles_with_smart_notes_own_loader(
        self, catalog, slug, tmp_path
    ):
        from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
            UserToolLoader,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
            UserToolSource,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
            UserToolStore,
        )

        text = catalog.get("ankivocabulary").tools[slug]
        loader = UserToolLoader(UserToolStore(tmp_path))

        tool_cls = loader.compile_tool(UserToolSource.parse(slug, text))

        assert tool_cls is not None


class TestTheVoiceAnswerPresetParsesWithVoiceAnswersOwnModel:
    """ADR-027: the library writes Voice Answer's note type settings as raw JSON, so what it
    writes for each sample is pinned by resolving it with Voice Answer's own settings model.
    """

    @classmethod
    def _scopes(cls, sample):
        """The settings each card of ``sample``'s note type reads, once its preset is written."""
        scoped = cls._scoped(sample)
        return lambda template: scoped.for_note_type(77, template)

    @staticmethod
    def _scoped(sample):
        """Voice Answer's settings per scope, once ``sample``'s preset is written (id 77)."""
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.samples.library.install.ledger import (
            NoteTypeScopeLink,
        )
        from tests.plugins.samples.library.library_fakes import FakeRepo

        repo = FakeRepo()
        link = NoteTypeScopeLink(repo, "voice_answer", lambda _name: 77)
        preset = sample.manifest.settings.by_section["voice_answer"]
        assert link.write(sample.note_type.name, preset)
        return NoteTypeSettings(VoiceAnswerSettings, repo.sections["voice_answer"])

    def test_the_written_entry_reads_the_samples_answer_and_key_phrases(self, catalog):
        from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
            CardView,
            ModelAnswerResolver,
        )
        from omnia.plugins.reviewing.voice_answer.matching.reference import AnswerFields

        sample = catalog.get("interview-speaking")
        name = sample.note_type.name
        settings_on = self._scopes(sample)
        # Every card of the note type is compared with Back and Say, as before cards were
        # read for their own answer field: the Ask card would otherwise read Answer.
        fields = {field: "" for field in sample.note_type.fields}
        fields.update(
            Answer="short", Back="the model answer", Say="said", KeyPhrases="a||b"
        )
        expected = AnswerFields(("Back", "Say"), "KeyPhrases").read(fields)
        for template in sample.note_type.templates:
            card = CardView(
                name, template.front, template.back, fields, template=template.name
            )
            resolver = ModelAnswerResolver(settings_on(template.name))
            assert resolver.answer(card) == expected, template.name

    def test_ankivocabulary_answers_mean2word_by_its_word_unstemmed(self, catalog):
        from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
            CardView,
            ModelAnswerResolver,
        )

        sample = catalog.get("ankivocabulary")
        name = sample.note_type.name
        settings_on = self._scopes(sample)
        fields = {field: "" for field in sample.note_type.fields}
        fields.update(Word="resilience")

        resolver = ModelAnswerResolver(settings_on("mean2word"))
        answer = resolver.answer(CardView(name, fields=fields, template="mean2word"))

        assert (answer.key_phrases, answer.stem) == (("resilience",), False)
        scoped = self._scoped(sample)
        assert scoped.enabled_for(77, "mean2word")
        assert scoped.enabled_for(77, "word2mean")
        assert not scoped.enabled_for(77, "wordweb")

    def test_ankivocabulary_moves_word2mean_on_with_any_synonym_or_antonym(
        self, catalog
    ):
        from omnia.core.language.notes.items import ItemReader, ItemSource
        from omnia.plugins.reviewing.voice_answer.matching.answer_source import MANUAL

        sample = catalog.get("ankivocabulary")
        settings = self._scopes(sample)("word2mean")
        fields = {field: "" for field in sample.note_type.fields}
        fields.update(Synonyms="brave, bold", Antonyms="cowardly")

        said = [
            item.answer
            for source in ItemSource.all_of(settings.done_items)
            for item in source.read(ItemReader(), fields)
        ]

        assert settings.done_enabled and settings.mode == MANUAL
        assert said == ["brave", "bold", "cowardly"]
        assert not self._scopes(sample)("mean2word").done_items

    def test_installed_copies_are_offered_the_update_that_writes_it(self, catalog):
        assert catalog.get("interview-speaking").manifest.is_newer_than("1.2.0")

    @pytest.mark.parametrize(
        ("sample_id", "written"),
        [
            (
                "ankivocabulary",
                {
                    "name": "AnkiVocabulary",
                    "values": {},
                    "enabled": False,
                    "cards": {
                        "mean2word": {
                            "values": {
                                "answer_fields": "Word",
                                "key_phrases_field": "Word",
                                "stem": False,
                            },
                            "enabled": True,
                        },
                        "word2mean": {
                            "values": {
                                "mode": "manual",
                                "done_enabled": True,
                                "done_items": [
                                    {
                                        "field": name,
                                        "items": {"mode": "auto"},
                                        "answer_part": {"mode": "auto"},
                                        "hide_with": [f"span.wl.wl{name[:3]}"],
                                    }
                                    for name in ("Synonyms", "Antonyms")
                                ],
                            },
                            "enabled": True,
                        },
                    },
                },
            ),
            (
                "interview-speaking",
                {
                    "name": "Interview Speaking",
                    "values": {
                        "answer_fields": "Back, Say",
                        "key_phrases_field": "KeyPhrases",
                    },
                },
            ),
        ],
    )
    def test_the_written_entry_is_what_the_voice_answer_key_wrote(
        self, catalog, sample_id, written
    ):
        # ADR-129 moved the manifest's ``voice_answer`` into ``settings``: an install writes
        # exactly what it wrote before.
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = catalog.get(sample_id)
        repo = FakeRepo()
        NoteTypeScopeLink(repo, "voice_answer", lambda _name: 77).write(
            sample.note_type.name, sample.manifest.settings.by_section["voice_answer"]
        )

        assert repo.sections["voice_answer"] == {"note_type_overrides": {"77": written}}


def _presets() -> list:
    """Each shipped sample's preset for a feature (ADR-129), as a test case."""
    return [
        pytest.param(sample.id, section, id=f"{sample.id}-{section}")
        for sample in SampleCatalog(SHIPPED).samples(include_hidden=True)
        for section in sample.manifest.settings.by_section
    ]


class TestEveryPresetParsesWithItsFeaturesModel:
    """ADR-027: a sample's ``settings`` are written as raw JSON into each feature's section, so
    every shipped preset is pinned by reading each scope back with the feature's own model.
    """

    @pytest.mark.parametrize(("sample_id", "section"), _presets())
    def test_each_scope_reads_as_preset(self, catalog, sample_id, section):
        import omnia.plugins  # noqa: F401  (registers every feature)
        from omnia.core.components.config.note_types import NoteTypeSettings
        from omnia.core.registry import get_registered
        from omnia.plugins.samples.library.install.ledger import NoteTypeScopeLink
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = catalog.get(sample_id)
        preset = sample.manifest.settings.by_section[section]
        model = get_registered()[section].config_model
        repo = FakeRepo()
        assert NoteTypeScopeLink(repo, section, lambda _name: 77).write(
            sample.note_type.name, preset
        )

        settings = NoteTypeSettings(model, repo.sections[section])
        for scope, values in preset.scopes().items():
            read = settings.for_note_type(77, scope)
            assert {key: getattr(read, key) for key in values} == values, scope


class TestTheRolesParseWithMemoryStagesOwnModel:
    """ADR-027: the library writes Memory Stages' ``note_types`` as raw JSON, so the result is
    pinned by parsing it with Memory Stages' own settings model."""

    def test_written_roles_read_back_as_the_shipped_card_types(self, catalog):
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
        from omnia.plugins.samples.library.install.ledger import (
            NoteTypeEntryLink,
        )
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = catalog.get("ankivocabulary")
        repo = FakeRepo()
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            sample.note_type.name, sample.manifest.memory_stage
        )

        settings = MemoryStageSettings(**repo.raw_section("memory_stage"))
        templates = [t.name for t in sample.note_type.templates]
        setup = settings.note_type_map().setup(
            sample.note_type.name, templates, ["mean2word"]
        )

        assert dict(UnlockChain.of(setup.templates).after) == {
            "mean2word": "word2mean",
            "wordweb": "mean2word",
        }
        assert [t for t, spec in setup.templates.items() if spec.asks] == ["mean2word"]
        assert setup.templates["word2mean"].back_swaps
        assert not setup.templates["word2mean"].front_swaps


class TestInterviewSpeakingSetsUpMemoryStages:
    """ADR-027: the sample's ``memory_stage`` block is written as raw JSON, so what it sets is
    pinned by reading it back with Memory Stages' own model."""

    def test_roles_and_overlay_read_back_with_memory_stages_model(self, catalog):
        from omnia.plugins.reviewing.memory_stage.asking.setup_checks import (
            NoteTypeModel,
            SetupChecks,
            TemplateFront,
        )
        from omnia.plugins.reviewing.memory_stage.config import MemoryStageSettings
        from omnia.plugins.reviewing.memory_stage.relations.chain import UnlockChain
        from omnia.plugins.samples.library.install.ledger import (
            NoteTypeEntryLink,
        )
        from tests.plugins.samples.library.library_fakes import FakeRepo

        sample = catalog.get("interview-speaking")
        name = sample.note_type.name
        repo = FakeRepo()
        assert NoteTypeEntryLink(repo, "memory_stage").write(
            name, sample.manifest.memory_stage
        )

        templates = [t.name for t in sample.note_type.templates]
        setup = (
            MemoryStageSettings(**repo.raw_section("memory_stage"))
            .note_type_map()
            .setup(name, templates, [])
        )
        ask = setup.templates["Ask"]

        assert ask.asks
        assert ask.pool_fields() == ("Answer", "Section", "Topic")
        assert "Figure" not in ask.fields()  # never an answer, a cue or a distractor
        assert ask.choices_field == "Options"
        assert [t for t, spec in setup.templates.items() if spec.asks] == ["Ask"]
        assert dict(UnlockChain.of(setup.templates).after) == {
            "Order": "Ask",
            "Shadow": "Order",
            "Run": "Shadow",
        }
        # Memory Stages' own check finds nothing wrong with what was installed.
        model = NoteTypeModel(
            name,
            tuple(sample.note_type.fields),
            tuple(
                TemplateFront(t.name, t.front, t.back)
                for t in sample.note_type.templates
            ),
        )
        assert SetupChecks(model, setup).run() == []


#: Interview Speaking's fields as 1.1.0 shipped them: notes map by name, so these never move.
_FIELDS_1_1 = (
    "ID",
    "Format",
    "Section",
    "Topic",
    "Stage",
    "Prompt",
    "Cue",
    "Back",
    "Say",
    "Options",
    "AnswerKey",
    "ViCue",
    "KeyPhrases",
    "FollowUps",
    "StoryID",
    "Beat",
    "RunCues",
    "Source",
    "Grading",
    "Prompt audio",
    "Answer audio",
    "Answer",
    "AskCard",
    "OrderCard",
    "ShadowCard",
    "RunCard",
)
#: Each template's switch field: the note fills exactly one, which makes that one card.
_CARD_FIELD = {
    "Ask": "AskCard",
    "Order": "OrderCard",
    "Shadow": "ShadowCard",
    "Run": "RunCard",
}
#: A figure with a caption, so a reader that took the field would show words, not nothing.
_FIGURE = '<img src="figure.png"> Figure 1: the request path'


class TestInterviewSpeakingFigure:
    """The optional Figure: a diagram on the back of every card, never on the front."""

    @pytest.fixture(scope="class")
    def sample(self, catalog):
        return catalog.get("interview-speaking")

    def test_figure_is_added_after_every_existing_field(self, sample):
        assert sample.note_type.fields[: len(_FIELDS_1_1) + 1] == (
            *_FIELDS_1_1,
            "Figure",
        )
        # installed 1.1.0 copies are offered the update that adds it
        assert sample.manifest.is_newer_than("1.1.0")

    @pytest.mark.parametrize("template", list(_CARD_FIELD))
    def test_the_figure_shows_on_the_back_only(self, sample, template):
        spec = sample.note_type.template(template)
        note = {_CARD_FIELD[template]: "x", "Figure": _FIGURE, "Answer": "A."}

        front, back = _render(spec.front, note), _render(spec.back, note)

        assert "figure.png" not in front and "iv-figure" not in front
        assert 'class="iv-figure"' in back and _FIGURE in back

    @pytest.mark.parametrize("template", list(_CARD_FIELD))
    def test_an_empty_figure_renders_nothing(self, sample, template):
        spec = sample.note_type.template(template)
        note = {_CARD_FIELD[template]: "x", "Figure": " ", "Answer": "A."}

        assert "iv-figure" not in _render(spec.back, note)
        assert "Figure" not in spec.gap_refs()

    @pytest.mark.parametrize(
        ("template", "above", "below"),
        [
            ("Ask", 'id="iv-answer"', 'id="iv-notes-box"'),
            ("Order", 'id="iv-cues"', 'class="why"'),
            ("Shadow", 'id="iv-keys"', 'class="foot"'),
            ("Run", 'id="iv-keys"', 'id="iv-fu"'),
        ],
    )
    def test_the_figure_sits_under_the_answer_and_above_the_notes(
        self, sample, template, above, below
    ):
        back = sample.note_type.template(template).back

        assert back.index(above) < back.index("iv-figure") < back.index(below)

    def test_a_click_toggles_the_larger_view(self, sample, run_in_page):
        handler = re.search(
            r'class="iv-figure" onclick="([^"]+)"',
            sample.note_type.template("Ask").back,
        )[1]

        (states,) = run_in_page(
            'var el = document.createElement("div"); el.className = "iv-figure";',
            f"var click = new Function({json.dumps(handler)});",
            "var seen = []; click.call(el); seen.push(el.className);",
            "click.call(el); seen.push(el.className); out.push(seen);",
        )

        assert states == ["iv-figure zoom", "iv-figure"]

    def test_no_reader_takes_the_figure(self, sample):
        # Voice Answer's coverage, Conversation View's panel and any read-aloud tag read their
        # own fields; a Figure must change none of them (Memory Stages: see its own test).
        from omnia.plugins.reviewing.voice_answer.config import VoiceAnswerSettings
        from omnia.plugins.reviewing.voice_answer.matching.answer_source import (
            CardView,
            ModelAnswerResolver,
        )
        from omnia.plugins.samples.sample.shared_features.conversation_view.spec import (
            ThreadSpec,
        )

        note = {name: "" for name in sample.note_type.fields}
        note.update(Prompt="Q?", KeyPhrases="own a product")
        with_figure = {**note, "Figure": _FIGURE}

        answers = ModelAnswerResolver(VoiceAnswerSettings())
        for template in sample.note_type.templates:
            name, front, back = sample.note_type.name, template.front, template.back
            assert answers.answer(CardView(name, front, back, with_figure)) == (
                answers.answer(CardView(name, front, back, note))
            ), template.name
        tags = ("thread::t", "thread-step::1", "thread-part::1")
        assert ThreadSpec().read(1, tags, with_figure).answer == ""
        for template in sample.note_type.templates:
            for tag in re.findall(r"\{\{([^{}]+)\}\}", template.front + template.back):
                assert not ("tts" in tag and "Figure" in tag), (template.name, tag)

    def test_an_update_adds_the_figure_and_writes_no_note(self, sample):
        from omnia.plugins.samples.library.install.installer import (
            InstallMode,
            SampleInstaller,
        )
        from tests.plugins.samples.library.library_fakes import FakeCollection

        col = FakeCollection()
        name = sample.note_type.name
        col.models.add_existing(
            name, list(_FIELDS_1_1), [t.name for t in sample.note_type.templates]
        )
        col.models.notes[name] = 40
        installer = SampleInstaller(sample)

        plan = installer.plan(col, InstallMode.UPDATE)
        installer.apply(col, plan)

        assert plan.diff.fields_to_add == ("Figure", "Parts", "MockCard", "Parts audio")
        assert plan.diff.blank_fields == ()  # an empty Figure leaves no gap to warn of
        assert "one-way (full) sync" in "\n".join(plan.describe())
        model = col.models.by_name(name)
        assert [f["name"] for f in model["flds"]] == [
            *_FIELDS_1_1,
            "Figure",
            "Parts",
            "MockCard",
            "Parts audio",
        ]
        assert col.log == [
            f"undo_entry:Install sample: {sample.title}",
            f"update_dict:{name}",  # the new fields, saved before the templates
            f"update_dict:{name}",
            "set_config:omnia:smart_notes:undoable=True",  # the audio rows (1.11.0)
            "merge_undo:7",
        ]


_SECTION = re.compile(r"\{\{([#^])\s*([^{}]+?)\s*\}\}(.*?)\{\{/\s*\2\s*\}\}", re.S)
_TAG = re.compile(r"\{\{([^{}#^/][^{}]*)\}\}")


def _render(template: str, fields: dict[str, str]) -> str:
    """Anki's template rendering, as far as these templates use it: sections and fields.

    A section shows when its field is not blank (``^``: when it is); ``{{a:b:Field}}`` reads
    Field; a field the note does not have reads as empty, as ``{{Tags}}`` does here.
    """

    def section(match: re.Match[str]) -> str:
        kind, name, body = match.groups()
        filled = bool(fields.get(name, "").strip())
        return _render(body, fields) if filled == (kind == "#") else ""

    shown = _SECTION.sub(section, template)
    return _TAG.sub(lambda m: fields.get(m[1].split(":")[-1].strip(), ""), shown)


def _count_lines(text: str, prefix: str) -> int:
    # a table inside a step is indented under it, and counts as much as one outside
    return sum(1 for line in text.splitlines() if line.lstrip().startswith(prefix))


def _body_lines(section: str) -> int:
    """A tab's non-blank source lines, its heading left out."""
    return sum(1 for line in section.splitlines()[1:] if line.strip())


def _heading_levels(text: str) -> list[str]:
    return [line.split(" ")[0] for line in text.splitlines() if line.startswith("#")]


def _tabs(catalog: SampleCatalog, sample, language: str) -> list[str]:
    """The top-level headings ``sample``'s guide must have, in order: ADR-066's four, or, for
    a bundle whose members ship no guide of their own, one per member named as its pane names
    the member (its role's title), in the members' order (ADR-130)."""
    members = catalog.members(sample)
    if not members or any(member.guides for member in members):
        return list(_SECTIONS[language])
    titles = [sample.manifest.member_roles[member.id].title for member in members]
    return [f"## {title.vi if language == 'vi' else title}" for title in titles]


def _section(guide: str, heading: str) -> str:
    """The top-level section ``heading`` opens, up to the next one (its tab's text)."""
    lines = guide.splitlines()
    start = lines.index(heading)
    end = next(
        (i for i in range(start + 1, len(lines)) if lines[i].startswith("## ")),
        len(lines),
    )
    return "\n".join(lines[start:end])


#: A version's notes are read before pressing Update: a few short bullets, never a list.
_MAX_NOTES = 4


class TestEverySmartNotesRuleNamesRealFields:
    """Every rule, prompt placeholder, dependency and tool param names a field of the note type.

    A renamed or removed field left in a rule reads as "generation quietly stopped": the prompt
    gets an empty value, or a hard dependency blocks the row forever.
    """

    @pytest.fixture(scope="class")
    def rules(self, catalog, tmp_path_factory):
        from omnia.plugins.intelligence.smart_notes.config import (
            SmartNotesNoteTypeConfig,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            compile_field_rule,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.loader import (
            UserToolLoader,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.source import (
            UserToolSource,
        )
        from omnia.plugins.intelligence.smart_notes.toolbox.user.store import (
            UserToolStore,
        )

        sample = catalog.get("ankivocabulary")
        # Compiled (and so registered) first: a user tool's params name fields too.
        loader = UserToolLoader(UserToolStore(tmp_path_factory.mktemp("tools")))
        for slug, text in sample.tools.items():
            loader.compile_tool(UserToolSource.parse(slug, text))
        config = SmartNotesNoteTypeConfig.parse_obj(sample.smart_notes_entry)
        return sample, [compile_field_rule(f, config.base_field) for f in config.fields]

    def test_no_rule_names_a_missing_field(self, rules):
        from omnia.plugins.intelligence.smart_notes.engine.interpolation import (
            extract_field_refs,
        )
        from omnia.plugins.intelligence.smart_notes.engine.rules import (
            rule_prerequisites,
        )

        sample, compiled = rules
        fields = set(sample.note_type.fields)
        missing = {}
        for rule in compiled:
            named = {rule.target_field, *extract_field_refs(rule.prompt)}
            named |= {dep.field for dep in rule.depends_on}
            named |= {name for name, _kind in rule_prerequisites(rule)}
            gone = sorted(named - fields)
            if gone:
                missing[rule.target_field] = gone

        assert missing == {}

    def test_the_rules_order_the_lists_before_what_reads_them(self, rules):
        from omnia.plugins.intelligence.smart_notes.engine.dependencies.ordering import (
            order_rules,
        )

        order = [rule.target_field for rule in order_rules(rules[1])]

        def before(first, then):
            assert order.index(first) < order.index(then), (first, then)

        before("Synonyms", "Antonyms")
        before("Synonyms", "Relation (synonym audio)")
        before("Antonyms", "Relation (antonym audio)")
        before("Synonyms", "Synonyms (audio)")
        before("Antonyms", "Synonyms (audio)")
        before("Synonyms", "Word (quiz)")
        before("Antonyms", "Word (quiz)")
        before("Meaning (vi)", "Meaning (vi, audio)")


class TestOnlyTheRowsThatOptInAreMeantForOneKindOfNote:
    """A row's ``applies_when`` keeps it off the notes that leave that field empty.

    Only the IELTS rows whose note type holds two kinds of note declare one; every other
    shipped row is meant for every note, exactly as before the option existed.
    """

    _DECLARED = {
        ("ielts-listening", "Audio"): "Ideas",
        ("ielts-listening", "Audio 2"): "Ideas",
        ("ielts-listening", "Audio 3"): "Ideas",
        ("ielts-listening", "Echo audio"): "Ideas",
        ("ielts-listening", "Exam audio"): "ExamCard",
        ("ielts-writing", "Opening audio"): "Opening",
        ("ielts-speaking", "Opening audio"): "Opening",
        ("ielts-speaking", "Question audio"): "Ideas",
        ("ielts-speaking", "Model audio"): "Ideas",
        ("ielts-speaking", "Question audio 3"): "Ideas 3",
        ("ielts-speaking", "Model audio 3"): "Ideas 3",
        ("ielts-speaking", "Prompt audio"): "ExamCard",
        ("ielts-speaking", "Parts audio"): "Parts",
        # The notes of versions 1.x have no opening.
        ("learning-quiz", "Opening audio"): "Opening",
    }

    def test_exactly_these_rows_declare_one(self, catalog):
        declared = {
            (sample.id, row["field"]): row["applies_when"]
            for sample in catalog.samples(include_hidden=True)
            if sample.smart_notes_entry
            for row in sample.smart_notes_entry["fields"]
            if "applies_when" in row
        }

        assert declared == self._DECLARED

    def test_each_names_a_field_of_its_note_type(self, catalog):
        for (sample_id, field), condition in self._DECLARED.items():
            assert condition in catalog.get(sample_id).note_type.fields, field


class TestTheShippedQuickAsks:
    """ADR-146: a shipped question is about the word on the card, never about Omnia or Anki."""

    def test_ankivocabulary_ships_its_four(self, catalog):
        asks = catalog.get("ankivocabulary").manifest.quick_asks

        assert [str(ask.name) for ask in asks] == [
            "Compare synonyms",
            "Compare antonyms",
            "When natives use it",
            "Quiz me",
        ]
        # Kept, the quiz would be the same question for ever.
        assert [ask.remember for ask in asks] == [True, True, True, False]

    @pytest.mark.parametrize(
        ("sample_id", "varies"),
        [
            ("ielts-listening", ["quiz_me"]),
            ("ielts-reading", ["quiz_me"]),
            ("ielts-writing", ["study_this", "why_wrong", "sentence_to_fix"]),
            # Two of its questions are about what the learner has just said.
            ("ielts-speaking", ["study_this", "why_wrong", "examiner"]),
            ("interview-speaking", ["follow_up"]),
            ("learning-quiz", ["study_this", "why_wrong", "quiz_me"]),
        ],
    )
    def test_the_study_samples_ship_four_and_keep_all_that_stay_true(
        self, catalog, sample_id, varies
    ):
        asks = catalog.get(sample_id).manifest.quick_asks

        assert len(asks) == 4
        assert [ask.id for ask in asks if not ask.remember] == varies

    @pytest.mark.parametrize("sample_id", ["ielts-listening", "ielts-reading"])
    def test_every_card_has_a_question_but_the_whole_exam(self, catalog, sample_id):
        sample = catalog.get(sample_id)
        asked = {s.card for ask in sample.manifest.quick_asks for s in ask.where}

        # A whole part or passage is far over what a question holds of a field.
        assert {t.name for t in sample.note_type.templates} - asked == {"Exam"}

    @pytest.mark.parametrize("sample_id", _SHIPPED_IDS)
    def test_each_is_answered_from_the_models_own_knowledge(self, catalog, sample_id):
        guard = shipped_guard()

        for ask in catalog.get(sample_id).manifest.quick_asks:
            verdict = guard.check(ask.text, card=True)
            assert verdict.verdict is Verdict.IN_SCOPE, ask.id
            assert verdict.own_knowledge_only, ask.id


class TestEveryVersionSaysWhatChanged:
    """Every version bump comes with learner-facing notes in English and Vietnamese."""

    @pytest.mark.parametrize("sample_id", _SHIPPED_IDS)
    def test_the_current_version_has_its_changes_entry(self, catalog, sample_id):
        manifest = catalog.get(sample_id).manifest

        assert manifest.changes.get(manifest.version) is not None, (
            f"{sample_id} {manifest.version}: add a 'changes' entry for this version "
            "(1-4 bullets, en + vi, what the learner will notice)"
        )

    @pytest.mark.parametrize("sample_id", _SHIPPED_IDS)
    def test_no_entry_is_newer_than_the_sample(self, catalog, sample_id):
        manifest = catalog.get(sample_id).manifest

        assert manifest.changes.newer_than(manifest.version) == ()

    @pytest.mark.parametrize("sample_id", _SHIPPED_IDS)
    def test_each_entry_has_a_few_bullets_in_both_languages(self, sample_id):
        # Read raw: the parsed notes fall back to English, which would hide a missing "vi".
        manifest = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE).manifest

        for entry in manifest.get("changes", []):
            english, vietnamese = entry.get("en", []), entry.get("vi", [])
            assert 1 <= len(english) <= _MAX_NOTES, entry["version"]
            assert len(vietnamese) == len(english), entry["version"]
            assert all(note.strip() for note in [*english, *vietnamese])
            assert not set(english) & set(vietnamese), entry["version"]


class TestAnkiVocabularyImagePrompt:
    """1.8.1: the Image row's meta-prompt goes to the text model before the image model."""

    def test_the_image_row_uses_the_llm_prompt_mode(self, catalog):
        rows = catalog.get("ankivocabulary").smart_notes_entry["fields"]
        image = next(r for r in rows if r["field"] == "Image")
        assert image["type"] == "image"
        assert image["prompt_mode"] == "llm"


class TestAnkiVocabularyHtml5Audio:
    """1.8.0 (ADR-102): one ``<audio>`` field per clip, and no filename copy anywhere."""

    def test_no_filename_field_is_left(self, catalog):
        sample = catalog.get("ankivocabulary")
        assert sample.note_type is not None
        assert not [f for f in sample.note_type.fields if "filename" in f]
        rows = sample.smart_notes_entry["fields"]
        assert not [r["field"] for r in rows if "filename" in r["field"]]
        for row in rows:
            assert "filename" not in row.get("prompt", ""), row["field"]
            assert all("filename" not in d["field"] for d in row.get("depends_on", []))
        assert "extract-audio-file-name" not in sample.tools

    def test_every_spoken_row_writes_html5_audio(self, catalog):
        rows = catalog.get("ankivocabulary").smart_notes_entry["fields"]
        spoken = [r for r in rows if r["type"] == "tts"]
        assert len(spoken) == 12
        assert all(r.get("audio_tag") == "html5" for r in spoken)

    def test_each_retired_filename_field_hands_over_to_its_audio_field(self, catalog):
        retired = catalog.get("ankivocabulary").manifest.retired_fields
        audio = {r.field: r.into for r in retired.removals if r.carry == "html5_audio"}
        assert len(audio) == 11
        assert all(f == a.replace(")", " filename)") for f, a in audio.items())


class TestSettingsBlocks:
    """1.8.3 / 1.9.1 / 1.3.1: a side's tunable timings sit in one Settings block, its first script."""

    _BEGIN = "/* ===== Settings: edit these to tune this card ===== */"
    _SCRIPT = re.compile(r"<script>(.*?)</script>", re.S)
    _KEY = re.compile(r"^\s*([A-Z_]+):", re.M)
    #: The sides that have something to tune; every other side has no block.
    _TUNED = {
        "interview-speaking": {"Order front", "Run front", "Mock front"},
        "learning-quiz": {"Lesson front"},
    }

    @staticmethod
    def _sides(sample_id: str) -> dict[str, str]:
        sample = SampleDocument.read(SHIPPED / sample_id / DOCUMENT_FILE)
        assert sample.note_type is not None
        return {
            f"{t['name']} {side}": t[side]
            for t in sample.note_type["templates"]
            for side in ("front", "back")
        }

    @pytest.mark.parametrize("sample_id", sorted(_TUNED))
    def test_a_tuned_side_opens_with_one_block_of_exactly_what_it_uses(self, sample_id):
        for name, source in self._sides(sample_id).items():
            scripts = self._SCRIPT.findall(source)
            blocks = [s for s in scripts if self._BEGIN in s]
            if name not in self._TUNED[sample_id]:
                assert not blocks and "CFG." not in source, name
                continue
            assert len(blocks) == 1 and scripts[0] is blocks[0], name
            defined = set(self._KEY.findall(blocks[0]))
            # A shared block is handed the settings as cfg, or asks for one by its name.
            reads = r"\b(?:CFG|cfg)\.([A-Z_]+)|\bsetting\(\"([A-Z_]+)\""
            used = {
                key for pair in re.findall(reads, "".join(scripts[1:])) for key in pair
            } - {""}
            assert defined and used == defined, name

    def test_no_former_delay_is_left_a_literal(self):
        sides = {**self._sides("interview-speaking"), **self._sides("learning-quiz")}
        source = "".join(sides.values())
        assert "setTimeout(IV.showAnswer,1000)" not in source
        assert "s>=120" not in source and "},500);" not in source
        assert "right ? 900 : 2200" not in source


class TestEveryBundlesOwnDefaultsParse:
    """A bundle's ``features.<id>.defaults`` is read with the feature's own model only once
    installed; one that does not parse costs the learner that course's settings (ADR-128).
    """

    @pytest.mark.parametrize(("feature_id", "defaults"), _declared_defaults())
    def test_with_the_features_own_model(self, feature_id, defaults):
        from omnia.plugins.samples.sample.registry import registered_sample_features

        feature = registered_sample_features()[feature_id]

        feature.config_model.parse_obj(defaults)


#: IELTS's members in its order, and each one's Study Path card roles (ADR-128): the first card
#: of each chain is a lesson (the note type's role, learn); the cards it opens play none, so a
#: card Memory Stages has not opened yet never holds an Exam back; the Exam is the mock. The
#: cards a note type no longer makes (:data:`_KEPT_CARDS`) keep their role on installed copies.
_IELTS_ROLES = {
    "ielts-listening": {
        "Dictation": "none",
        "Catch": "none",
        "Echo": "none",
        "Exam": "mock",
    },
    "ielts-reading": {
        "Find the sentence": "none",
        "True or False": "none",
        "Gist": "none",
        "Spot": "none",
        "Judge": "none",
        "Exam": "mock",
    },
    "ielts-writing": {
        **{
            f"{card} {task}": "none"
            for task in (1, 2)
            for card in ("Frame", "Fix", "Draft")
        },
        **dict.fromkeys(("Plan", "Frame", "Fix", "Draft"), "none"),
        "Exam": "mock",
    },
    "ielts-speaking": {
        **{
            f"{card} {part}": "none"
            for part in (1, 2, 3)
            for card in ("Shadow", "Talk")
        },
        **dict.fromkeys(("Ask", "Shadow", "Talk"), "none"),
        "Exam": "mock",
    },
}
#: Cards of earlier versions, which an update never deletes.
_KEPT_CARDS = {
    *("Catch", "Echo", "Gist", "Spot", "Judge"),
    *("Ask", "Shadow", "Talk", "Plan", "Frame", "Fix", "Draft"),
}


class TestTheIeltsBundle:
    """IELTS (Academic): four skills installed as one, with a Study Path of its own."""

    @staticmethod
    def _decl(catalog):
        (decl,) = catalog.get("ielts").manifest.features
        return decl

    @classmethod
    def _settings(cls, catalog):
        from omnia.plugins.samples.sample.shared_features.study_path.config import (
            StudyPathSettings,
        )

        return StudyPathSettings.parse_obj(dict(cls._decl(catalog).defaults))

    def test_it_installs_the_four_skills_and_brings_study_path(self, catalog):
        ielts = catalog.get("ielts")
        decl = self._decl(catalog)

        assert ielts.is_bundle and ielts.installable and ielts.note_type is None
        assert ielts in catalog.samples() and ielts.title == "IELTS (Academic)"
        assert [m.id for m in catalog.members(ielts)] == list(_IELTS_ROLES)
        assert (decl.feature_id, decl.default_on) == ("study_path", True)
        for member_id, card_roles in _IELTS_ROLES.items():
            member = catalog.get(member_id)
            templates = [t.name for t in member.note_type.templates]
            assert catalog.bundle_of(member) is ielts
            assert member in catalog.samples() and not member.guides
            assert decl.for_member(member_id).note_type == {
                "role": "learn",
                "card_roles": card_roles,
            }
            assert (
                set(card_roles) - _KEPT_CARDS < set(templates)
                and templates[-1] == "Exam"
            )

    def test_its_defaults_are_study_paths_own_and_the_bundles_only_case(self, catalog):
        settings = self._settings(catalog)

        assert (settings.learn_stability_days, settings.learn_retrievability) == (
            7,
            0.85,
        )
        assert (settings.learned_share, settings.daily_mock_unlocks) == (0.8, 2)
        # TestEveryBundlesOwnDefaultsParse reads this one with Study Path's model.
        assert [case.id for case in _declared_defaults()] == ["ielts-study_path"]

    @pytest.mark.parametrize(
        ("deck", "group", "role"),
        [
            (
                "IELTS::1 Listening::1 Learning::01 Part 1",
                "IELTS::1 Listening",
                "learn",
            ),
            ("IELTS::2 Reading::1 Learning", "IELTS::2 Reading", "learn"),
            ("IELTS::3 Writing::2 Exam::Practice tests", "IELTS::3 Writing", "mock"),
            ("IELTS::4 Speaking::2 Exam", "IELTS::4 Speaking", "mock"),
        ],
    )
    def test_its_stage_decks_are_learning_and_exam_under_each_skill(
        self, catalog, deck, group, role
    ):
        from omnia.plugins.samples.sample.shared_features.study_path.rules import Role

        layout = self._settings(catalog).layout()
        place = layout.place(deck)

        assert (place.group, place.role) == (group, Role(role))
        assert layout.is_track(group)
        assert layout.stage_names[Role.PRACTICE] == "" and layout.track_mock == ""

    def test_its_path_is_learn_then_mock_on_its_own_pane(self, catalog):
        from omnia.plugins.samples.sample.declarations import FeatureDeclarations
        from omnia.plugins.samples.sample.shared_features.study_path import (
            StudyPathFeature,
        )
        from omnia.plugins.samples.sample.shared_features.study_path.bundles import (
            StudyPaths,
        )
        from omnia.plugins.samples.sample.shared_features.study_path.rules import Role
        from tests.plugins.samples.library.library_fakes import FakeRepo

        samples = [catalog.get(i) for i in ("ielts", *_IELTS_ROLES)]
        record = {
            s.id: {
                "version": s.manifest.version,
                "note_type": s.note_type.name if s.note_type else "",
                "tools": {},
            }
            for s in samples
        }
        names = [s.note_type.name for s in samples[1:]]
        repo = FakeRepo({"sample_library": {"installed": record}})

        scope = FeatureDeclarations(catalog, repo, names).resolver(StudyPathFeature)
        paths = StudyPaths.of(scope.scope())
        ielts = paths.get("ielts")

        assert ielts.entries == {
            catalog.get(i).note_type.name: ("learn", roles)
            for i, roles in _IELTS_ROLES.items()
        }
        assert ielts.mock_waits_on is Role.LEARN
        assert ielts.pane == "sample:ielts"
        assert ielts.settings == self._settings(catalog)
        assert paths.default.entries == {}

    @pytest.mark.parametrize(
        ("language", "line"),
        [
            ("en", "Not affiliated with or endorsed by the IELTS partners."),
            ("vi", "Không liên kết với, cũng không được các đối tác IELTS chứng thực."),
        ],
    )
    def test_it_says_it_is_not_affiliated_and_its_first_step_sets_up_every_grader(
        self, catalog, language, line
    ):
        ielts = catalog.get("ielts")
        first_tab = _section(
            ielts.guide_in(language), _tabs(catalog, ielts, language)[0]
        )
        summary = ielts.manifest.summary

        assert line in (summary.vi if language == "vi" else str(summary))
        assert next(p for p in first_tab.split("\n\n")[1:] if p.strip()) == line
        first_step = first_tab.split("\n2. ", 1)[0]
        for grader in _GRADERS:
            assert f"**{grader}**" in first_step, grader


#: Each IELTS tab's sections, in order (ADR-130: the bundle guide's own shape): how to learn the
#: skill, its cards in Anki (a table and one step per card), then how they open, what to watch
#: and what to do when something looks wrong.
_IELTS_SECTIONS = {
    "en": (
        "### How to learn ",
        "### In Anki",
        "### How cards open",
        "### Watch out",
        "### When something looks wrong",
    ),
    "vi": (
        "### Cách học ",
        "### Trong Anki",
        "### Thẻ mở ra thế nào",
        "### Lưu ý",
        "### Khi có gì đó không đúng",
    ),
}
_STEP_NAME = re.compile(r"^\d+\. \*\*([^*]+)\*\*", re.M)


class TestTheIeltsGuideShape:
    """Each skill's tab: the method, then one step per card with its picture (ADR-130)."""

    @staticmethod
    def _tab(catalog, language: str, index: int) -> tuple[str, list[str]]:
        ielts = catalog.get("ielts")
        tab = _section(ielts.guide_in(language), _tabs(catalog, ielts, language)[index])
        headings = [line for line in tab.splitlines() if line.startswith("### ")]
        return tab, headings

    @staticmethod
    def _sub(tab: str, heading: str) -> str:
        """The ``###`` section ``heading`` opens, up to the next ``###``."""
        lines = tab.splitlines()
        start = lines.index(heading)
        end = next(
            (i for i in range(start + 1, len(lines)) if lines[i].startswith("### ")),
            len(lines),
        )
        return "\n".join(lines[start + 1 : end])

    @pytest.mark.parametrize("language", ["en", "vi"])
    @pytest.mark.parametrize("index", range(len(_IELTS_ROLES)))
    def test_each_tab_has_its_five_sections_in_order(self, catalog, language, index):
        _, headings = self._tab(catalog, language, index)

        assert len(headings) == len(_IELTS_SECTIONS[language])
        for heading, expected in zip(headings, _IELTS_SECTIONS[language], strict=True):
            assert heading.startswith(expected), heading

    @pytest.mark.parametrize("language", ["en", "vi"])
    @pytest.mark.parametrize("index", range(len(_IELTS_ROLES)))
    def test_one_step_per_card_each_with_one_picture(self, catalog, language, index):
        tab, headings = self._tab(catalog, language, index)
        cards = self._sub(tab, headings[1])
        member = catalog.get(list(_IELTS_ROLES)[index])
        steps = re.split(r"^(?=\d+\. \*\*)", cards, flags=re.M)[1:]
        names = [_STEP_NAME.match(step).group(1) for step in steps]

        # The first tab installs the bundle first; then one step per card, in card order.
        expected = [t.name for t in member.note_type.templates]
        installs = index == 0
        assert names[installs:] == expected
        for number, step in enumerate(steps):
            assert len(_IMAGE.findall(step)) == 1, step[:60]
            if not (installs and number == 0):
                # A card's worked example: what its front shows, then its back.
                assert step.count("\n   - ") == 2, step[:60]
        # The cards' table names every card the note type makes.
        table = [line for line in cards.splitlines() if line.startswith("| **")]
        assert [line.split("**")[1] for line in table] == expected

    @pytest.mark.parametrize("language", ["en", "vi"])
    @pytest.mark.parametrize("index", range(len(_IELTS_ROLES)))
    def test_the_last_sections_stay_short(self, catalog, language, index):
        tab, headings = self._tab(catalog, language, index)
        learn, watch_out, trouble = (self._sub(tab, headings[i]) for i in (0, 3, 4))

        # How to learn: the stages, each with its days.
        stages = re.findall(r"^- \*\*.*\d+–\d+", learn, re.M)
        assert 3 <= len(stages) <= 6, stages
        assert len(re.findall(r"^- ", watch_out, re.M)) <= 6
        rows = [line for line in trouble.splitlines() if line.startswith("|")]
        assert 3 <= len(rows) <= 12, len(rows)
