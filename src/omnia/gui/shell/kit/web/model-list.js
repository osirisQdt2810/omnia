/**
 * @fileoverview The model list: an endpoint card's model row in 🔑 Keys (popup-layer.js must
 * come before it).
 *
 * ONE button on the row's line says the model chosen ("Qwen3 4B · Installed · 2.5 GB") and opens
 * the endpoint's models as a list, a WAI-ARIA grid in a layer of its own on `document.body`
 * (`OmniaPopupLayer`): each row is the model and what it is — "Installed · 2.5 GB", or
 * "⬇ Download · 2.5 GB" for one not installed yet (an admin key) — and, on an installed one the
 * key may remove, a 🗑 Remove at the row's right edge (on one not installed, ⬇ Download): its
 * own hit zone (its own hover, its own tooltip "Remove · 2.5 GB"), never the row's. An ⓘ beside
 * a mark says more on hover (a Download's runtime and weights). Picking the row's label chooses the model; pressing the
 * 🗑 never does: the list closes and the row's action runs (the confirm that says what removing
 * it changes). Rows may be grouped (a family's sizes) and say more under the name.
 *
 * Every icon is an element of its own, then ONE space, then the word ("⬇ Download · 2.5 GB",
 * "🗑 Remove"): never glued. The 🗑's word hides when the list is narrow; its title and
 * aria-label keep it.
 *
 * Keys: ↓/↑ move between rows (a group's heading is skipped), →/← between a row's label and its
 * 🗑, Home/End, Enter or Space picks the row or runs its 🗑, a typed letter jumps to the next
 * row whose name starts with what was typed, Esc closes and gives the focus back to the button,
 * Tab closes. ES5 and self-contained.
 */

/**
 * @param {!Object} options {label: the list's name (its button's aria-label), empty: what the
 *     button says with nothing chosen, onSelect: function(row) a row's label was picked,
 *     onOpen: function() the list opened}.
 * @constructor
 */
function OmniaModelList(options) {
  var self = this;
  this.options = options || {};
  this.rows = [];
  this.current = "";
  this.element = document.createElement("div");
  this.element.className = "omnia-ml";
  this.button = document.createElement("button");
  this.button.type = "button";
  this.button.className = "omnia-ml-button";
  this.button.setAttribute("aria-haspopup", "grid");
  this.button.setAttribute("aria-expanded", "false");
  if (this.options.label) { this.button.setAttribute("aria-label", this.options.label); }
  this.shown = document.createElement("span");
  this.shown.className = "omnia-ml-value";
  var caret = document.createElement("span");
  caret.className = "omnia-ml-caret";
  caret.setAttribute("aria-hidden", "true");
  caret.textContent = "▾";
  this.button.appendChild(this.shown);
  this.button.appendChild(caret);
  this.element.appendChild(this.button);
  this.popup = new OmniaPopupLayer("omnia-ml-layer", this.element, this.button, function () {
    self.close(false);
  });
  this.grid = null;
  this.typed = "";
  this.typedAt = 0;
  this.button.addEventListener("click", function (event) {
    event.preventDefault();
    if (self.grid) { self.close(true); } else { self.open(); }
  });
  this.button.addEventListener("keydown", function (event) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      self.open();
    }
  });
  this.popup.element.addEventListener("keydown", function (event) { self.key(event); });
  this.update();
}

/**
 * The rows to offer, and the one chosen.
 * @param {!Array<!Object>} rows [{value, name, mark?: {icon?, text}, info?, note?, warn?,
 *     group?, disabled?, action?: {icon, word, title, run: function(row)}}]. ``info``: what an
 *     ⓘ beside the mark says on hover (a Download's parts).
 * @param {string} value The chosen row's value ("" for none).
 */
OmniaModelList.prototype.setRows = function (rows, value) {
  this.rows = rows || [];
  this.current = value || "";
  this.update();
  if (this.grid) { this.fill(); }
};

/** The chosen row's value ("" for none). */
OmniaModelList.prototype.value = function () {
  return this.current;
};

/** Let the button be used, or not (a job runs on the server, say), with why. */
OmniaModelList.prototype.setDisabled = function (disabled, title) {
  this.button.disabled = !!disabled;
  if (disabled) { this.close(false); }
  this.button.title = disabled && title ? title : this.shown.textContent;
};

/** The chosen row, or null. */
OmniaModelList.prototype.chosen = function () {
  var value = this.current;
  return this.rows.filter(function (row) { return row.value === value; })[0] || null;
};

