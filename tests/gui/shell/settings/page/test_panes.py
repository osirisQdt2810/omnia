"""Tests for the panes: a feature's (header, master switch, where its settings are), and a
category's settings (its tabs, or the page it holds in a frame)."""

from __future__ import annotations

import dataclasses
import re

from omnia.core.language import i18n
from omnia.gui.shell.settings.page import Panes, SampleAction, category_models
from tests.gui.shell.settings.page.fixtures import (
    feature,
    sample,
    sample_feature,
    section_tab,
)


def _panes(*features, shown: str = "") -> str:
    return Panes(category_models([("Reviewing", list(features))])).html(shown=shown)


def _settings_panes(*tabs, shown: str = "") -> str:
    groups = [("Grading", [feature("t")]), ("AI", [feature("s")])]
    return Panes(category_models(groups, settings_tabs={"Grading": list(tabs)})).html(
        shown=shown
    )


def _pane(html: str, plugin_id: str) -> str:
    """One pane's markup: up to the next pane (a settings pane holds sections of its own)."""
    start = html.index(f'data-pane="{plugin_id}"')
    start = html.rindex("<section", 0, start)
    end = html.find('<section class="omnia-pane', start + 1)
    return html[start : end if end >= 0 else len(html)]


class TestThePanes:
    def test_one_pane_per_feature_all_hidden_but_the_one_shown(self):
        html = _panes(feature("a"), feature("b"), shown="b")

        # A pane per feature, and Sync's and the Assistant's (the whole add-on's).
        assert html.count('<section class="omnia-pane') == 4
        assert 'data-pane="omnia:sync"' in html
        assert 'data-pane="omnia:assistant"' in html
        assert _pane(html, "a").split(">", 1)[0].endswith(" hidden")
        assert not _pane(html, "b").split(">", 1)[0].endswith(" hidden")

    def test_the_header_names_the_feature_its_category_and_what_it_does(self):
        pane = _pane(_panes(feature("auto_flip", name="Auto Flip")), "auto_flip")

        assert '<div class="omnia-crumb">Reviewing</div>' in pane
        assert (
            '<h1 class="omnia-pane-title" id="omnia-pane-title-auto_flip" tabindex="-1">'
            "Auto Flip</h1>"
        ) in pane
        assert '<p class="omnia-pane-desc">Desc</p>' in pane
        assert 'data-hue="indigo"' in pane

    def test_the_master_switch_says_its_state_in_a_word(self):
        on = _pane(_panes(feature("a", enabled=True, active=True)), "a")
        off = _pane(_panes(feature("a")), "a")

        assert '<span class="omnia-master-state">On</span>' in on
        assert 'class="omnia-switch omnia-switch-lg"' in on
        assert 'data-id="a" aria-label="Name" checked>' in on
        assert '<span class="omnia-master-state">Off</span>' in off

    def test_a_pane_that_is_off_offers_to_turn_it_on(self):
        pane = _pane(_panes(feature("a", name="Speed")), "a")

        assert pane.startswith('<section class="omnia-pane omnia-off"')
        assert (
            "Speed is off. You can still set it up; nothing runs until it is on."
            in pane
        )
        assert 'class="omnia-btn omnia-turn-on" data-id="a">Turn on</button>' in pane

    def test_a_failed_enable_is_said_with_what_to_do(self):
        pane = _pane(_panes(feature("a", name="Speed", enabled=True)), "a")

        assert pane.startswith('<section class="omnia-pane omnia-failed"')
        assert "Speed could not be turned on. See the Omnia log." in pane
        assert 'role="alert"' in pane

    def test_guide_only_when_the_guide_ships(self):
        with_guide = _pane(_panes(feature("a", has_guide=True)), "a")
        without = _pane(_panes(feature("a")), "a")

        assert 'class="omnia-guide" data-id="a" aria-pressed="false">' in with_guide
        assert ">Guide</button>" in with_guide
        assert "omnia-guide" not in without

    def test_declared_settings_get_a_form_saved_as_it_changes(self):
        pane = _pane(_panes(feature("a", configurable=True)), "a")

        assert '<div class="omnia-config-fields" data-fields="a"></div>' in pane
        # No Save or Cancel: a change applies at once; a refused one is said here.
        assert "omnia-config-save" not in pane and "omnia-config-cancel" not in pane
        assert (
            'class="omnia-callout omnia-callout-error omnia-pane-refused" role="alert" hidden'
            in pane
        )

    def test_a_window_of_its_own_gets_the_button_that_opens_it(self):
        pane = _pane(
            _panes(feature("a", name="Smart Notes", configurable=True, custom=True)),
            "a",
        )

        assert (
            'class="omnia-btn omnia-configure" data-id="a">Open Smart Notes…</button>'
            in pane
        )
        assert "omnia-config-fields" not in pane

    def test_a_page_of_its_own_is_drawn_in_its_pane(self):
        pane = _pane(
            _panes(
                feature("cultivation", name="Cultivation", custom=True, embedded=True)
            ),
            "cultivation",
        )

        assert pane.startswith(
            '<section class="omnia-pane omnia-off" data-pane="cultivation" '
            'data-kind="embedded"'
        )
        assert (
            '<iframe class="omnia-embed-frame" data-embed="cultivation" '
            'aria-label="Cultivation"></iframe>'
        ) in pane
        assert "omnia-configure" not in pane

    def test_a_page_of_its_own_has_the_callout_a_refused_change_is_said_in(self):
        pane = _pane(
            _panes(
                feature(
                    "memory_stage", name="Memory Stages", custom=True, embedded=True
                )
            ),
            "memory_stage",
        )

        callout = pane.index("omnia-pane-refused")
        assert callout < pane.index('<iframe class="omnia-embed-frame"')
        assert 'role="alert" hidden>' in pane[callout:]

    def test_nothing_to_set_is_said(self):
        pane = _pane(_panes(feature("a")), "a")

        assert "This feature has no options." in pane
        assert "omnia-config-fields" not in pane

    def test_the_popover_sits_beside_the_name(self):
        pane = _pane(_panes(feature("a", tooltip="**What it is**\n- A thing.")), "a")

        assert pane.index("</h1>") < pane.index('class="omnia-info"')
        assert pane.index('class="omnia-info"') < pane.index("omnia-pane-actions")

    def test_no_native_tooltip_and_no_button_inside_a_button(self):
        html = _panes(feature("a", has_guide=True, tooltip="**W**\n- x", usage="u"))

        assert 'title="' not in html
        for button in re.findall(r"<button.*?</button>", html, re.S):
            assert "<button" not in button[len("<button") :]

    def test_it_reads_vietnamese_in_vietnamese(self):
        i18n.set_language("vi")
        pane = _pane(_panes(feature("a", name="Speed", has_guide=True)), "a")

        assert "Speed đang tắt." in pane
        assert ">Hướng dẫn</button>" in pane
        assert '<span class="omnia-master-state">Tắt</span>' in pane

    def test_text_is_escaped(self):
        html = _panes(feature("a", name="<b>x</b>", description="a & b"))

        assert "<b>x</b>" not in html
        assert "&lt;b&gt;x&lt;/b&gt; is off." in html
        assert "a &amp; b" in html


