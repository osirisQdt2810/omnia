"""The guide window fits wide screenshots to the page and never enlarges one (ADR-031).

There is no Qt here, so the text objects the fitting walks (document, blocks, fragments, the
cursor and the image reader) are small fakes with the same method names.
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace
from typing import Optional

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

from aqt_stubs import install_gui_stubs

SCROLL_BAR = 15
FRAME = 1
MARGIN = 4
INDENT_WIDTH = 40


class _ImageFormat:
    def __init__(self, name: str) -> None:
        self._name = name
        self.width: Optional[float] = None
        self.height: Optional[float] = None

    def name(self) -> str:
        return self._name

    def setWidth(self, width: float) -> None:
        self.width = width

    def setHeight(self, height: float) -> None:
        self.height = height


class _CharFormat:
    def __init__(self, image: Optional[_ImageFormat]) -> None:
        self._image = image

    def isImageFormat(self) -> bool:
        return self._image is not None

    def toImageFormat(self) -> Optional[_ImageFormat]:
        return self._image


class _Fragment:
    def __init__(self, position: int, image: Optional[_ImageFormat] = None) -> None:
        self._position = position
        self._format = _CharFormat(image)

    def charFormat(self) -> _CharFormat:
        return self._format

    def position(self) -> int:
        return self._position

    def length(self) -> int:
        return 1


class _Fragments:
    def __init__(self, fragments: list[_Fragment]) -> None:
        self._fragments = fragments
        self._at = 0

    def atEnd(self) -> bool:
        return self._at >= len(self._fragments)

    def fragment(self) -> _Fragment:
        return self._fragments[self._at]

    def __iadd__(self, step: int) -> _Fragments:
        self._at += step
        return self


class _BlockFormat:
    def __init__(self, left: float, indent: int, text_indent: float) -> None:
        self._left, self._indent, self._text_indent = left, indent, text_indent

    def leftMargin(self) -> float:
        return self._left

    def indent(self) -> int:
        return self._indent

    def textIndent(self) -> float:
        return self._text_indent


class _Block:
    def __init__(
        self,
        fragments: list[_Fragment],
        *,
        left: float = 0.0,
        indent: int = 0,
        text_indent: float = 0.0,
        list_indent: Optional[int] = None,
    ) -> None:
        self.fragments = fragments
        self._format = _BlockFormat(left, indent, text_indent)
        self._list_indent = list_indent
        self.following: Optional[_Block] = None

    def isValid(self) -> bool:
        return True

    def begin(self) -> _Fragments:
        return _Fragments(self.fragments)

    def next(self) -> _Block:
        return self.following or _END

    def blockFormat(self) -> _BlockFormat:
        return self._format

    def textList(self) -> Optional[SimpleNamespace]:
        if self._list_indent is None:
            return None
        list_indent = self._list_indent
        return SimpleNamespace(
            format=lambda: SimpleNamespace(indent=lambda: list_indent)
        )


class _EndBlock:
    def isValid(self) -> bool:
        return False


_END = _EndBlock()


class _Document:
    def __init__(self, *blocks: _Block) -> None:
        self.blocks = list(blocks)
        for block, following in zip(self.blocks, self.blocks[1:], strict=False):
            block.following = following
        self.applied: list[tuple[int, Optional[float], Optional[float]]] = []
        self.undo = True

    def begin(self) -> object:
        return self.blocks[0] if self.blocks else _END

    def findBlock(self, position: int) -> _Block:
        return next(
            block
            for block in self.blocks
            if any(f.position() == position for f in block.fragments)
        )

    def fragment_at(self, position: int) -> _Fragment:
        return next(
            f
            for block in self.blocks
            for f in block.fragments
            if f.position() == position
        )

    def indentWidth(self) -> int:
        return INDENT_WIDTH

    def documentMargin(self) -> float:
        return MARGIN

    def setUndoRedoEnabled(self, on: bool) -> None:
        self.undo = on


class _Cursor:
    """Selects one image character, as ``QTextCursor`` does over a one-character selection."""

    MoveMode = SimpleNamespace(KeepAnchor="keep")

    def __init__(self, document: _Document) -> None:
        self._document = document
        self._anchor = 0

    def setPosition(self, position: int, mode: Optional[str] = None) -> None:
        if mode is None:
            self._anchor = position

    def charFormat(self) -> _CharFormat:
        return self._document.fragment_at(self._anchor).charFormat()

    def setCharFormat(self, image: _ImageFormat) -> None:
        self._document.applied.append((self._anchor, image.width, image.height))


class _Reader:
    """``QImageReader``: answers the size of a known file name and counts what it opened."""

    sizes: dict[str, tuple[int, int]] = {}
    opened: list[str] = []

    def __init__(self, path: str) -> None:
        self._name = Path(path).name
        _Reader.opened.append(path)

    def size(self) -> SimpleNamespace:
        width, height = _Reader.sizes.get(self._name, (-1, -1))
        return SimpleNamespace(
            isValid=lambda: width > 0, width=lambda: width, height=lambda: height
        )


class _Browser:
    def __init__(self, document: _Document, width: int) -> None:
        self.doc = document
        self.page_width = width
        self.markdown = ""

    def width(self) -> int:
        return self.page_width

    def frameWidth(self) -> int:
        return FRAME

    def style(self) -> SimpleNamespace:
        return SimpleNamespace(pixelMetric=lambda _metric: SCROLL_BAR)

    def document(self) -> _Document:
        return self.doc

    def setSearchPaths(self, paths: list[str]) -> None:
        pass

    def setMarkdown(self, text: str) -> None:
        self.markdown = text


class _Toggle:
    def setChecked(self, on: bool) -> None:
        pass

    def setEnabled(self, on: bool) -> None:
        pass

    def setVisible(self, on: bool) -> None:
        pass

    def setText(self, text: str) -> None:
        pass


def _room(width: int) -> int:
    """The room the view should compute for a browser ``width`` pixels wide."""
    from omnia.gui.guides.view import _IMAGE_GUTTER

    return width - 2 * FRAME - SCROLL_BAR - 2 * MARGIN - _IMAGE_GUTTER


@pytest.fixture
def make_view(monkeypatch, tmp_path):
    install_gui_stubs()
    import omnia.gui.guides.view as view_module

    monkeypatch.setattr(view_module, "QTextCursor", _Cursor)
    monkeypatch.setattr(view_module, "QImageReader", _Reader)
    monkeypatch.setattr(
        view_module,
        "QStyle",
        SimpleNamespace(PixelMetric=SimpleNamespace(PM_ScrollBarExtent="scroll-bar")),
    )
    monkeypatch.setattr(_Reader, "sizes", {})
    monkeypatch.setattr(_Reader, "opened", [])

    def make(document: _Document, *, width: int = 800, sizes=None):
        _Reader.sizes.update(sizes or {})
        view = view_module.GuideView.__new__(view_module.GuideView)
        view._browser = _Browser(document, width)
        view._base_dir = tmp_path
        view._fitted_width = -1
        view._natural_sizes = {}
        view._buttons = {"en": _Toggle(), "vi": _Toggle()}
        view._fallback_note = _Toggle()
        return view

    return make


def _one_image(name: str = "shot.png", **block) -> tuple[_Document, _ImageFormat]:
    image = _ImageFormat(name)
    return _Document(_Block([_Fragment(0), _Fragment(5, image)], **block)), image


class TestTheWidth:
    def test_a_wide_image_shrinks_to_the_room_keeping_its_shape(self, make_view):
        document, image = _one_image()
        view = make_view(document, width=800, sizes={"shot.png": (1600, 800)})

        view._fit_images()

        assert image.width == _room(800)
        assert image.height == pytest.approx(800 * _room(800) / 1600)
        assert document.applied == [(5, image.width, image.height)]

    def test_a_narrow_image_is_never_enlarged(self, make_view):
        document, image = _one_image()
        view = make_view(document, width=800, sizes={"shot.png": (300, 100)})

        view._fit_images()

        assert (image.width, image.height) == (300, 100)

    def test_the_room_leaves_out_the_frame_scroll_bar_margins_and_gutter(
        self, make_view
    ):
        document, image = _one_image()
        view = make_view(document, width=640, sizes={"shot.png": (5000, 1000)})

        view._fit_images()

        assert image.width == 640 - 2 - 15 - 8 - 4

    def test_an_image_in_a_list_item_leaves_room_for_its_indent(self, make_view):
        document, image = _one_image(list_indent=1)
        view = make_view(document, width=800, sizes={"shot.png": (5000, 1000)})

        view._fit_images()

        assert image.width == _room(800) - INDENT_WIDTH

    def test_a_window_too_narrow_for_any_room_changes_nothing(self, make_view):
        document, _image = _one_image()
        view = make_view(document, width=20, sizes={"shot.png": (5000, 1000)})

        view._fit_images()

        assert document.applied == []

    @pytest.mark.parametrize("name", ["https://example.com/shot.png", "missing.png"])
    def test_a_web_image_or_a_missing_file_is_left_alone(self, make_view, name):
        document, image = _one_image(name)
        view = make_view(document, width=800, sizes={"shot.png": (5000, 1000)})

        view._fit_images()

        assert document.applied == []
        assert image.width is None

    def test_an_escaped_file_name_is_read_as_the_file_it_names(self, make_view):
        document, image = _one_image("my%20shot.png")
        view = make_view(document, width=800, sizes={"my shot.png": (5000, 1000)})

        view._fit_images()

        assert image.width == _room(800)
        assert _Reader.opened[-1].endswith("my shot.png")


class TestTheIndent:
    def test_margin_block_indent_and_list_indent_add_up(self, make_view):
        make_view(_Document())  # installs the stubs
        from omnia.gui.guides.view import GuideView

        document = _Document(
            _Block([_Fragment(3)], left=10.0, indent=1, text_indent=6.0, list_indent=2)
        )

        assert GuideView._indent(document, 3) == 10 + 40 + 6 + 80

    def test_a_hanging_first_line_does_not_count(self, make_view):
        make_view(_Document())
        from omnia.gui.guides.view import GuideView

        document = _Document(_Block([_Fragment(3)], left=12.0, text_indent=-20.0))

        assert GuideView._indent(document, 3) == 12


class TestWhenToFit:
    def test_a_second_fit_at_the_same_width_does_nothing(self, make_view):
        document, _image = _one_image()
        view = make_view(document, width=800, sizes={"shot.png": (1600, 800)})

        view._fit_images()
        view._fit_images()

        assert len(document.applied) == 1

    def test_a_wider_window_fits_again_and_reads_no_file_twice(self, make_view):
        document, image = _one_image()
        view = make_view(document, width=800, sizes={"shot.png": (1600, 800)})

        view._fit_images()
        view._browser.page_width = 1000
        view._fit_images()

        assert image.width == _room(1000)
        assert len(document.applied) == 2
        assert len(_Reader.opened) == 1

    def test_a_new_page_at_the_same_width_is_fitted_again(self, make_view):
        document, _image = _one_image()
        view = make_view(document, width=800, sizes={"shot.png": (1600, 800)})

        view.show_texts({"en": "page one"}, "en", base_dir=view._base_dir)
        view.show_texts({"en": "page two"}, "en", base_dir=view._base_dir)

        assert len(document.applied) == 2
        assert len(_Reader.opened) == 2
        assert document.undo is False
