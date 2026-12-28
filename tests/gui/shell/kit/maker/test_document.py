"""The page of a look: the frame's parts, the look's own after them."""

from __future__ import annotations

from tests.gui import aqt_stubs  # noqa: F401  (installs the stubs)

from omnia.gui.shell.kit.maker import (  # isort: skip
    MakerLook,
    as_data_url,
    maker_html,
)


class TestMakerHtml:
    def test_a_looks_sheet_and_script_come_after_the_shared_ones(self):
        page = maker_html(
            MakerLook("den", ".own{}", "const own = 1;", "#000", dark=True)
        )

        assert '<body class="omnia-dark mk den">' in page
        assert page.index("--mk-ground") < page.index(".own{}")
        assert (
            page.index("function omniaSend")
            < page.index("class OmniaMaker")
            < page.index("const own = 1;")
        )

    def test_a_light_look_is_light_whatever_anki_is(self):
        assert "omnia-light mk day" in maker_html(MakerLook("day", "", "", "#fff"))


class TestAsDataUrl:
    def test_bytes_become_an_address_and_none_stay_none(self):
        assert as_data_url(b"abc", "image/jpeg") == "data:image/jpeg;base64,YWJj"
        assert as_data_url(b"", "image/jpeg") == ""