class TestTheSettingsPanes:
    """A category's settings are a pane of their own, with no switch (decision items 8, 10)."""

    def test_each_category_with_settings_has_one_hidden_but_the_one_shown(self):
        html = _settings_panes(section_tab("a"), shown="settings:AI")

        assert _pane(html, "settings:Grading").split(">", 1)[0].endswith(" hidden")
        assert not _pane(html, "settings:AI").split(">", 1)[0].endswith(" hidden")

    def test_the_header_names_it_after_its_category_with_no_switch(self):
        pane = _pane(_settings_panes(section_tab("a")), "settings:Grading")

        assert '<div class="omnia-crumb">Grading</div>' in pane
        assert ">Grading settings</h1>" in pane
        assert 'data-hue="slate"' in pane
        assert 'role="switch"' not in pane and "omnia-master" not in pane

    def test_settings_sections_are_tabs_each_with_an_empty_form(self):
        pane = _pane(
            _settings_panes(
                section_tab("a", name="Alpha"), section_tab("b", name="Beta")
            ),
            "settings:Grading",
        )

        assert 'data-kind="sections"' in pane
        assert re.findall(r'role="tab" id="omnia-tab-(\w+)"', pane) == ["a", "b"]
        assert 'aria-controls="omnia-panel-a" aria-selected="true"' in pane
        assert 'aria-controls="omnia-panel-b" aria-selected="false"' in pane
        assert '<div class="omnia-config-fields" data-fields="a"></div>' in pane
        # The first tab is on screen; the others wait.
        assert not re.search(r'id="omnia-panel-a"[^>]* hidden>', pane)
        assert re.search(r'id="omnia-panel-b"[^>]* hidden>', pane)
        assert 'class="omnia-callout omnia-callout-error omnia-pane-refused"' in pane

    def test_a_tab_offers_its_guide_only_when_it_ships(self):
        pane = _pane(
            _settings_panes(section_tab("a", has_guide=True), section_tab("b")),
            "settings:Grading",
        )

        assert pane.count('class="omnia-guide"') == 1
        assert 'class="omnia-guide" data-id="a">' in pane

    def test_the_ai_settings_are_a_page_drawn_in_a_frame(self):
        pane = _pane(_settings_panes(), "settings:AI")

        assert 'data-kind="embedded"' in pane
        assert ">AI settings</h1>" in pane
        assert (
            '<iframe class="omnia-embed-frame" data-embed="settings:AI" '
            'aria-label="AI settings"></iframe>'
        ) in pane
        assert "omnia-tab-panel" not in pane

    def test_the_ai_settings_offer_their_guide_in_the_header(self):
        """Their guide ships (ai-settings) and the pane had no way to it."""
        head = _pane(_settings_panes(), "settings:AI").split("</header>", 1)[0]

        assert 'class="omnia-guide" data-id="settings:AI" aria-pressed="false">' in head

    def test_a_category_of_sections_has_no_header_guide(self):
        head = _pane(_settings_panes(section_tab("a")), "settings:Grading").split(
            "</header>", 1
        )[0]

        assert "omnia-guide" not in head

    def test_no_native_tooltip_and_it_reads_vietnamese(self):
        i18n.set_language("vi")
        html = _settings_panes(section_tab("a", has_guide=True))

        assert 'title="' not in html
        assert ">Cài đặt: Chấm điểm</h1>" in html