/** Say the choice on the button: its name and what it is. */
OmniaModelList.prototype.update = function () {
  var row = this.chosen();
  var text = row ? [row.name, row.mark && row.mark.text].filter(Boolean).join(" · ")
    : (this.options.empty || "");
  this.shown.textContent = text;
  this.button.title = text;
};

/** Open the list, the focus on the chosen row (else the first). */
OmniaModelList.prototype.open = function () {
  var self = this;
  if (this.grid || this.button.disabled) { return; }
  this.popup.show(function () { self.close(false); });
  this.grid = document.createElement("div");
  this.grid.className = "omnia-ml-grid";
  this.grid.setAttribute("role", "grid");
  if (this.options.label) { this.grid.setAttribute("aria-label", this.options.label); }
  this.popup.element.appendChild(this.grid);
  this.fill();
  this.button.setAttribute("aria-expanded", "true");
  var cells = this.labels();
  var chosen = cells.filter(function (cell) { return cell._row.value === self.current; })[0];
  this.focus(chosen || cells[0] || null);
  if (this.options.onOpen) { this.options.onOpen(); }
};

/**
 * Close the list.
 * @param {boolean} refocus Give the focus back to the button (Esc, a pick).
 */
OmniaModelList.prototype.close = function (refocus) {
  if (!this.grid) { return; }
  this.popup.hide();
  this.grid = null;
  this.button.setAttribute("aria-expanded", "false");
  if (refocus && this.button.focus) { this.button.focus(); }
};

/** Draw the rows in the open grid, again (they changed while it was open). */
OmniaModelList.prototype.fill = function () {
  var self = this;
  var grid = this.grid;
  grid.textContent = "";
  var group = null;
  this.rows.forEach(function (row) {
    if ((row.group || "") !== (group || "")) {
      group = row.group || "";
      if (group) { grid.appendChild(self.heading(group)); }
    }
    grid.appendChild(self.line(row));
  });
  this.popup.place(grid);
};

/** A group's heading row (a family's sizes). */
OmniaModelList.prototype.heading = function (words) {
  var row = document.createElement("div");
  row.className = "omnia-ml-group";
  row.setAttribute("role", "row");
  var cell = document.createElement("div");
  cell.className = "omnia-ml-group-name";
  cell.setAttribute("role", "columnheader");
  cell.textContent = words;
  row.appendChild(cell);
  return row;
};

/** An icon of its own, then ONE space, then its words, in `parent`. */
OmniaModelList.prototype.iconAndWords = function (parent, icon, words, wordClass) {
  if (icon) {
    var mark = document.createElement("span");
    mark.className = "omnia-ml-icon";
    mark.setAttribute("aria-hidden", "true");
    mark.textContent = icon;
    parent.appendChild(mark);
    parent.appendChild(document.createTextNode(" "));
  }
  var text = document.createElement("span");
  text.className = wordClass;
  text.textContent = words;
  parent.appendChild(text);
};

/** One model's row: its label cell and, for an installed one, its 🗑 cell. */
OmniaModelList.prototype.line = function (row) {
  var self = this;
  var line = document.createElement("div");
  line.className = "omnia-ml-row" + (row.value === this.current ? " omnia-ml-on" : "");
  line.setAttribute("role", "row");
  line.setAttribute("aria-selected", row.value === this.current ? "true" : "false");
  var label = document.createElement("div");
  label.className = "omnia-ml-label";
  label.setAttribute("role", "gridcell");
  label.setAttribute("tabindex", "-1");
  label._row = row;
  if (row.disabled) { label.setAttribute("aria-disabled", "true"); }
  var name = document.createElement("span");
  name.className = "omnia-ml-name";
  name.textContent = row.name;
  label.appendChild(name);
  if (row.mark) {
    var mark = document.createElement("span");
    mark.className = "omnia-ml-mark";
    this.iconAndWords(mark, row.mark.icon, row.mark.text, "omnia-ml-mark-words");
    label.appendChild(mark);
  }
  if (row.info) {
    var info = document.createElement("span");
    info.className = "omnia-ml-info";
    info.textContent = "ⓘ";
    info.title = row.info;
    info.setAttribute("aria-label", row.info);
    label.appendChild(info);
  }
  [["note", "omnia-ml-note"], ["warn", "omnia-ml-warn"]].forEach(function (part) {
    if (row[part[0]]) {
      var words = document.createElement("span");
      words.className = part[1];
      words.textContent = row[part[0]];
      label.appendChild(words);
    }
  });
  label.addEventListener("click", function (event) {
    event.preventDefault();
    self.pick(label);
  });
  label.addEventListener("mouseover", function () { self.focus(label); });
  line.appendChild(label);
  if (row.action) {
    var cell = document.createElement("div");
    cell.className = "omnia-ml-action-cell";
    cell.setAttribute("role", "gridcell");
    var act = document.createElement("button");
    act.type = "button";
    act.className = "omnia-ml-action";
    act.setAttribute("tabindex", "-1");
    act.title = row.action.title || row.action.word || "";
    act.setAttribute("aria-label", act.title);
    act._row = row;
    this.iconAndWords(act, row.action.icon, row.action.word, "omnia-ml-action-word");
    act.addEventListener("click", function (event) {
      // Its own hit zone: never the row's pick.
      event.preventDefault();
      if (event.stopPropagation) { event.stopPropagation(); }
      self.act(act);
    });
    act.addEventListener("mouseover", function () { self.focus(act); });
    cell.appendChild(act);
    line.appendChild(cell);
  }
  return line;
};

