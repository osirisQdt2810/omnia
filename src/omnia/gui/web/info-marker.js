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
 * - ``code`` in the text is drawn as code, a blank line starts a paragraph.
 *
 * ES5 and self-contained; the page's `t()` (gui/web/i18n.js) gives its one sentence.
 */

/**
 * Build the ⓘ for a setting.
 * @param {string} name The setting's name, as its row shows it.
 * @param {string} text What it means (paragraphs separated by a blank line).
 * @return {!Element} The marker: a span holding its button and its tooltip.
 */
function omniaInfoMarker(name, text) {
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
  String(text || "").split(/\n\s*\n/).forEach(function (paragraph) {
    if (!paragraph.trim()) { return; }
    var block = document.createElement("span");
    block.className = "omnia-im-para";
    // Odd parts are ``code``, even ones prose: built as nodes, never parsed as markup.
    paragraph.trim().split(/``([^`]+)``/).forEach(function (part, index) {
      if (!part) { return; }
      var node = document.createElement(index % 2 ? "code" : "span");
      node.textContent = part;
      block.appendChild(node);
    });
    pop.appendChild(block);
  });
  button.setAttribute("aria-controls", pop.id);
  wrap.appendChild(button);
  wrap.appendChild(pop);

  var state = {hover: false, focus: false, pinned: false};

  function outside(event) {
    if (!wrap.contains(event.target)) {
      state.pinned = false;
      update();
    }
  }

  /** Esc anywhere closes an open tooltip (a pinned one may have lost the focus long ago);
   * the key is spent on it, not left for the page. */
  function escape(event) {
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

  /** Lift the settings row it is in above the rows after it (each row isolates). */
  function raise(on) {
    for (var node = wrap.parentNode; node && node.classList; node = node.parentNode) {
      if (node.classList.contains("omnia-field")) {
        node.classList.toggle("omnia-raised", on);
        return;
      }
    }
  }

  /** Under the marker, leftwards when it would run past the right edge, above near the foot. */
  function place() {
    pop.classList.remove("omnia-im-pop-end", "omnia-im-pop-up");
    if (!pop.getBoundingClientRect) { return; }
    var rect = pop.getBoundingClientRect();
    var width = window.innerWidth || 0;
    var height = window.innerHeight || 0;
    if (width && rect.right > width - 8) { pop.classList.add("omnia-im-pop-end"); }
    if (height && rect.bottom > height - 8 && rect.top - rect.height > 8) {
      pop.classList.add("omnia-im-pop-up");
    }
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
