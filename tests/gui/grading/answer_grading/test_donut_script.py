"""The stats panel's donut (``web/03-donut.js``), run in node: a slice that is the whole is drawn."""

from __future__ import annotations

from omnia.gui.grading import answer_grading as _gui
from omnia.gui.shell.kit.assets import read_asset

#: An <svg> that keeps what is drawn in it, as ``{tag, attrs}``.
_SVG = """
document.createElementNS = function (_ns, tag) { return make(document.body, tag, {}); };
const svg = make(document.body, "svg", {});
function drawn() {
  return svg.children.map(function (n) {
    return {tag: n.tagName.toLowerCase(), stroke: n.getAttribute("stroke")};
  });
}
"""


def _draw(run_in_page, parts: str) -> list:
    (shapes,) = run_in_page(
        _SVG,
        read_asset(_gui.__file__, "web", "03-donut.js"),
        f"renderDonut(svg, {parts}); out.push(drawn());",
    )
    return shapes


class TestTheDonut:
    def test_all_right_is_a_whole_ring_of_its_colour(self, run_in_page):
        shapes = _draw(
            run_in_page, "[{value: 100, color: 'green'}, {value: 0, color: 'red'}]"
        )

        assert shapes[1:] == [{"tag": "circle", "stroke": "green"}]

    def test_two_slices_are_two_arcs(self, run_in_page):
        shapes = _draw(
            run_in_page, "[{value: 75, color: 'green'}, {value: 25, color: 'red'}]"
        )

        assert shapes[1:] == [
            {"tag": "path", "stroke": "green"},
            {"tag": "path", "stroke": "red"},
        ]
