"""Tests for the settings page's small shared pieces: icons, switches and the (i) popover."""

from __future__ import annotations

from omnia.gui.shell.settings.page.markup import (
    icon_svg,
    render_tip,
    switch_html,
    tip_html,
)


class TestTipMarkup:
    """The popover's tiny markdown subset: headings, bullets, paragraphs — and nothing else."""

    def test_a_bold_only_line_is_a_heading(self):
        assert (
            render_tip("**What it is**") == '<div class="omnia-tip-h">What it is</div>'
        )

    def test_consecutive_bullets_become_one_list(self):
        html = render_tip("- one\n- two")
        assert html == '<ul class="omnia-tip-list"><li>one</li><li>two</li></ul>'

    def test_a_blank_line_splits_a_list_into_two(self):
        assert render_tip("- one\n\n- two").count("<ul") == 2

    def test_plain_lines_form_a_paragraph_with_line_breaks(self):
        assert render_tip("a\nb") == '<div class="omnia-tip-p">a<br>b</div>'

    def test_sections_render_in_order(self):
        html = render_tip("**What it is**\n- a thing\n\n**Example**\nA case.")
        assert html == (
            '<div class="omnia-tip-h">What it is</div>'
            '<ul class="omnia-tip-list"><li>a thing</li></ul>'
            '<div class="omnia-tip-h">Example</div>'
            '<div class="omnia-tip-p">A case.</div>'
        )

    def test_inline_bold_inside_a_bullet(self):
        assert "<li><b>Interval</b> — the gap</li>" in render_tip(
            "- **Interval** — the gap"
        )

    def test_markup_in_the_text_is_escaped_everywhere(self):
        html = render_tip(
            '**<script>x</script>**\n- <img src=x onerror=1>\n<b>raw</b> & "q"'
        )
        assert "<script>" not in html
        assert "<img" not in html
        assert "<b>raw</b>" not in html
        assert "&lt;script&gt;x&lt;/script&gt;" in html
        assert "&lt;img src=x onerror=1&gt;" in html
        assert "&lt;b&gt;raw&lt;/b&gt; &amp; &quot;q&quot;" in html

    def test_bold_markers_cannot_smuggle_a_tag(self):
        # The bold is applied to ESCAPED text, so its contents stay text.
        assert render_tip("- **<i>x</i>**") == (
            '<ul class="omnia-tip-list"><li><b>&lt;i&gt;x&lt;/i&gt;</b></li></ul>'
        )

    def test_a_dash_without_a_space_is_not_a_bullet(self):
        assert render_tip("-5 days") == '<div class="omnia-tip-p">-5 days</div>'


class TestThePopover:
    def test_none_without_a_tooltip_or_a_usage_line(self):
        assert tip_html("", "Desc") == ""

    def test_none_when_the_tooltip_only_repeats_the_description(self):
        assert tip_html("same text", "same text") == ""

    def test_it_carries_the_rendered_sections(self):
        tip = tip_html("**What it is**\n- a thing", "Desc")

        assert (
            '<div class="omnia-tip" role="tooltip"><div class="omnia-tip-body">'
            '<div class="omnia-tip-h">What it is</div>'
        ) in tip

    def test_the_usage_line_is_its_last_section(self):
        tip = tip_html("**What it is**\n- A thing.", "Desc", usage="Type it.")

        assert '<div class="omnia-tip-h">How to use</div>' in tip
        assert '<div class="omnia-tip-p">Type it.</div>' in tip
        assert tip.index("What it is") < tip.index("How to use")

    def test_a_usage_line_alone_still_gets_a_popover(self):
        assert 'class="omnia-info"' in tip_html("", "Desc", usage="Do it.")

    def test_the_usage_line_is_escaped(self):
        tip = tip_html("", "Desc", usage="<script>x()</script> & go")

        assert "<script>x()</script>" not in tip
        assert "&lt;script&gt;x()&lt;/script&gt; &amp; go" in tip

    def test_it_holds_no_button_and_no_native_tooltip(self):
        # The guide is the pane's own Guide button now; a popover is text only.
        tip = tip_html("**What it is**\n- x", "Desc", usage="u")

        assert "<button" not in tip
        assert 'title="' not in tip


class TestTheSwitch:
    def test_it_names_its_feature_and_carries_its_id(self):
        html = switch_html("auto_flip", on=True, label="Auto Flip")

        assert '<input type="checkbox" role="switch" data-id="auto_flip" ' in html
        assert 'aria-label="Auto Flip" checked>' in html

    def test_off_is_unchecked(self):
        assert " checked" not in switch_html("a", on=False, label="A")

    def test_the_master_switch_is_the_large_one(self):
        assert 'class="omnia-switch omnia-switch-lg"' in switch_html(
            "a", on=False, label="A", large=True
        )

    def test_what_it_is_given_is_escaped(self):
        html = switch_html('x"><b>', on=False, label="<i>")

        assert '"><b>' not in html and "<i>" not in html


class TestIcons:
    def test_an_icon_is_hidden_from_assistive_tech_and_escaped(self):
        svg = icon_svg('M0 0" onload="x')

        assert 'aria-hidden="true"' in svg
        assert 'onload="x' not in svg