class TestTheSamplePanes:
    def _html(self, shown: str = "") -> str:
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[
                sample("vocab", title="AnkiVocabulary"),
                sample("quiz", has_guide=False),
            ],
        )
        return Panes(categories).html(shown=shown)

    def test_one_hidden_pane_per_sample_but_the_one_shown(self):
        html = self._html(shown="sample:vocab")

        assert 'data-kind="sample"' in _pane(html, "sample:vocab")
        assert not _pane(html, "sample:vocab").split(">", 1)[0].endswith(" hidden")
        assert _pane(html, "sample:quiz").split(">", 1)[0].endswith(" hidden")

    def test_its_header_has_its_guide_and_summary_and_no_switch(self):
        pane = _pane(self._html(), "sample:vocab")

        assert ">AnkiVocabulary</h1>" in pane and ">Samples &amp; study<" in pane
        assert 'class="omnia-guide" data-id="sample:vocab" aria-pressed="false"' in pane
        assert '<div class="omnia-pane-desc">Summary.</div>' in pane
        assert 'role="switch"' not in pane

    def test_two_lines_stand_under_its_title_and_the_rest_behind_more(self):
        import dataclasses

        both = dataclasses.replace(sample("vocab", title="Vocab"), intro="In short.")
        categories = category_models([], order=("Samples & study",), samples=[both])
        pane = _pane(Panes(categories).html(shown=""), "sample:vocab")

        assert '<div class="omnia-pane-desc">In short. <button' in pane
        assert 'aria-expanded="false" aria-controls="omnia-more-sample:vocab"' in pane
        assert 'id="omnia-more-sample:vocab" hidden>Summary.</p>' in pane

    def test_its_body_is_drawn_when_it_opens_with_room_for_a_refusal(self):
        pane = _pane(self._html(), "sample:vocab")

        assert '<div class="omnia-sample" data-sample="vocab"></div>' in pane
        assert "omnia-pane-refused" in pane

    def test_where_it_stands_comes_before_a_page_its_feature_draws(self):
        import dataclasses

        framed = dataclasses.replace(sample("prep", title="Prep"), framed=True)
        categories = category_models([], order=("Samples & study",), samples=[framed])
        pane = _pane(Panes(categories).html(shown=""), "sample:prep")

        top = pane.index('<div class="omnia-sample-top"></div>')
        assert top < pane.index("<iframe") < pane.index('class="omnia-sample"')

    def test_a_bundles_member_says_it_is_inside_its_bundle(self):
        member = dataclasses.replace(sample("member"), part_of="Prep <1>")
        categories = category_models(
            [], order=("Samples & study",), samples=[member, sample("vocab")]
        )
        html = Panes(categories).html()

        crumb = '<div class="omnia-crumb">Samples &amp; study'
        assert crumb + " › Prep &lt;1&gt;</div>" in _pane(html, "sample:member")
        assert crumb + "</div>" in _pane(html, "sample:vocab")

    def test_a_sample_without_a_guide_offers_none(self):
        assert "omnia-guide" not in _pane(self._html(), "sample:quiz")


