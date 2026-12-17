/**
 * @fileoverview A dependency flow drawn as one SVG: boxes laid out by Python (each node's
 * pixel `x`, `y`, `w`, `h`, and the graph's `bounds`), arrows between them, panned by dragging
 * the canvas and zoomed with the wheel about the pointer.
 *
 * Two layers. `omniaFlow` is the geometry every flow drawing shares: where an edge leaves a
 * box (`borderPoint`), the S-curve between two boxes (`edgePath`), an arrowhead (`arrowMarker`),
 * the view that frames a graph (`fit`) and a zoom that keeps the point under the pointer still
 * (`zoomAt`). Smart Notes' field graph edits its graph with these; `OmniaFlowView` draws a
 * read-only one with them (Study Path's topic flow): each node a box with a title and a line
 * the page words (`describe`), its state and kind as attributes the page's sheet colours, a
 * click handed to the page (`onNode`), and `focus(id)` dimming everything not joined to a node.
 *
 * CSP-safe and ES5: vanilla SVG, no filters (they blank the page on QtWebEngine/macOS Metal),
 * one `<g>` transform for pan and zoom. Worded by the page: nothing here is English.
 */

var OMNIA_SVG_NS = "http://www.w3.org/2000/svg";

var omniaFlow = {
  /**
   * Where the ray from a box's centre toward (tx, ty) leaves the box.
   * @param {{x: number, y: number, w: number, h: number}} box
   * @param {number} tx
   * @param {number} ty
   * @return {{x: number, y: number}}
   */
  borderPoint: function (box, tx, ty) {
    var cx = box.x + box.w / 2;
    var cy = box.y + box.h / 2;
    var dx = tx - cx;
    var dy = ty - cy;
    if (dx === 0 && dy === 0) {
      return {x: cx + box.w / 2, y: cy};
    }
    var kx = dx !== 0 ? box.w / 2 / Math.abs(dx) : Infinity;
    var ky = dy !== 0 ? box.h / 2 / Math.abs(dy) : Infinity;
    var k = Math.min(kx, ky);
    return {x: cx + dx * k, y: cy + dy * k};
  },

  /**
   * The S-curve `d` from box `a` to box `b`, attached where the line between their centres
   * leaves each; it bends along the dominant axis.
   * @param {{x: number, y: number, w: number, h: number}} a
   * @param {{x: number, y: number, w: number, h: number}} b
   * @return {string}
   */
  edgePath: function (a, b) {
    var from = omniaFlow.borderPoint(a, b.x + b.w / 2, b.y + b.h / 2);
    var to = omniaFlow.borderPoint(b, a.x + a.w / 2, a.y + a.h / 2);
    if (Math.abs(to.x - from.x) >= Math.abs(to.y - from.y)) {
      var mx = (from.x + to.x) / 2;
      return "M" + from.x + "," + from.y + " C" + mx + "," + from.y + " " +
        mx + "," + to.y + " " + to.x + "," + to.y;
    }
    var my = (from.y + to.y) / 2;
    return "M" + from.x + "," + from.y + " C" + from.x + "," + my + " " +
      to.x + "," + my + " " + to.x + "," + to.y;
  },

  /**
   * An arrowhead marker; `color` fills it, else the page's sheet does (by its class).
   * @param {string} id
   * @param {string=} color
   * @return {!Element}
   */
  arrowMarker: function (id, color) {
    var marker = document.createElementNS(OMNIA_SVG_NS, "marker");
    marker.setAttribute("id", id);
    marker.setAttribute("class", id);
    marker.setAttribute("viewBox", "0 0 10 10");
    marker.setAttribute("refX", "9");
    marker.setAttribute("refY", "5");
    marker.setAttribute("markerWidth", "5");
    marker.setAttribute("markerHeight", "5");
    marker.setAttribute("orient", "auto-start-reverse");
    var path = document.createElementNS(OMNIA_SVG_NS, "path");
    path.setAttribute("d", "M0,0 L10,5 L0,10 z");
    if (color) { path.setAttribute("fill", color); }
    marker.appendChild(path);
    return marker;
  },

  /**
   * The view that frames `bounds` in a viewBox of `vb` (never zoomed in past 1).
   * @param {{width: number, height: number}} bounds
   * @param {{width: number, height: number}} vb
   * @param {number} minK
   * @param {number} maxK
   * @return {{tx: number, ty: number, k: number}}
   */
  fit: function (bounds, vb, minK, maxK) {
    var bw = bounds.width || 0;
    var bh = bounds.height || 0;
    if (!bw || !bh || !vb.width || !vb.height) {
      return {tx: 0, ty: 0, k: 1};
    }
    var k = Math.max(minK, Math.min(maxK, Math.min(vb.width / bw, vb.height / bh, 1)));
    return {tx: (vb.width - bw * k) / 2, ty: (vb.height - bh * k) / 2, k: k};
  },

  /**
   * `view` zoomed by `factor` about the viewBox point (vx, vy), which stays where it is.
   * @param {{tx: number, ty: number, k: number}} view
   * @param {number} vx
   * @param {number} vy
   * @param {number} factor
   * @param {number} minK
   * @param {number} maxK
   * @return {{tx: number, ty: number, k: number}}
   */
  zoomAt: function (view, vx, vy, factor, minK, maxK) {
    var k = Math.max(minK, Math.min(maxK, view.k * factor));
    var wx = (vx - view.tx) / view.k;
    var wy = (vy - view.ty) / view.k;
    return {tx: vx - wx * k, ty: vy - wy * k, k: k};
  },
};

