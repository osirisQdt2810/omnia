/**
 * @fileoverview The ⓘ after a setting's name: what the setting means, on hover, focus or click.
 *
 * One marker for every page that names settings (a feature's settings form, a sample feature's,
 * Note Maintenance's options, the AI settings rows, Smart Notes' options), drawn like Memory
 * Stages' ⓘ links. What it says comes from the page (a setting's help, in the interface
 * language); the marker only shows it:
 *
 * - a focusable button after the name, read as "About “<name>”", which owns a tooltip
 *   (`aria-describedby` while it shows, `aria-expanded` for its open state);
 * - the explanation shows while the pointer is over the marker or the button has the focus,
 *   and stays after a click until a second click, Esc, or a click elsewhere;
 * - it opens under the marker (above it near the window's foot, leftwards near its right edge)
 *   without moving anything around it, and only one is open at a time;
 * - a sectioned explanation (a title line — "What it is", "Là gì", … — then its "• " bullets,
 *   as `core/language/i18n/help.py` writes it) is drawn as bold titles over their bullets;
 *   any other is drawn as paragraphs, a blank line starting one;
 * - ``code`` in the text is drawn as code;
 * - a page may add one link at its foot ("See how →"), which closes the tooltip and opens what
 *   the page names (a guide's heading).
 *
 * ES5 and self-contained; the page's `t()` (gui/shell/kit/web/i18n.js) gives its one sentence.
 */

/**
 * Build the ⓘ for a setting.
 * @param {string} name The setting's name, as its row shows it.
 * @param {string} text What it means (paragraphs separated by a blank line).
 * @param {?{label: string, open: function()}=} link A link at the tooltip's foot, if any.
 * @return {!Element} The marker: a span holding its button and its tooltip.
 */