/** Every row's label cell, in order. */
OmniaModelList.prototype.labels = function () {
  if (!this.grid) { return []; }
  return Array.prototype.slice.call(this.grid.querySelectorAll(".omnia-ml-label"));
};

/** Focus a cell (a label or a 🗑). */
OmniaModelList.prototype.focus = function (cell) {
  if (cell && cell.focus) { cell.focus(); }
};

/** A row's label was picked: it is the choice, unless it cannot be picked. */
OmniaModelList.prototype.pick = function (label) {
  var row = label._row;
  if (row.disabled) { return; }
  this.current = row.value;
  this.update();
  this.close(true);
  if (this.options.onSelect) { this.options.onSelect(row); }
};

/** A row's 🗑 was pressed: the list closes, then its action runs. */
OmniaModelList.prototype.act = function (button) {
  var row = button._row;
  this.close(true);
  row.action.run(row);
};

/** The list's keys (see the file's overview). */
OmniaModelList.prototype.key = function (event) {
  var cell = document.activeElement;
  if (!this.grid || !cell || !cell._row) { return; }
  var labels = this.labels();
  var label = cell.classList.contains("omnia-ml-label") ? cell
    : cell.parentNode.parentNode.querySelector(".omnia-ml-label");
  var at = labels.indexOf(label);
  var onAction = cell !== label;
  var key = event.key;
  var handled = true;
  var target = null;
  if (key === "ArrowDown" || key === "ArrowUp") {
    var next = labels[(at + (key === "ArrowDown" ? 1 : -1) + labels.length) % labels.length];
    target = onAction ? (this.actionOf(next) || next) : next;
  } else if (key === "Home" || key === "End") {
    target = labels[key === "Home" ? 0 : labels.length - 1];
  } else if (key === "ArrowRight") {
    target = this.actionOf(label);
    handled = !!target;
  } else if (key === "ArrowLeft") {
    target = onAction ? label : null;
    handled = onAction;
  } else if (key === "Enter" || key === " ") {
    if (onAction) { this.act(cell); } else { this.pick(label); }
  } else if (key === "Escape") {
    this.close(true);
  } else if (key === "Tab") {
    this.close(false);
    handled = false;
  } else if (key && key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
    target = this.typeahead(labels, at, key);
  } else {
    handled = false;
  }
  if (target) { this.focus(target); }
  if (handled) {
    event.preventDefault();
    // The page's own Esc (leave the pane) is not for a key the list used.
    if (event.stopPropagation) { event.stopPropagation(); }
  }
};

/** The 🗑 of `label`'s row, or null. */
OmniaModelList.prototype.actionOf = function (label) {
  return label ? label.parentNode.querySelector(".omnia-ml-action") : null;
};

/** The next row whose name starts with what was just typed, or null. */
OmniaModelList.prototype.typeahead = function (labels, at, key) {
  var now = new Date().getTime();
  this.typed = (now - this.typedAt > 700 ? "" : this.typed) + key.toLowerCase();
  this.typedAt = now;
  var typed = this.typed;
  for (var step = typed.length === 1 ? 1 : 0; step <= labels.length; step += 1) {
    var next = labels[(at + step + labels.length) % labels.length];
    if (String(next._row.name || "").toLowerCase().indexOf(typed) === 0) { return next; }
  }
  return null;
};