/**
 * A read-only flow drawn in `svg`.
 * @param {!Element} svg The `<svg>` to draw in (emptied on each render).
 * @param {!Object} options {describe(node) -> {title, sub}, onNode(node), minK, maxK}.
 * @constructor
 */
function OmniaFlowView(svg, options) {
  var self = this;
  this.svg = svg;
  this.options = options || {};
  this.minK = this.options.minK || 0.3;
  this.maxK = this.options.maxK || 2;
  this.graph = {nodes: [], edges: [], bounds: {width: 0, height: 0}};
  this.view = {tx: 0, ty: 0, k: 1};
  this.viewport = null;
  this.pan = null;
  svg.addEventListener("mousedown", function (event) {
    if (event.target !== svg || event.button !== 0) { return; }
    self.pan = {x: event.clientX, y: event.clientY, tx: self.view.tx, ty: self.view.ty};
    event.preventDefault();
  });
  document.addEventListener("mousemove", function (event) {
    if (!self.pan) { return; }
    var scale = self.scale();
    self.view.tx = self.pan.tx + (event.clientX - self.pan.x) * scale.x;
    self.view.ty = self.pan.ty + (event.clientY - self.pan.y) * scale.y;
    self.apply();
  });
  document.addEventListener("mouseup", function () { self.pan = null; });
  svg.addEventListener("wheel", function (event) {
    event.preventDefault();
    var box = svg.getBoundingClientRect();
    var scale = self.scale();
    self.view = omniaFlow.zoomAt(self.view, (event.clientX - box.left) * scale.x,
      (event.clientY - box.top) * scale.y, event.deltaY < 0 ? 1.1 : 1 / 1.1,
      self.minK, self.maxK);
    self.apply();
  }, {passive: false});
}

/** The viewBox units per screen pixel, on each axis. */
OmniaFlowView.prototype.scale = function () {
  var box = this.svg.getBoundingClientRect();
  var bounds = this.graph.bounds || {};
  return {
    x: box.width ? (bounds.width || 1) / box.width : 1,
    y: box.height ? (bounds.height || 1) / box.height : 1,
  };
};

OmniaFlowView.prototype.apply = function () {
  if (this.viewport) {
    this.viewport.setAttribute("transform", "translate(" + this.view.tx + "," +
      this.view.ty + ") scale(" + this.view.k + ")");
  }
};

/** Frame the whole graph. */
OmniaFlowView.prototype.fit = function () {
  var bounds = this.graph.bounds || {};
  this.view = omniaFlow.fit(bounds, bounds, this.minK, this.maxK);
  this.apply();
};

/**
 * Draw `graph` ({nodes, edges, bounds}) anew, framed.
 * @param {!Object} graph
 */