function omniaInfoMarker(name, text, link) {
  omniaInfoMarker.count = (omniaInfoMarker.count || 0) + 1;
  var wrap = document.createElement("span");
  wrap.className = "omnia-im";
  var button = document.createElement("button");
  button.type = "button";
  button.className = "omnia-im-btn";
  button.textContent = "ⓘ";  // i18n: keep (a symbol)
  button.setAttribute("aria-label", t("About “{name}”", "Giải thích “{name}”", {name: name}));
  button.setAttribute("aria-expanded", "false");
  var pop = document.createElement("span");
  pop.className = "omnia-im-pop";
  pop.id = "omnia-im-" + omniaInfoMarker.count;
  pop.setAttribute("role", "tooltip");
  pop.hidden = true;
  if (link && link.label && link.open) {
    var more = document.createElement("button");
    more.type = "button";
    more.className = "omnia-im-link";
    more.textContent = link.label;
    more.addEventListener("click", function (event) {
      event.preventDefault();
      if (event.stopPropagation) { event.stopPropagation(); }
      close();
      link.open();
    });
    pop.appendChild(more);
  }
  button.setAttribute("aria-controls", pop.id);
  wrap.appendChild(button);
  wrap.appendChild(pop);

  var filled = false;

  /** Draw the explanation on first opening: a form holds many markers, most never opened. */
  function fill() {
    if (filled) { return; }
    filled = true;
    var foot = pop.firstChild;  // the link, when the page added one
    var sections = omniaInfoSections(text);
    if (sections) {
      sections.forEach(function (section) {
        var block = document.createElement("span");
        block.className = "omnia-im-sec";
        var title = document.createElement("span");
        title.className = "omnia-im-title";
        title.textContent = section.title;
        block.appendChild(title);
        var list = document.createElement("ul");
        list.className = "omnia-im-list";
        section.bullets.forEach(function (bullet) {
          var item = document.createElement("li");
          omniaInfoInline(item, bullet);
          list.appendChild(item);
        });
        block.appendChild(list);
        pop.insertBefore(block, foot);
      });
    } else {
      String(text || "").split(/\n\s*\n/).forEach(function (paragraph) {
        if (!paragraph.trim()) { return; }
        var block = document.createElement("span");
        block.className = "omnia-im-para";
        omniaInfoInline(block, paragraph.trim());
        pop.insertBefore(block, foot);
      });
    }
  }

  var state = {hover: false, focus: false, pinned: false};
  // Kept clear of the clipping area's edges, and the gap between the marker and its tooltip
  // (`calc(100% + 6px)` in info-marker.css).
  var EDGE = 8;
  var GAP = 6;

  /** Whether the marker is still on the page (a redrawn form may have dropped it). */
  function attached() {
    return !!document.body && document.body.contains(wrap);
  }

  function outside(event) {
    if (!attached()) {
      close();  // dropped with its form: let go of the page, and leave its click alone
      return;
    }
    if (!wrap.contains(event.target)) {
      state.pinned = false;
      update();
    }
  }

  /** Esc anywhere closes an open tooltip (a pinned one may have lost the focus long ago);
   * the key is spent on it, not left for the page. */
  function escape(event) {
    if (!attached()) {
      close();  // dropped with its form (mouseleave never came): this Esc is the page's
      return;
    }
    if (event.key !== "Escape") { return; }
    event.preventDefault();
    if (event.stopPropagation) { event.stopPropagation(); }
    close();
  }

  function update() {
    var open = state.hover || state.focus || state.pinned;
    // Bound before the early return: pinning a tooltip that hover or focus already opened (a
    // real click focuses its button first) changes nothing on screen but must still be
    // undone by a click elsewhere.
    if (state.pinned) {
      document.addEventListener("mousedown", outside, true);
    } else {
      document.removeEventListener("mousedown", outside, true);
    }
    if (open) {
      document.addEventListener("keydown", escape, true);
    } else {
      document.removeEventListener("keydown", escape, true);
    }
    if (open === !pop.hidden) { return; }
    if (open) { fill(); }
    if (open && window.__omniaInfoOpen && window.__omniaInfoOpen !== close) {
      window.__omniaInfoOpen();  // one at a time
    }
    pop.hidden = !open;
    button.setAttribute("aria-expanded", String(open));
    if (open) {
      button.setAttribute("aria-describedby", pop.id);
    } else {
      button.removeAttribute("aria-describedby");
    }
    raise(open);
    if (open) {
      window.__omniaInfoOpen = close;
      place();
    } else if (window.__omniaInfoOpen === close) {
      window.__omniaInfoOpen = null;
    }
  }

  /** Close it, whatever opened it (another marker opening, Esc). */
  function close() {
    state.hover = false;
    state.focus = false;
    state.pinned = false;
    update();
  }

  /**
   * Lift the settings row it is in above the rows after it (each row isolates). With a class
   * of its own: the row's dropdown and model menu raise it too, and a tooltip closing must
   * not drop the row from under a list that is still open.
   */
  function raise(on) {
    for (var node = wrap.parentNode; node && node.classList; node = node.parentNode) {
      if (node.classList.contains("omnia-field")) {
        node.classList.toggle("omnia-raised-info", on);
        return;
      }
    }
  }

  /**
   * Keep the whole tooltip readable inside the area that would clip it (a scrolling pane, such
   * as Smart Notes' Options tab, else the window): under the marker; leftwards when it would
   * run past the area's right edge; above it when it would run past the foot and there is
   * more room above; and, when neither side has room for all of it, as tall as the larger
   * side allows, scrolling inside itself — never cut off.
   */
  function place() {
    pop.classList.remove("omnia-im-pop-end", "omnia-im-pop-up");
    pop.style.maxHeight = "";
    if (!pop.getBoundingClientRect) { return; }
    var box = area();
    var rect = pop.getBoundingClientRect();
    if (box.right && rect.right > box.right - EDGE) { pop.classList.add("omnia-im-pop-end"); }
    if (!box.bottom || rect.height === undefined) { return; }
    var mark = wrap.getBoundingClientRect();
    var below = box.bottom - rect.top - EDGE;
    var above = mark.top - box.top - GAP - EDGE;
    var room = below;
    if (rect.bottom > box.bottom - EDGE && above > below) {
      pop.classList.add("omnia-im-pop-up");
      room = above;
    }
    if (rect.height > room) { pop.style.maxHeight = Math.max(room, 60) + "px"; }
  }

  /** The rectangle that clips the tooltip: its nearest scrolling ancestor's, inside the window. */
  function area() {
    var view = {left: 0, top: 0, right: window.innerWidth || 0, bottom: window.innerHeight || 0};
    for (var node = wrap.parentNode; node && node.nodeType === 1; node = node.parentNode) {
      var style = window.getComputedStyle ? window.getComputedStyle(node) : null;
      if (style && (style.overflowY !== "visible" || style.overflowX !== "visible")) {
        var r = node.getBoundingClientRect();
        return {left: Math.max(view.left, r.left), top: Math.max(view.top, r.top),
          right: view.right ? Math.min(view.right, r.right) : r.right,
          bottom: view.bottom ? Math.min(view.bottom, r.bottom) : r.bottom};
      }
    }
    return view;
  }

  wrap.addEventListener("mouseenter", function () { state.hover = true; update(); });
  wrap.addEventListener("mouseleave", function () { state.hover = false; update(); });
  button.addEventListener("focus", function () { state.focus = true; update(); });
  button.addEventListener("blur", function () { state.focus = false; update(); });
  button.addEventListener("click", function (event) {
    // Inside a <label> (Smart Notes' options), a click must not reach its checkbox.
    event.preventDefault();
    if (event.stopPropagation) { event.stopPropagation(); }
    state.pinned = !state.pinned;
    if (!state.pinned) {
      // A second click closes it, though the pointer and the focus are still on it.
      state.hover = false;
      state.focus = false;
    }
    update();
  });
  return wrap;
}

