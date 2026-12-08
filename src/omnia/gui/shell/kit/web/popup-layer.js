/**
 * @fileoverview The layer a popup's levels are drawn in: a `<div>` of its own appended to
 * `document.body` while the popup is open, never inside the row that opens it — a sticky table
 * header, a hero that isolates, or a pane that scrolls would otherwise paint over it or clip
 * it. Each level is placed in the window's coordinates, beside what it opens from, and placed
 * again when the window scrolls or resizes, so it stays on screen. A click outside the popup
 * (and outside what opens it) closes it, and one popup is open at a time on the page.
 *
 * Shared by the cascading model menu (`model-menu.js`) and the model list (`model-list.js`).
 * ES5 and self-contained, like the controls that use it: the reviewer evaluates it inside a
 * snippet of its own.
 */

/**
 * @param {string} className The layer's class (each popup styles its own: `omnia-mm-layer`).
 * @param {!Element} owner What opens the popup: a click inside it is not "outside".
 * @param {!Element} anchor What the popup's first level opens under (its button).
 * @param {function()} onOutside Called when the pointer goes down outside the popup.
 * @constructor
 */
function OmniaPopupLayer(className, owner, anchor, onOutside) {
  var self = this;
  this.element = document.createElement("div");
  this.element.className = className;
  this.owner = owner;
  this.anchor = anchor;
  this.onOutside = onOutside;
  // The popup this layer belongs to, closed when another one opens (see show).
  this.closer = null;
  this.outside = function (event) {
    if (!self.owner.contains(event.target) && !self.element.contains(event.target)) {
      self.onOutside();
    }
  };
  // The window scrolled or resized: every open level is placed again.
  this.moved = function () { self.placeAll(); };
}

/** The layer shown on the page, if any: showing another closes its popup first. */
OmniaPopupLayer.shown = null;

/** Whether the layer is on the page now. */
OmniaPopupLayer.prototype.isShown = function () {
  return !!this.element.parentNode;
};

/**
 * Put the layer on the page (closing any other popup) and start following the window.
 * @param {function()} closer Closes this layer's popup, when another popup opens.
 */
OmniaPopupLayer.prototype.show = function (closer) {
  if (OmniaPopupLayer.shown && OmniaPopupLayer.shown !== this && OmniaPopupLayer.shown.closer) {
    OmniaPopupLayer.shown.closer();
  }
  OmniaPopupLayer.shown = this;
  this.closer = closer;
  document.body.appendChild(this.element);
  document.addEventListener("mousedown", this.outside, true);
  document.addEventListener("scroll", this.moved, true);
  window.addEventListener("resize", this.moved);
};

/** Take the layer off the page, emptied, and stop following the window. */
OmniaPopupLayer.prototype.hide = function () {
  this.element.textContent = "";
  if (this.element.parentNode) { this.element.parentNode.removeChild(this.element); }
  if (OmniaPopupLayer.shown === this) { OmniaPopupLayer.shown = null; }
  this.closer = null;
  document.removeEventListener("mousedown", this.outside, true);
  document.removeEventListener("scroll", this.moved, true);
  window.removeEventListener("resize", this.moved);
};

/** The space a level keeps from the window's edges, and from what it opens from, in pixels. */
OmniaPopupLayer.prototype.edge = 8;
OmniaPopupLayer.prototype.gap = 4;

/**
 * Put a level where it can be read whole in the window: the first (`box._from` null) under
 * the anchor, its right edge on the anchor's (above it near the window's foot); each next one
 * beside the entry it opens from, to the left first (the anchor sits at the right of its row),
 * else to the right, else under that entry, and upwards when it would run past the foot. Then
 * kept inside the window, whatever it opens from.
 * @param {!Element} box The level.
 */
OmniaPopupLayer.prototype.place = function (box) {
  if (!box.getBoundingClientRect) { return; }
  var from = box._from;
  var anchor = this.rect(from || this.anchor);
  var size = this.rect(box);
  var viewWidth = window.innerWidth || 0;
  var viewHeight = window.innerHeight || 0;
  var edge = this.edge;
  var gap = this.gap;
  var left, top;
  if (!from) {
    left = anchor.right - size.width;
    top = anchor.bottom + gap;
    if (viewHeight && top + size.height > viewHeight - edge && anchor.top - gap - size.height >= edge) {
      top = anchor.top - gap - size.height;
    }
  } else {
    var below = false;
    left = anchor.left - 2 - size.width;
    if (left < edge) { left = anchor.right + 2; }
    if (viewWidth && left + size.width > viewWidth - edge) {
      // No room on either side: under the entry, over its siblings.
      left = anchor.right - size.width;
      below = true;
    }
    top = below ? anchor.bottom + 2 : anchor.top - 6;
    if (viewHeight && top + size.height > viewHeight - edge) {
      top = (below ? anchor.top - 2 : anchor.bottom + 6) - size.height;
    }
  }
  if (viewWidth) { left = Math.min(left, viewWidth - edge - size.width); }
  if (viewHeight) { top = Math.min(top, viewHeight - edge - size.height); }
  box.style.left = Math.max(edge, left) + "px";
  box.style.top = Math.max(edge, top) + "px";
};

/** Every level of the layer placed again, each after the one it opens from. */
OmniaPopupLayer.prototype.placeAll = function () {
  var self = this;
  Array.prototype.forEach.call(this.element.children, function (box) { self.place(box); });
};

/** `node`'s box in the window, every side a number. */
OmniaPopupLayer.prototype.rect = function (node) {
  var r = node.getBoundingClientRect();
  var left = r.left || 0;
  var top = r.top || 0;
  var width = r.width || 0;
  var height = r.height || 0;
  return {left: left, top: top, width: width, height: height,
    right: r.right === undefined ? left + width : r.right,
    bottom: r.bottom === undefined ? top + height : r.bottom};
};