OmniaFlowView.prototype.render = function (graph) {
  var self = this;
  var svg = this.svg;
  this.graph = graph || {nodes: [], edges: [], bounds: {width: 0, height: 0}};
  while (svg.firstChild) { svg.removeChild(svg.firstChild); }
  var bounds = this.graph.bounds || {};
  var pad = 8;
  svg.setAttribute("viewBox", -pad + " " + -pad + " " + ((bounds.width || 1) + 2 * pad) +
    " " + ((bounds.height || 1) + 2 * pad));
  var defs = document.createElementNS(OMNIA_SVG_NS, "defs");
  ["met", "waiting"].forEach(function (state) {
    defs.appendChild(omniaFlow.arrowMarker("omnia-flow-arrow-" + state));
  });
  svg.appendChild(defs);
  this.viewport = document.createElementNS(OMNIA_SVG_NS, "g");
  svg.appendChild(this.viewport);
  var byId = {};
  (this.graph.nodes || []).forEach(function (node) { byId[node.id] = node; });
  (this.graph.edges || []).forEach(function (edge) {
    var a = byId[edge.src];
    var b = byId[edge.dst];
    if (!a || !b) { return; }
    var path = document.createElementNS(OMNIA_SVG_NS, "path");
    path.setAttribute("class", "omnia-flow-edge");
    path.setAttribute("data-state", edge.state || "");
    path.setAttribute("data-src", edge.src);
    path.setAttribute("data-dst", edge.dst);
    path.setAttribute("d", omniaFlow.edgePath(a, b));
    path.setAttribute("marker-end", "url(#omnia-flow-arrow-" +
      (edge.state === "met" ? "met" : "waiting") + ")");
    self.viewport.appendChild(path);
  });
  (this.graph.nodes || []).forEach(function (node) {
    self.viewport.appendChild(self.nodeGroup(node));
  });
  this.view = {tx: 0, ty: 0, k: 1};
  this.apply();
};

/** One node: its box, its title and its line, a click handed to the page. */
OmniaFlowView.prototype.nodeGroup = function (node) {
  var self = this;
  var words = this.options.describe ? this.options.describe(node) : {title: node.label || ""};
  var group = document.createElementNS(OMNIA_SVG_NS, "g");
  group.setAttribute("class", "omnia-flow-node");
  group.setAttribute("data-node", node.id);
  group.setAttribute("data-kind", node.kind || "");
  group.setAttribute("data-state", node.state || "");
  group.setAttribute("transform", "translate(" + node.x + "," + node.y + ")");
  group.setAttribute("tabindex", "0");
  group.setAttribute("role", "button");
  group.setAttribute("aria-label", words.title + (words.sub ? " — " + words.sub : ""));
  var rect = document.createElementNS(OMNIA_SVG_NS, "rect");
  rect.setAttribute("width", node.w);
  rect.setAttribute("height", node.h);
  rect.setAttribute("rx", "8");
  group.appendChild(rect);
  [[words.title, 21, "omnia-flow-title"], [words.sub, 39, "omnia-flow-sub"]].forEach(
    function (line) {
      if (!line[0]) { return; }
      var text = document.createElementNS(OMNIA_SVG_NS, "text");
      text.setAttribute("x", "10");
      text.setAttribute("y", String(line[1]));
      text.setAttribute("class", line[2]);
      text.textContent = line[0];
      group.appendChild(text);
    });
  var pick = function () { if (self.options.onNode) { self.options.onNode(node); } };
  group.addEventListener("click", pick);
  group.addEventListener("keydown", function (event) {
    if (event.key === "Enter" || event.key === " ") {
      event.preventDefault();
      pick();
    }
  });
  return group;
};

/**
 * Dim every node and edge not joined to node `id` (one step either way); "" lights them all.
 * @param {string} id
 */
OmniaFlowView.prototype.focus = function (id) {
  var near = {};
  near[id] = true;
  (this.graph.edges || []).forEach(function (edge) {
    if (edge.src === id) { near[edge.dst] = true; }
    if (edge.dst === id) { near[edge.src] = true; }
  });
  if (!this.viewport) { return; }
  Array.prototype.forEach.call(this.viewport.children, function (child) {
    var node = child.getAttribute("data-node");
    var src = child.getAttribute("data-src");
    var dst = child.getAttribute("data-dst");
    var lit = !id || (node ? near[node] : (src === id || dst === id));
    child.setAttribute("data-dim", lit ? "" : "true");
  });
};
