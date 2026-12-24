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

    def test_html_in_an_answer_is_words_and_a_cloze_is_never_made(self):
        out = FieldHtml.of("<script>x</script> {{c1::y}}")

        assert "<script" not in out and "{{" not in out
        assert "&lt;script&gt;" in out