class TestTheSamplesCategorysPanes:
    """Samples (a row per sample) and the Features pane (a tab per sample feature)."""

    def _html(self, shown: str = "", features=True) -> str:
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[
                sample(
                    "vocab",
                    title="AnkiVocabulary",
                    action=SampleAction(op="install", label="Install"),
                ),
                sample("quiz", title="Learning Quiz", status="Installed", tone="green"),
                sample("draft", title="Draft", hidden=True),
            ],
            sample_features=[sample_feature()] if features else [],
        )
        return Panes(categories).html(shown=shown)

    def test_samples_and_the_panes_of_the_add_on_offer_their_guides(self):
        html = self._html()

        for pane in ("samples:library", "omnia:sync"):
            head = _pane(html, pane).split("</header>", 1)[0]
            assert f'class="omnia-guide" data-id="{pane}"' in head, pane
        # The Assistant's page has its own Guide; the Features pane's tabs have theirs.
        for pane in ("omnia:assistant", "samples:features"):
            assert "omnia-guide" not in _pane(html, pane).split("</header>", 1)[0]

    def test_a_samples_summary_reads_vietnamese_in_vietnamese(self):
        """The list and the sample's own pane read it in English whatever the language."""
        from omnia.core.language.i18n import Text

        i18n.set_language("vi")
        summary = Text("A note type.", "Một note type.")
        html = Panes(
            category_models(
                [], order=("Samples & study",), samples=[sample("v", summary=summary)]
            )
        ).html()

        assert html.count("Một note type.") == 2  # its row, and its pane's header
        assert "A note type." not in html

    def test_samples_lists_each_listed_sample_as_a_row(self):
        pane = _pane(self._html(shown="samples:library"), "samples:library")

        assert 'data-kind="samples"' in pane
        assert not pane.split(">", 1)[0].endswith(" hidden")
        assert ">Samples</h1>" in pane and ">Samples &amp; study<" in pane
        rows = re.findall(
            r'class="omnia-frow omnia-frow-sample" data-sample="(\w+)"', pane
        )
        assert rows == ["vocab", "quiz"]  # the one being prepared is search's
        assert 'data-pane="sample:vocab"' in pane

    def test_a_row_says_its_summary_and_status(self):
        pane = _pane(self._html(), "samples:library")
        quiz = pane[pane.index('data-sample="quiz"') :]

        assert (
            '<span class="omnia-frow-line omnia-frow-summary">Summary.</span>' in quiz
        )
        assert '<span class="omnia-tone-dot" data-hue="green"' in quiz
        assert '<span class="omnia-frow-status-text">Installed</span>' in quiz

    def test_a_row_carries_the_button_its_status_points_at(self):
        pane = _pane(self._html(), "samples:library")
        vocab = pane[
            pane.index('data-sample="vocab"') : pane.index('data-sample="quiz"')
        ]

        assert (
            '<button type="button" class="omnia-btn omnia-frow-action" '
            'data-sample-id="vocab" data-op="install">Install</button>'
        ) in vocab
        quiz = pane[pane.index('data-sample="quiz"') :]
        # Drawn hidden, so a later status can show it.
        assert 'data-sample-id="quiz" data-op="" hidden></button>' in quiz

    def test_a_row_with_an_update_says_its_newest_change(self):
        categories = category_models(
            [],
            order=("Samples & study",),
            samples=[
                sample("vocab", news="New in 1.1.2: a <short> pause."),
                sample("quiz"),
            ],
        )
        pane = _pane(Panes(categories).html(), "samples:library")
        vocab = pane[
            pane.index('data-sample="vocab"') : pane.index('data-sample="quiz"')
        ]
        quiz = pane[pane.index('data-sample="quiz"') :]

        assert (
            '<span class="omnia-frow-line omnia-frow-news" '
            'title="New in 1.1.2: a &lt;short&gt; pause.">'
            "New in 1.1.2: a &lt;short&gt; pause.</span>"
        ) in vocab
        # Drawn hidden, so a later status can show it.
        assert (
            '<span class="omnia-frow-line omnia-frow-news" title="" hidden></span>'
            in quiz
        )

    def test_the_features_pane_is_a_tab_per_sample_feature(self):
        pane = _pane(self._html(shown="samples:features"), "samples:features")

        assert 'data-kind="sample-features"' in pane
        assert ">Note type features</h1>" in pane
        assert 'id="omnia-tab-thread_view" data-tab="thread_view"' in pane
        assert (
            '<div class="omnia-config-fields" data-fields="thread_view"></div>' in pane
        )
        assert 'class="omnia-guide" data-id="thread_view"' in pane
        assert "omnia-pane-refused" in pane

    def test_no_features_pane_without_a_sample_feature(self):
        assert 'data-pane="samples:features"' not in self._html(features=False)

    def test_no_button_inside_a_button_and_it_reads_vietnamese(self):
        i18n.set_language("vi")
        html = self._html()

        for item in re.findall(r"<button.*?</button>", html, re.S):
            assert "<button" not in item[len("<button") :]
        assert ">Mẫu</h1>" in html and ">Tính năng của note type</h1>" in html


