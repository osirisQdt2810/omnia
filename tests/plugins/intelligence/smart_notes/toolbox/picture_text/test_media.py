"""``FieldPictures``: which files a field's ``<img>`` tags may open, and why one is refused."""

from __future__ import annotations

import pytest

from omnia.plugins.intelligence.smart_notes.engine.tools import ToolError
from omnia.plugins.intelligence.smart_notes.toolbox.picture_text import FieldPictures

PNG = b"\x89PNG\r\n\x1a\n"
JPEG = b"\xff\xd8\xff\xe0"


@pytest.fixture
def media(tmp_path):
    """A media folder with a secret picture beside it that must never be read."""
    folder = tmp_path / "collection.media"
    folder.mkdir()
    (tmp_path / "outside.png").write_bytes(PNG + b"outside")
    return folder


def _read(media, value: str) -> list[bytes]:
    return FieldPictures(str(media)).read("Picture", value)


def _refusal(media, value: str):
    with pytest.raises(ToolError) as caught:
        _read(media, value)
    message = caught.value.args[0]
    assert message.vi != str(message)  # said in both languages
    return str(message)


class TestThePicturesRead:
    def test_every_picture_in_order(self, media):
        (media / "b.png").write_bytes(PNG + b"1")
        (media / "a.jpg").write_bytes(JPEG + b"2")

        assert _read(media, "<div><img src=\"b.png\"></div>x<IMG SRC='a.jpg'/>") == [
            PNG + b"1",
            JPEG + b"2",
        ]

    @pytest.mark.parametrize(
        ("name", "source"),
        [
            ("fish & chips.png", "fish &amp; chips.png"),
            ("my menu.png", "my%20menu.png"),
            ("100%25.png", "100%25.png"),  # the name as it is comes first
            ("thực đơn.png", "thực đơn.png"),
        ],
    )
    def test_a_name_is_found_as_anki_or_a_paste_wrote_it(self, media, name, source):
        (media / name).write_bytes(PNG)

        assert _read(media, f'<img class="x" src="{source}">') == [PNG]

    def test_the_bytes_decide_the_format_not_the_extension(self, media):
        (media / "photo.webp").write_bytes(JPEG)

        assert _read(media, '<img src="photo.webp">') == [JPEG]


class TestWhatIsRefused:
    @pytest.mark.parametrize("value", ["", "just words", '<img alt="x">', "<b>hi</b>"])
    def test_a_field_with_no_picture(self, media, value):
        assert _refusal(media, value) == "there is no picture in Picture"

    @pytest.mark.parametrize(
        "source",
        [
            "https://example.com/a.png",
            "HTTP://example.com/a.png",
            "//example.com/a.png",
        ],
    )
    def test_a_picture_on_the_web(self, media, source):
        assert "link to the web" in _refusal(media, f'<img src="{source}">')

    @pytest.mark.parametrize(
        "source",
        [
            "../outside.png",
            "..%2Foutside.png",
            "..\\outside.png",
            "/etc/hosts",
            "C:\\a.png",
            "file:///etc/hosts",
            "data:image/png;base64,AAAA",
            "a%00.png",
        ],
    )
    def test_a_source_that_is_not_a_bare_media_name(self, media, source):
        # A source with a NUL or an encoded slash is still a plain name as written: missing.
        reason = _refusal(media, f'<img src="{source}">')

        assert "media folder" in reason

    def test_a_link_that_leads_out_of_the_media_folder(self, media):
        try:
            (media / "link.png").symlink_to(media.parent / "outside.png")
        except OSError:
            pytest.skip("this computer does not allow links")

        assert "link.png is not in" in _refusal(media, '<img src="link.png">')

    def test_a_missing_file_and_a_folder(self, media):
        (media / "folder.png").mkdir()

        assert _refusal(media, '<img src="gone.png">').startswith("gone.png is not in")
        assert "folder.png is not in" in _refusal(media, '<img src="folder.png">')

    @pytest.mark.parametrize("data", [b"", b"GIF89a", b"RIFF\0\0\0\0WEBP", b"<svg/>"])
    def test_an_unsupported_format(self, media, data):
        (media / "a.png").write_bytes(data)

        assert "not a PNG or JPEG" in _refusal(media, '<img src="a.png">')

    def test_one_bad_picture_among_good_ones(self, media):
        (media / "a.png").write_bytes(PNG)

        assert "gone.png" in _refusal(media, '<img src="a.png"><img src="gone.png">')

    def test_no_media_folder(self):
        with pytest.raises(ToolError, match="media folder cannot be reached"):
            FieldPictures("").read("Picture", '<img src="a.png">')