/**
 * Give every element under `root` that says what a setting means in its `title` an ⓘ instead:
 * a static page's rows (Smart Notes' options) carry their explanation as a title, which only
 * a pointer can read. The title moves into the marker, put after the row's name
 * (`[data-info-name]`, else its first `b`), and leaves the row.
 * @param {!Element} root Where to look.
 * @param {string} selector The rows that carry an explanation in their title.
 */
function omniaInfoFromTitles(root, selector) {
  Array.prototype.forEach.call(root.querySelectorAll(selector), function (row) {
    var text = row.getAttribute("title") || "";
    if (!text) { return; }
    var name = row.querySelector("[data-info-name]") || row.querySelector("b");
    if (!name) { return; }
    row.removeAttribute("title");
    name.parentNode.insertBefore(omniaInfoMarker(name.textContent, text), name.nextSibling);
  });
}

/**
 * The section titles of a sectioned explanation, in both languages (as
 * `core/language/i18n/help.py`'s `Help.TITLES` writes them; a test keeps the two lists equal).
 * @const {!Array<string>}
 */
var OMNIA_INFO_TITLES = [
  "What it is", "What it's for", "Formula", "Example", "Details", "Watch out",  // i18n: keep
  "Là gì", "Để làm gì", "Công thức", "Ví dụ", "Chi tiết", "Lưu ý",  // i18n: keep
];

/**
 * Read a sectioned explanation: its first line a title, then only titles and "• " bullets,
 * every title with a bullet. Any other text is not sectioned.
 * @param {string} text The explanation.
 * @return {?Array<{title: string, bullets: !Array<string>}>} Its sections, or null.
 */
function omniaInfoSections(text) {
  var titles = {};
  OMNIA_INFO_TITLES.forEach(function (title) { titles[title.toLowerCase()] = true; });
  var isTitle = function (line) { return !!titles[line.replace(/\u2019/g, "'").toLowerCase()]; };
  var lines = String(text || "").split("\n").map(function (line) { return line.trim(); })
    .filter(function (line) { return !!line; });
  if (!lines.length || !isTitle(lines[0])) { return null; }
  var sections = [];
  for (var i = 0; i < lines.length; i++) {
    if (lines[i].charAt(0) === "\u2022") {
      sections[sections.length - 1].bullets.push(lines[i].slice(1).trim());
    } else if (isTitle(lines[i])) {
      sections.push({title: lines[i], bullets: []});
    } else {
      return null;
    }
  }
  for (var j = 0; j < sections.length; j++) {
    if (!sections[j].bullets.length) { return null; }
  }
  return sections;
}

/**
 * Put `text` into `parent`, ``code`` drawn as code: built as nodes, never parsed as markup.
 * @param {!Element} parent Where it goes.
 * @param {string} text One paragraph or bullet.
 */
function omniaInfoInline(parent, text) {
  // Odd parts are ``code``, even ones prose.
  String(text).split(/``([^`]+)``/).forEach(function (part, index) {
    if (!part) { return; }
    var node = document.createElement(index % 2 ? "code" : "span");
    node.textContent = part;
    parent.appendChild(node);
  });
}
