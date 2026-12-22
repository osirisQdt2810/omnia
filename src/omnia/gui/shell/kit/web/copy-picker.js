/**
 * @fileoverview "Copy to…": a popover listing where a note type's (or a card's) settings can be
 * copied, each place with whether it has its own already. Picking one without its own copies at
 * once; one with its own first turns its row into "Replace …?" with Replace and Cancel. Shared
 * by the settings window's Note types popover (shell/settings/web/06-note-types.js) and a page
 * that keeps its own note type list (Memory Stages), so Copy to reads and acts the same in both.
 *
 * Drawn in a popup layer of its own (popup-layer.js, which must come before it): one picker is
 * open at a time on the page. The page sends the copy (`copy`) and answers the picker: `ask`
 * when the place turned out to have its own, `close` once copied. ES5 and worded by the page:
 * nothing here is English.
 */

/**
 * Open the picker under `anchor`.
 * @param {!Element} anchor The button it opens from (a click on it is not "outside").
 * @param {{title: string, targets: !Array<{label: string, card: (string|undefined),
 *     stored: boolean}>, words: {dialog: string, search: string, searchLabel: string,
 *     empty: string, stored: string, fresh: string, ask: function(string): string,
 *     replace: string, cancel: string}, copy: function(!Object, boolean, !OmniaCopyPicker),
 *     onClose: (function()|undefined)}} options What it lists and says, what a pick does
 *     (`copy(target, replace, picker)`: `replace` when the learner said Replace), and who is
 *     told it closed.
 * @constructor
 */
function OmniaCopyPicker(anchor, options) {
  var self = this;
  this.anchor = anchor;
  this.options = options;
  this.words = options.words;
  // Each place's row, index for index with `options.targets`.
  this.rows = [];
  this.layer = new OmniaPopupLayer("omnia-nt-layer", anchor, anchor, function () {
    self.close();
  });
  this.layer.show(function () { self.close(); });
  anchor.setAttribute("aria-expanded", "true");
  this.draw();
}

/** Make an element with a class and words. */
OmniaCopyPicker.prototype.make = function (tag, cls, text) {
  var node = document.createElement(tag);
  if (cls) { node.className = cls; }
  if (text !== undefined && text !== null) { node.textContent = String(text); }
  return node;
};

/** Whether the picker is on the page. */
OmniaCopyPicker.prototype.isOpen = function () {
  return this.layer.isShown();
};

/** Take the picker off the page (once: a second call does nothing). */
OmniaCopyPicker.prototype.close = function () {
  if (!this.layer.isShown()) { return; }
  this.layer.hide();
  this.anchor.setAttribute("aria-expanded", "false");
  if (this.options.onClose) { this.options.onClose(); }
};

/** Draw the popover: its title, a search over many places, and a row per place. */
OmniaCopyPicker.prototype.draw = function () {
  var self = this;
  var words = this.words;
  var targets = this.options.targets || [];
  var box = this.make("div", "omnia-nt-pop omnia-nt-copy-pop");
  box.setAttribute("role", "dialog");
  box.setAttribute("aria-label", words.dialog);
  box.appendChild(this.make("div", "omnia-nt-pop-title", this.options.title));
  var list = this.make("div", "omnia-nt-list");
  if (targets.length > 6) {
    var search = document.createElement("input");
    search.type = "search";
    search.className = "omnia-input omnia-nt-search";
    search.placeholder = words.search;
    search.setAttribute("aria-label", words.searchLabel);
    search.addEventListener("input", function () {
      var needle = search.value.trim().toLowerCase();
      Array.prototype.forEach.call(list.children, function (row) {
        row.hidden = !!needle &&
          String(row.getAttribute("data-name") || "").toLowerCase().indexOf(needle) < 0;
      });
    });
    box.appendChild(search);
  }
  this.rows = targets.map(function (target) {
    var row = self.row(target);
    list.appendChild(row);
    return row;
  });
  if (!targets.length) {
    list.appendChild(this.make("p", "omnia-nt-empty", words.empty));
  }
  box.appendChild(list);
  this.layer.element.appendChild(box);
  this.layer.place(box);
};

/**
 * One place: its name, and whether it has its own (a copy replaces it, so a pick asks first).
 * A button to the keyboard too: reached with Tab, picked with Enter or Space.
 * @param {{label: string, card: (string|undefined), stored: boolean}} target
 * @return {!Element}
 */
OmniaCopyPicker.prototype.row = function (target) {
  var self = this;
  var node = this.make("div", target.card ? "omnia-nt-row omnia-nt-row--card" : "omnia-nt-row");
  node.setAttribute("data-name", target.label);
  node.setAttribute("data-opens", "true");
  var text = this.make("div", "omnia-nt-row-text");
  text.appendChild(this.make("span", "omnia-nt-row-name", target.label));
  text.appendChild(this.make("span", "omnia-nt-row-note",
    target.stored ? this.words.stored : this.words.fresh));
  node.appendChild(text);
  node.setAttribute("role", "button");
  node.setAttribute("tabindex", "0");
  var pick = function () {
    if (node.getAttribute("data-asking") === "true") { return; }
    if (target.stored) {
      self.ask(target);
    } else {
      self.options.copy(target, false, self);
    }
  };
  node.addEventListener("click", pick);
  node.addEventListener("keydown", function (ev) {
    // Only the row's own key: Enter on its Replace or Cancel is theirs.
    if (ev.target === node && (ev.key === "Enter" || ev.key === " ")) {
      ev.preventDefault();
      pick();
    }
  });
  return node;
};

/**
 * Turn `target`'s row into the question "Replace …?", with Replace and Cancel (the place
 * turned out to have its own: the page asks this on its `copy` answer too).
 * @param {!Object} target One of the picker's targets.
 */
OmniaCopyPicker.prototype.ask = function (target) {
  var self = this;
  var node = this.rows[(this.options.targets || []).indexOf(target)];
  if (!node || node.getAttribute("data-asking") === "true") { return; }
  node.setAttribute("data-asking", "true");
  var kept = Array.prototype.slice.call(node.children);
  node.textContent = "";
  var text = this.make("div", "omnia-nt-row-text");
  text.appendChild(this.make("span", "omnia-nt-row-name omnia-nt-replace-question",
    this.words.ask(target.label)));
  node.appendChild(text);
  var yes = this.make("button", "omnia-nt-btn omnia-nt-btn-primary omnia-nt-replace",
    this.words.replace);
  yes.type = "button";
  yes.addEventListener("click", function (ev) {
    ev.stopPropagation();
    self.options.copy(target, true, self);
  });
  var no = this.make("button", "omnia-nt-btn omnia-nt-replace-cancel", this.words.cancel);
  no.type = "button";
  no.addEventListener("click", function (ev) {
    ev.stopPropagation();
    node.textContent = "";
    kept.forEach(function (child) { node.appendChild(child); });
    node.removeAttribute("data-asking");
  });
  node.appendChild(yes);
  node.appendChild(no);
  if (yes.focus) { yes.focus(); }
};