class TestTheAiFeaturesPane:
    """The AI Features pane: a tab per page with no switch (Clippers), its page in a frame."""

    def _html(self, shown: str = "") -> str:
        from omnia.gui.shell.settings.categories import category_order

        groups = [("AI", [feature("smart_notes", group="AI")])]
        return Panes(category_models(groups, order=category_order())).html(shown=shown)

    def test_it_is_a_framed_pane_with_a_clippers_tab(self):
        pane = _pane(self._html(), "ai:features")

        assert 'data-kind="embedded"' in pane
        assert re.search(r'class="omnia-tab"[^>]*data-tab="clippers"', pane)
        assert ">Clippers</button>" in pane
        assert '<iframe class="omnia-embed-frame" data-embed="ai:features"' in pane
        # Its Guide is the Clippers guide; it has no switch of its own.
        assert 'class="omnia-guide" data-id="ai:features"' in pane
        assert "omnia-switch" not in pane

    def test_it_reads_in_vietnamese(self):
        i18n.set_language("vi")

        pane = _pane(self._html(), "ai:features")

        assert "Tính năng AI" in pane and ">Clipper</button>" in pane


class TestTheNoteTypesButton:
    """The header's Note types button (ADR-090): only for a feature that offers it."""

    @staticmethod
    def _head(model) -> str:
        pane = _pane(_panes(model), model.id)
        return pane[: pane.index("</header>")]

    def test_a_feature_without_note_type_settings_has_none(self):
        assert "omnia-nt-button" not in self._head(feature("a", configurable=True))

    def test_a_count_draws_the_button_and_its_badge(self):
        model = dataclasses.replace(
            feature("a", configurable=True, has_guide=True), note_type_count=2
        )
        head = self._head(model)

        assert 'class="omnia-nt-button" data-id="a" aria-haspopup="dialog"' in head
        assert '<span class="omnia-nt-badge">2</span>' in head
        # After Guide, before the master switch.
        assert head.index("omnia-guide") < head.index("omnia-nt-button")
        assert head.index("omnia-nt-button") < head.index("omnia-master")

    def test_the_badge_is_hidden_at_zero(self):
        model = dataclasses.replace(feature("a", configurable=True), note_type_count=0)
        assert '<span class="omnia-nt-badge" hidden>0</span>' in self._head(model)

    def test_no_count_draws_no_button(self):
        # A feature with nothing per note type, or with a page of its own listing its note
        # types (Memory Stages: NoteTypeListing.badge is None for it).
        head = self._head(feature("a", embedded=True))

        assert "omnia-nt-button" not in head

    def test_the_body_holds_a_hidden_banner_and_form_for_note_type_mode(self):
        model = dataclasses.replace(feature("a", configurable=True), note_type_count=1)
        pane = _pane(_panes(model), "a")

        assert (
            '<div class="omnia-nt-banner" data-nt-banner="a" role="region" hidden>'
            in pane
        )
        assert 'data-nt-fields="a" hidden></div>' in pane

    def test_the_banner_copies_nothing_and_holds_a_hidden_off_note(self):
        model = dataclasses.replace(feature("a", configurable=True), note_type_count=1)
        pane = _pane(_panes(model), "a")

        # Copy to sits on each row of the popover now.
        assert "omnia-nt-copy" not in pane
        assert (
            '<span class="omnia-nt-off" hidden>Off here: its settings are kept, '
            "the feature does not run on these cards.</span>" in pane
        )

    def test_the_banner_has_no_save_or_discard(self):
        # A note type's page saves as it changes (06-note-types).
        model = dataclasses.replace(feature("a", configurable=True), note_type_count=1)
        pane = _pane(_panes(model), "a")

        assert "omnia-nt-save" not in pane and "omnia-nt-discard" not in pane
        assert "omnia-nt-start-edit" in pane and "omnia-nt-back" in pane

    def test_a_feature_without_note_type_settings_has_no_banner(self):
        assert "omnia-nt-banner" not in _pane(
            _panes(feature("a", configurable=True)), "a"
        )
