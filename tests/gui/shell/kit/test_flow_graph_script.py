"""The dependency flow (gui/shell/kit/web/flow-graph.js), run in node on the fake DOM.

``omniaFlow`` is the geometry Smart Notes' field graph and Study Path's topic flow share;
``OmniaFlowView`` draws a read-only flow: a box per node in its state, an arrow per edge, a click
handed to the page, and a focus that dims what is not joined to a node.
"""

from __future__ import annotations

from omnia.gui.shell.kit.assets import flow_graph

_GRAPH = """
const GRAPH = {
  nodes: [
    {id: "a", kind: "learn", label: "DNS", state: "secure", x: 0, y: 0, w: 100, h: 40},
    {id: "b", kind: "practice", label: "Q1", state: "locked", x: 160, y: 0, w: 100, h: 40},
    {id: "c", kind: "practice", label: "Q2", state: "open", x: 160, y: 60, w: 100, h: 40},
  ],
  edges: [{src: "a", dst: "b", state: "met"}],
  bounds: {width: 260, height: 100},
};
document.createElementNS = function (_ns, tag) { return new Node(tag); };
const svg = make(document.body, "svg", {});
const picked = [];
const view = new OmniaFlowView(svg, {
  describe: function (node) { return {title: node.label, sub: node.state}; },
  onNode: function (node) { picked.push(node.id); },
});
function nodes() { return svg.querySelectorAll('[data-node]'); }
function edges() { return svg.querySelectorAll('[data-src]'); }
"""


def _run(run_in_page, *steps: str) -> list:
    return run_in_page(flow_graph()[1], _GRAPH, *steps)


class TestTheGeometry:
    def test_an_edge_leaves_and_enters_at_the_borders(self, run_in_page):
        (path,) = _run(
            run_in_page,
            "out.push(omniaFlow.edgePath({x: 0, y: 0, w: 100, h: 40},"
            " {x: 200, y: 0, w: 100, h: 40}));",
        )

        assert path == "M100,20 C150,20 150,20 200,20"

    def test_a_zoom_keeps_the_point_under_the_pointer(self, run_in_page):
        (view,) = _run(
            run_in_page,
            "out.push(omniaFlow.zoomAt({tx: 0, ty: 0, k: 1}, 50, 50, 2, 0.3, 2.2));",
        )

        assert view == {"tx": -50, "ty": -50, "k": 2}

    def test_fit_never_zooms_in_past_one(self, run_in_page):
        (view,) = _run(
            run_in_page,
            "out.push(omniaFlow.fit({width: 100, height: 50},"
            " {width: 400, height: 200}, 0.3, 2.2));",
        )

        assert view == {"tx": 150, "ty": 75, "k": 1}


class TestTheView:
    def test_it_draws_a_box_per_node_and_an_arrow_per_edge(self, run_in_page):
        states, arrows, titles = _run(
            run_in_page,
            "view.render(GRAPH);"
            "out.push(nodes().map(function (n) { return n.getAttribute('data-state'); }),"
            " edges().map(function (e) { return e.getAttribute('marker-end'); }),"
            " svg.querySelectorAll('text').map(function (t) { return t.textContent; }));",
        )

        assert states == ["secure", "locked", "open"]
        assert arrows == ["url(#omnia-flow-arrow-met)"]
        assert titles[:2] == ["DNS", "secure"]

    def test_a_click_is_handed_to_the_page(self, run_in_page):
        (picked,) = _run(
            run_in_page,
            "view.render(GRAPH); fire(nodes()[1], 'click'); out.push(picked);",
        )

        assert picked == ["b"]

    def test_focus_dims_what_is_not_joined_to_the_node(self, run_in_page):
        (dimmed,) = _run(
            run_in_page,
            "view.render(GRAPH); view.focus('a');"
            "out.push(nodes().map(function (n) { return n.getAttribute('data-dim'); }));",
        )

        assert dimmed == ["", "", "true"]
