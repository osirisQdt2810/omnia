"""A rendered card front made safe and static for the settings page's preview (pure)."""

from __future__ import annotations

from omnia.plugins.reviewing.word_mastery.rendering import StaticFront

_PAGE = StaticFront("Type the answer")


class TestNothingRuns:
    def test_scripts_handlers_frames_and_javascript_links_are_taken_out(self):
        html = _PAGE.clean(
            "<div onclick='steal()' class=a>Hi</div><script>steal()</script>"
            '<img src=x onerror=steal()><a href="javascript:steal()">x</a>'
            "<iframe src='https://example.com'></iframe><script>unclosed"
        )

        assert html == '<div class=a>Hi</div><img src=x><a href="#steal()">x</a>'

    def test_the_document_refuses_scripts_and_keeps_the_cards_style(self):
        doc = _PAGE.document("<b>front</b>", ".card { color: red }</style><script>")

        assert "script-src 'none'" in doc
        assert ".card { color: red }<\\/style><script>" in doc
        assert "<body class='card'><b>front</b></body>" in doc


class TestWhatIsDrawn:
    def test_the_typing_box_is_a_disabled_box_with_the_label(self):
        doc = StaticFront("Type <it>").document("Q [[type:Word]]", "")

        assert "[[type:" not in doc
        assert (
            "<input id='typeans' type='text' disabled placeholder='Type &lt;it&gt;'>"
            in doc
        )

    def test_each_sound_is_a_play_mark_that_does_nothing(self):
        doc = _PAGE.document("[anki:play:q:0] and [sound:a.mp3]", "")

        assert "[anki:play" not in doc and "[sound:" not in doc
        assert doc.count("omnia-preview-play") == 3  # the sheet's rule, then two marks
