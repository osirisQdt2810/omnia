/**
 * @fileoverview The choice menu: one styled dropdown for a page drawn in a pane's frame, where
 * a native `<select>` would be drawn by the OS, white in the dark theme. It looks like the model
 * picker's button (`model-menu.css`: Omnia's tokens in both themes, a rounded border, the ▾
 * chevron) and opens one level of entries in a popup layer (`popup-layer.js`, which must come
 * before it). An entry may be indented under the one before it (a card type under its note
 * type).
 *
 * A WAI-ARIA menu button: the button has aria-haspopup/aria-expanded; the level is a `menu` of
 * `menuitemradio` entries (aria-checked), focused one at a time. Keys: ↓/↑ (wrapping),
 * Home/End, Enter/Space picks, Esc closes and gives the focus back to the button, Tab closes.
 * The pointer focuses an entry by hovering it; a click picks it.
 *
 * ES5 and self-contained, like the popup layer it draws in.
 */

/**
 * @param {string} label What the button is called (its accessible name).
 * @param {function(!Object)} onPick Called with the entry picked (`{key, label, indent}`).
 * @constructor
 */
function OmniaChoiceMenu(label, onPick) {
  var self = this;
  this.onPick = onPick;
  this.entries = [];
  this.chosen = "";
  this.element = document.createElement("div");
  this.element.className = "omnia-mm omnia-cm";
  this.button = document.createElement("button");
  this.button.type = "button";
  this.button.className = "omnia-mm-button";
  this.button.setAttribute("aria-haspopup", "menu");
  this.button.setAttribute("aria-expanded", "false");
  this.button.setAttribute("aria-label", label);
  this.shown = document.createElement("span");
  this.shown.className = "omnia-mm-value";
  var caret = document.createElement("span");
  caret.className = "omnia-mm-caret";
  caret.setAttribute("aria-hidden", "true");
  caret.textContent = "▾";
  this.button.appendChild(this.shown);
  this.button.appendChild(caret);
  this.element.appendChild(this.button);
  this.popup = new OmniaPopupLayer("omnia-mm-layer", this.element, this.button, function () {
    self.close(false);
  });
  this.menu = null;
  this.button.addEventListener("click", function (event) {
    event.preventDefault();
    if (self.menu) { self.close(true); } else { self.open(false); }
  });
  this.button.addEventListener("keydown", function (event) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      self.open(event.key === "ArrowUp");
    }
  });
  var layer = this.popup.element;
  layer.addEventListener("keydown", function (event) { self.key(event); });
  layer.addEventListener("click", function (event) {
    var item = self.itemOf(event.target);
    if (item) {
      event.preventDefault();
      self.pick(item);
    }
  });
  layer.addEventListener("mouseover", function (event) {
    var item = self.itemOf(event.target);
    if (item) { self.focus(item); }
  });
}

/**
 * The entries to offer, and the one chosen now.
 * @param {!Array<!Object>} entries `{key, label, indent}` each; `indent` puts it under the last.
 * @param {string} chosen The key of the entry chosen.
 */
OmniaChoiceMenu.prototype.set = function (entries, chosen) {
  this.entries = entries || [];
  this.chosen = chosen || "";
  var current = this.entries.filter(function (e) { return e.key === chosen; })[0];
  var text = current ? current.label : "";
  this.shown.textContent = text;
  this.button.title = text;
  if (this.menu) { this.close(false); }
};

/** Open the level, the focus on the chosen entry (or the last, `atEnd`). */
OmniaChoiceMenu.prototype.open = function (atEnd) {
  var self = this;
  if (this.menu) { return; }
  this.popup.show(function () { self.close(false); });
  var menu = document.createElement("div");
  menu.className = "omnia-mm-menu omnia-mm-leaf";
  menu.setAttribute("role", "menu");
  // As wide as the button at least: the level opens right under it.
  if (this.button.offsetWidth) { menu.style.minWidth = this.button.offsetWidth + "px"; }
  this.entries.forEach(function (entry, index) {
    var item = document.createElement("div");
    var on = entry.key === self.chosen;
    item.className = "omnia-mm-item" + (on ? " omnia-mm-on" : "") +
      (entry.indent ? " omnia-cm-indent" : "");
    item.setAttribute("role", "menuitemradio");
    item.setAttribute("aria-checked", String(on));
    item.setAttribute("tabindex", "-1");
    item.setAttribute("data-index", String(index));
    var line = document.createElement("div");
    line.className = "omnia-mm-line";
    var mark = document.createElement("span");
    mark.className = "omnia-mm-mark";
    mark.setAttribute("aria-hidden", "true");
    mark.textContent = on ? "✓" : "";
    var name = document.createElement("span");
    name.className = "omnia-mm-name";
    name.textContent = entry.label;
    line.appendChild(mark);
    line.appendChild(name);
    item.appendChild(line);
    menu.appendChild(item);
  });
  this.popup.element.appendChild(menu);
  this.popup.place(menu);
  this.menu = menu;
  this.button.setAttribute("aria-expanded", "true");
  var items = this.items();
  var checked = items.filter(function (i) { return i.getAttribute("aria-checked") === "true"; })[0];
  this.focus(atEnd ? items[items.length - 1] : (checked || items[0]));
};

/**
 * Close the level.
 * @param {boolean} refocus Give the focus back to the button (Esc, a pick).
 */
OmniaChoiceMenu.prototype.close = function (refocus) {
  if (!this.menu) { return; }
  this.popup.hide();
  this.menu = null;
  this.button.setAttribute("aria-expanded", "false");
  if (refocus && this.button.focus) { this.button.focus(); }
};

/** The level's entries, in order. */
OmniaChoiceMenu.prototype.items = function () {
  return this.menu ? Array.prototype.slice.call(this.menu.children) : [];
};

/** The entry `node` is in (or is), or null. */
OmniaChoiceMenu.prototype.itemOf = function (node) {
  for (; node && node !== this.popup.element; node = node.parentNode) {
    if (node.classList && node.classList.contains("omnia-mm-item")) { return node; }
  }
  return null;
};

/** Focus `item` (the one Enter picks). */
OmniaChoiceMenu.prototype.focus = function (item) {
  if (item && item.focus) { item.focus(); }
  this.focused = item || null;
};

/** Pick `item`: close, and tell the page when it is another entry. */
OmniaChoiceMenu.prototype.pick = function (item) {
  var entry = this.entries[Number(item.getAttribute("data-index"))];
  this.close(true);
  if (entry && entry.key !== this.chosen) { this.onPick(entry); }
};

/** A key pressed in the open level. */
OmniaChoiceMenu.prototype.key = function (event) {
  var items = this.items();
  var at = items.indexOf(this.focused);
  var to = -1;
  if (event.key === "ArrowDown") { to = (at + 1) % items.length; }
  else if (event.key === "ArrowUp") { to = (at - 1 + items.length) % items.length; }
  else if (event.key === "Home") { to = 0; }
  else if (event.key === "End") { to = items.length - 1; }
  else if (event.key === "Enter" || event.key === " ") {
    event.preventDefault();
    if (this.focused) { this.pick(this.focused); }
    return;
  } else if (event.key === "Escape") {
    event.preventDefault();
    this.close(true);
    return;
  } else if (event.key === "Tab") {
    this.close(false);
    return;
  }
  if (to >= 0 && items.length) {
    event.preventDefault();
    this.focus(items[to]);
  }
};
