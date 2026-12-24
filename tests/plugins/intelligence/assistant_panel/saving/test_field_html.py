"""An answer as a field holds it: plain structure, no source numbers, nothing that acts."""

from __future__ import annotations

from omnia.plugins.intelligence.assistant_panel.saving import FieldHtml


class TestFieldHtml:
    def test_lists_tables_and_emphasis_are_kept_bare(self):
        out = FieldHtml.of("- **tough**: *hard*\n\n| a | b |\n|---|---|\n| 1 | 2 |")

        assert out.startswith("<ul><li><strong>tough</strong>: <em>hard</em></li></ul>")
        assert "<table><thead><tr><th>a</th>" in out and "class=" not in out

    def test_source_numbers_links_and_headings_become_words(self):
        out = FieldHtml.of("# Nuance\n\nSee [this](https://x.example). [S1]")

        assert out == "<p><strong>Nuance</strong></p><p>See this.</p>"
        assert FieldHtml.of("daring (dám) [S1].") == "<p>daring (dám).</p>"
        assert FieldHtml.of("daring\u202f[S1]\u00a0.") == "<p>daring.</p>"

    def test_html_in_an_answer_is_words_and_a_cloze_is_never_made(self):
        out = FieldHtml.of("<script>x</script> {{c1::y}}")

        assert "<script" not in out and "{{" not in out
        assert "&lt;script&gt;" in out

    def test_only_this_answers_own_markers_go(self):
        text = "The sound [C], said [U]. [S1][C]"

        assert FieldHtml.of(text, {"S1"}) == "<p>The sound [C], said [U].[C]</p>"
        assert FieldHtml.of("Due soon. [C]", {"C"}) == "<p>Due soon.</p>"

    def test_a_formula_stays_as_written(self):
        out = FieldHtml.of(r"So \(a*b*c < d_1\) and **then** \[x_{1}^{[C]} * y_{{2}}\]")

        assert r"\(a*b*c &lt; d_1\)" in out and "<strong>then</strong>" in out
        assert r"\[x_{1}^{[C]} * y_&#123;&#123;2}}\]" in out
