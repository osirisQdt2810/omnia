"""The guides' Markdown, drawn as HTML for the settings page: the subset the guides use."""

from __future__ import annotations

from omnia.gui.shell.guides.markdown import GuideMarkdown


def _html(text: str, image=None) -> str:
    return GuideMarkdown(image).html(text) if image else GuideMarkdown().html(text)


class TestBlocks:
    def test_headings_and_paragraphs(self):
        assert _html("### Sub\n\nOne line\nand its next.\n\nTwo.") == (
            '<h3 data-anchor="sub">Sub</h3><p>One line and its next.</p><p>Two.</p>'
        )

    def test_a_heading_carries_its_anchor_as_github_spells_it(self):
        assert _html("### Ease / grade **buttons**") == (
            '<h3 data-anchor="ease--grade-buttons">Ease / grade '
            "<strong>buttons</strong></h3>"
        )
        assert _html("### Ô gõ").startswith('<h3 data-anchor="ô-gõ">')

    def test_a_bullet_list_with_a_nested_list(self):
        html = _html("- One\n  - Inner\n- Two")

        assert html == "<ul><li>One<ul><li>Inner</li></ul></li><li>Two</li></ul>"

    def test_a_numbered_list_with_continuation_and_bullets_under_an_item(self):
        html = _html("1. Start\n   still the first\n   - a detail\n2. Next")

        assert html == (
            "<ol><li>Start still the first<ul><li>a detail</li></ul></li>"
            "<li>Next</li></ol>"
        )

    def test_a_numbered_list_keeps_where_it_starts(self):
        assert _html("3. Third").startswith('<ol start="3">')

    def test_a_quote_holds_its_own_blocks(self):
        html = _html("> **Note**\n>\n> - a\n> - b")

        assert html == (
            "<blockquote><p><strong>Note</strong></p><ul><li>a</li><li>b</li></ul>"
            "</blockquote>"
        )

    def test_a_table(self):
        html = _html("| A | B |\n|---|---|\n| `x|y` | **b** |")

        assert html == (
            "<table><thead><tr><th>A</th><th>B</th></tr></thead>"
            "<tbody><tr><td><code>x|y</code></td><td><strong>b</strong></td></tr></tbody>"
            "</table>"
        )

    def test_fenced_code_is_shown_as_it_is(self):
        html = _html("```\n## not a heading\n<script>x()</script>\n```")

        assert html == (
            "<pre><code>## not a heading\n&lt;script&gt;x()&lt;/script&gt;</code></pre>"
        )


class TestInline:
    def test_bold_italic_and_code(self):
        html = _html("**Bold**, *it* and _also_, `Ctrl+J`, read_file_now")

        assert html == (
            "<p><strong>Bold</strong>, <em>it</em> and <em>also</em>, "
            "<code>Ctrl+J</code>, read_file_now</p>"
        )

    def test_raw_html_is_text_never_markup(self):
        html = _html('<img src=x onerror=alert(1)> & "quotes"')

        assert "<img" not in html
        assert "&lt;img src=x onerror=alert(1)&gt; &amp; &quot;quotes&quot;" in html

    def test_a_hidden_note_is_not_drawn(self):
        # A default names its setting for a later reader; today the learner sees only words.
        html = _html(
            "| Card | When |\n|---|---|\n"
            "| x | **Pass mark** (70% by default)<!-- setting: typed_accuracy.threshold --> |"
        )

        assert "setting:" not in html and "&lt;!--" not in html
        assert "<strong>Pass mark</strong> (70% by default)</td>" in html

    def test_a_hidden_note_alone_draws_no_empty_paragraph(self):
        html = _html("Before.\n\n<!-- setting: typed_accuracy.threshold -->\n\nAfter.")

        assert html == "<p>Before.</p><p>After.</p>"

    def test_a_hidden_note_in_code_is_shown_as_code(self):
        html = _html("Write `<!-- note -->` to hide a note.")

        assert "<code>&lt;!-- note --&gt;</code>" in html

    def test_a_link_points_nowhere_the_page_would_follow_by_itself(self):
        html = _html("See [Settings](../ai-settings/README.md).")

        assert html == (
            '<p>See <a href="#" class="omnia-guide-link" '
            'data-href="../ai-settings/README.md">Settings</a>.</p>'
        )

    def test_an_italic_line_with_code_in_it_is_italic(self):
        drawn = GuideMarkdown().inline("*Now: 85 % · Stored as `k = 0.85`*")

        assert drawn == "<em>Now: 85 % · Stored as <code>k = 0.85</code></em>"

    def test_a_bold_link_is_bold_with_no_asterisks_left(self):
        drawn = GuideMarkdown().inline("**[Core](term:core_card)**: tests _it_")

        assert drawn == (
            '<strong><a href="#" class="omnia-guide-link" data-href="term:core_card">'
            "Core</a></strong>: tests <em>it</em>"
        )

    def test_an_image_is_drawn_from_what_its_source_resolves_to(self):
        html = _html(
            "![A pane](images/x.png)",
            image=lambda src: (
                "data:image/png;base64,AAA" if src == "images/x.png" else None
            ),
        )

        assert html == '<p><img src="data:image/png;base64,AAA" alt="A pane"></p>'

    def test_an_image_that_cannot_be_shown_leaves_its_words(self):
        html = _html("![The pane](images/missing.png)")

        assert html == '<p><span class="omnia-guide-noimage">The pane</span></p>'
