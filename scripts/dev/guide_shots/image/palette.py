"""Draws a picture with few colours (:class:`FewColours`), for one that holds photographs.

A still of a film has tens of thousands of colours, and its PNG would weigh four times what a guide
picture may. Of an interface around it every pixel stays as it is: its few flat colours cover most
of the picture and are kept exactly. The others are gathered into the rest of the palette, box by
box (median cut), and each pixel takes the nearest. The box divided next is the one whose pixels
would be drawn furthest off, so that a soft background keeps its shades.

Pure: stdlib only.
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Iterable

Colour = tuple[int, int, int]


class FewColours:
    """Redraws RGB pixels with at most ``colours`` colours.

    Args:
        colours: The most there may be, 2 to 256.
    """

    #: The share of the palette that goes to the colours most pixels have, kept exactly.
    _KEPT = 0.4

    def __init__(self, colours: int) -> None:
        if not 2 <= colours <= 256:
            raise ValueError(f"a palette holds 2 to 256 colours, not {colours}")
        self._colours = colours

    def redraw(self, rgb: bytes) -> bytes:
        """``rgb`` (three bytes a pixel, no padding) with few colours; the same every time."""
        pixels = [rgb[at : at + 3] for at in range(0, len(rgb), 3)]
        counted = Counter(pixels)
        if len(counted) <= self._colours:
            return rgb
        # Ties by the colour itself, so that a picture taken again is the same file.
        common = sorted(counted.items(), key=lambda item: (-item[1], item[0]))
        kept = [
            self._colour(c) for c, _n in common[: round(self._colours * self._KEPT)]
        ]
        rest = {self._colour(c): n for c, n in common[len(kept) :]}
        palette = [*kept, *self._gathered(rest, self._colours - len(kept))]
        near = {c: self._nearest(self._colour(c), palette) for c in counted}
        return b"".join([near[pixel] for pixel in pixels])

    @staticmethod
    def _colour(pixel: bytes) -> Colour:
        return pixel[0], pixel[1], pixel[2]

    @classmethod
    def _gathered(cls, counted: dict[Colour, int], count: int) -> list[Colour]:
        """``count`` colours that stand for all of ``counted``."""
        boxes = [list(counted)]
        while len(boxes) < count:
            box = max(boxes, key=lambda b: cls._off(b, counted))
            if len(box) < 2:
                break
            axis = max(range(3), key=lambda a: cls._range(box, a))
            box.sort(key=lambda colour: (colour[axis], colour))
            boxes.remove(box)
            half = cls._half(box, counted)
            boxes += [box[:half], box[half:]]
        return [cls._mean(box, counted) for box in boxes]

    @staticmethod
    def _range(box: list[Colour], axis: int) -> int:
        values = [colour[axis] for colour in box]
        return max(values) - min(values)

    @classmethod
    def _off(cls, box: list[Colour], counted: dict[Colour, int]) -> float:
        """How far off the box's pixels are drawn, together."""
        if len(box) < 2:
            return 0.0
        mean = cls._mean(box, counted)
        return sum(
            counted[c] * sum((c[axis] - mean[axis]) ** 2 for axis in range(3))
            for c in box
        )

    @staticmethod
    def _half(box: list[Colour], counted: dict[Colour, int]) -> int:
        """Where half of the box's pixels are behind."""
        whole, behind = sum(counted[c] for c in box), 0
        for at, colour in enumerate(box):
            behind += counted[colour]
            if behind * 2 >= whole:
                return min(max(1, at), len(box) - 1)
        return len(box) // 2

    @staticmethod
    def _mean(box: list[Colour], counted: dict[Colour, int]) -> Colour:
        whole = sum(counted[c] for c in box)
        r, g, b = (round(sum(c[a] * counted[c] for c in box) / whole) for a in range(3))
        return r, g, b

    @staticmethod
    def _nearest(colour: Colour, palette: Iterable[Colour]) -> bytes:
        r, g, b = colour
        return bytes(
            min(
                palette,
                key=lambda p: (
                    2 * (p[0] - r) ** 2 + 4 * (p[1] - g) ** 2 + 3 * (p[2] - b) ** 2
                ),
            )
        )
