/**
 * @fileoverview The cascading model menu: the compact layout of the two-source model picker
 * (model-source.js, which must come before it), for a model row of a feature's pane.
 *
 * ONE button on the row's line shows the choice ("builtin::faster_whisper · small.en",
 * "remote::gpu · qwen3", "Omnia's default — …") and opens a menu:
 *
 *   Omnia's default — what it resolves to now
 *   Builtin (on this computer) ▸ engine ▸ model
 *   Remote (an endpoint)       ▸ endpoint ▸ CPU | GPU ▸ model   (an endpoint with modes)
 *                              ▸ endpoint ▸ model               (any other)
 *
 * Each model shows where it runs as a badge (CPU/GPU), and what its catalog warns of ("not
 * recommended on CPU (slow)") in the warning colour. An endpoint of the learner's is asked for
 * its models only when its submenu opens: "Loading models…" while it answers, and, when it
 * cannot, why, with a Retry entry inside the submenu. An omnia-infer answers its models per
 * mode (ADR-067): its level is then CPU | GPU, a mode it cannot run shown disabled with its
 * reason. Nothing changes the choice but a pick. Once the page has saved a choice in a mode it
 * asks the endpoint to serve the model there (`picker.ensure()`), and what the endpoint answered
 * is said under the button (loading, or why it will not); a pick alone asks the server nothing.
 *
 * A WAI-ARIA menu button: the button has aria-haspopup/aria-expanded; each level is a `menu` of
 * `menuitem` (a level below, with aria-expanded) and `menuitemradio` (a choice, aria-checked)
 * entries, focused one at a time (roving focus). Keys: ↓/↑ (wrapping), Home/End, → or Enter
 * opens a level, ← or Esc closes one (Esc at the top closes the menu and gives the focus back to
 * the button), Enter/Space picks, a typed letter jumps to the next entry starting with what was
 * typed, Tab closes. The pointer opens a level by hovering it. A level opens beside its parent,
 * on the side with room.
 */

/**
 * @param {!OmniaModelChoice} choice The choice it draws.
 * @constructor
 */
function OmniaModelMenu(choice) {
  var self = this;
  this.choice = choice;
  this.element = document.createElement("div");
  this.element.className = "omnia-ms omnia-ms-compact omnia-mm";
  this.button = document.createElement("button");
  this.button.type = "button";
  this.button.className = "omnia-mm-button";
  this.button.setAttribute("aria-haspopup", "menu");
  this.button.setAttribute("aria-expanded", "false");
  this.shown = document.createElement("span");
  this.shown.className = "omnia-mm-value";
  var caret = document.createElement("span");
  caret.className = "omnia-mm-caret";
  caret.setAttribute("aria-hidden", "true");
  caret.textContent = "▾";
  this.button.appendChild(this.shown);
  this.button.appendChild(caret);
  this.element.appendChild(this.button);
  // What the endpoint answered a pick in a mode: loading it there, or why it will not.
  this.status = document.createElement("div");
  this.status.className = "omnia-mm-status";
  this.status.setAttribute("role", "status");
  this.status.hidden = true;
  this.element.appendChild(this.status);
  this.root = null;
  // The open models level of each provider, by id: filled again when its list comes.
  this.levels = {};
  this.typed = "";
  this.typedAt = 0;
  this.outside = function (event) {
    if (!self.element.contains(event.target)) { self.close(false); }
  };
  this.button.addEventListener("click", function (event) {
    event.preventDefault();
    if (self.root) { self.close(true); } else { self.open(false); }
  });
  this.button.addEventListener("keydown", function (event) {
    if (event.key === "ArrowDown" || event.key === "ArrowUp") {
      event.preventDefault();
      self.open(event.key === "ArrowUp");
    }
  });
  this.element.addEventListener("keydown", function (event) { self.key(event); });
  this.element.addEventListener("click", function (event) {
    var item = self.itemOf(event.target);
    if (item) {
      event.preventDefault();
      self.activate(item, false);
    }
  });
  this.element.addEventListener("mouseover", function (event) {
    var item = self.itemOf(event.target);
    if (item && !item.getAttribute("aria-disabled")) { self.hover(item); }
  });
  choice.heard = function (provider) { self.heard(provider); };
  this.update();
}

/** Say the choice on the button. */
OmniaModelMenu.prototype.update = function () {
  var text = this.choice.summary();
  this.shown.textContent = text;
  this.button.title = text;
};

/** The menu entry `node` is in (or is), or null. */
OmniaModelMenu.prototype.itemOf = function (node) {
  for (; node && node !== this.element; node = node.parentNode) {
    if (node.classList && node.classList.contains("omnia-mm-item")) { return node; }
  }
  return null;
};

/** Open the menu, the focus on the entry on the path to the choice (or the last, `atEnd`). */
OmniaModelMenu.prototype.open = function (atEnd) {
  if (this.root) { return; }
  this.root = this.level(this.element, null, this.rootEntries());
  this.button.setAttribute("aria-expanded", "true");
  this.raise(true);
  document.addEventListener("mousedown", this.outside, true);
  var items = this.items(this.root);
  this.focus(atEnd ? items[items.length - 1] : (this.checkedIn(this.root) || items[0]));
};

/**
 * Close the menu.
 * @param {boolean} refocus Give the focus back to the button (a close the menu itself caused:
 *     Esc, a pick); a click elsewhere leaves it where it went.
 */
OmniaModelMenu.prototype.close = function (refocus) {
  if (!this.root) { return; }
  this.element.removeChild(this.root);
  this.root = null;
  this.levels = {};
  this.button.setAttribute("aria-expanded", "false");
  this.raise(false);
  document.removeEventListener("mousedown", this.outside, true);
  if (refocus && this.button.focus) { this.button.focus(); }
};

/**
 * Lift the settings row holding the open menu above the rows after it (each row isolates),
 * with a class of its own so the row's ⓘ closing cannot drop it under an open menu.
 */
OmniaModelMenu.prototype.raise = function (on) {
  for (var node = this.element.parentNode; node && node.classList; node = node.parentNode) {
    if (node.classList.contains("omnia-field")) {
      node.classList.toggle("omnia-raised-menu", on);
      return;
    }
  }
};

/** The top level: Omnia's default, Builtin ▸, Remote ▸. */
OmniaModelMenu.prototype.rootEntries = function () {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var state = choice.state;
  var entries = [];
  if (choice.inherit) {
    entries.push({label: choice.inherit.label || labels.inherit, checked: state.source === "inherit",
      pick: {source: "inherit", provider: "", model: ""}});
  }
  if (choice.lists.builtin.length) {
    entries.push({label: labels.builtin, on: state.source === "builtin",
      sub: function () { return self.providerEntries("builtin"); }});
  }
  entries.push({label: labels.remote, on: state.source === "remote",
    sub: function () { return self.providerEntries("remote"); }});
  return entries;
};

/** A source's providers: each a level of its models (an endpoint's mode beside its name). */
OmniaModelMenu.prototype.providerEntries = function (source) {
  var self = this;
  var choice = this.choice;
  var providers = choice.lists[source];
  if (!providers.length) {
    return [{label: choice.labels.no_endpoint, disabled: true}];
  }
  return providers.map(function (provider) {
    var on = choice.state.source !== "inherit" && choice.state.provider === provider.id;
    if (source === "builtin" && !choice.models(provider).length) {
      // An engine that names no model of its own is one pick.
      return {label: provider.label, note: provider.note || "", checked: on,
        pick: {source: source, provider: provider.id, model: ""}};
    }
    return {label: provider.label, on: on, provider: provider.id,
      sub: function () { return self.modelEntries(provider); }};
  });
};

/** An endpoint with modes: CPU | GPU, each a level of that mode's models; a mode it cannot run
 * disabled, with its reason. */
OmniaModelMenu.prototype.modeEntries = function (provider) {
  var self = this;
  var choice = this.choice;
  var on = choice.state.source === "remote" && choice.state.provider === provider.id;
  return choice.modes(provider).map(function (mode) {
    if (!mode.supported) {
      return {label: mode.label, note: mode.reason || "", disabled: true};
    }
    return {label: mode.label, on: on && choice.state.mode === mode.id,
      sub: function () { return self.modelEntries(provider, mode.id); }};
  });
};

/** A provider's models (of `mode`, for an endpoint with modes); for an endpoint, its list
 * asked for now, and while it comes or after it failed, an entry that says so (with Retry).
 * Once an endpoint has answered with modes, its level is CPU | GPU instead. */
OmniaModelMenu.prototype.modelEntries = function (provider, mode) {
  var choice = this.choice;
  var labels = choice.labels;
  var source = choice.sourceOf(provider.id);
  var answer = choice.load(provider);
  if (!mode && choice.modes(provider).length) {
    return this.modeEntries(provider);
  }
  var models = choice.models(provider, mode || "");
  var on = choice.state.source === source && choice.state.provider === provider.id &&
    (!mode || choice.state.mode === mode);
  var entries = models.map(function (m) {
    return {label: m.name || m.label, badge: m.runs_on || "", note: m.note || "", warn: m.warn || "",
      checked: on && choice.state.model === m.value,
      pick: {source: source, provider: provider.id, model: m.value, mode: mode || ""}};
  });
  if (mode) {
    // A mode's level: its list came with the modes; a mode the server runs but has no model
    // of this kind for says so rather than opening empty.
    return entries.length ? entries
      : [{label: choice.modeEmpty(mode), disabled: true}];
  }
  if (!models.length && !provider.live && !answer) {
    // A provider that names no model of its own: its default (or why there is nothing to pick,
    // for a voice-less engine).
    entries.push(provider.note ? {label: provider.note, disabled: true}
      : {label: labels.model_default, checked: on, pick: {source: source, provider: provider.id, model: ""}});
  }
  if (answer && answer.loading) {
    entries.push({label: labels.loading, disabled: true, busy: true});
  } else if (choice.failed(answer)) {
    entries.push({label: answer.error || "", note: answer.hint || "", disabled: true, error: true});
    entries.push({label: labels.retry, retry: provider});
  } else if (provider.live && !answer && !models.length) {
    entries.push({label: labels.no_loader, disabled: true});
  }
  return entries;
};

/**
 * Draw one level of `entries` into `parent` (the menu box, or the entry it opens from).
 * @return {!Element} The level.
 */
OmniaModelMenu.prototype.level = function (parent, from, entries) {
  var box = document.createElement("div");
  box.className = from ? "omnia-mm-menu omnia-mm-sub" : "omnia-mm-menu";
  if (!entries.some(function (entry) { return entry.sub; })) {
    // The last level (a provider's models) may be long: it scrolls. A level with levels inside
    // must not, or it would clip them.
    box.classList.add("omnia-mm-leaf");
  }
  box.setAttribute("role", "menu");
  if (from) { box.setAttribute("aria-label", from._label); }
  this.fillLevel(box, entries);
  parent.appendChild(box);
  this.place(box, from);
  return box;
};

/** Put `entries` in a level, replacing what it held. */
OmniaModelMenu.prototype.fillLevel = function (box, entries) {
  var self = this;
  box.textContent = "";
  entries.forEach(function (entry) { box.appendChild(self.entry(entry)); });
};

/** One entry of a level. */
OmniaModelMenu.prototype.entry = function (entry) {
  var item = document.createElement("div");
  item.className = "omnia-mm-item";
  item.setAttribute("tabindex", "-1");
  item._entry = entry;
  item._label = String(entry.label || "");
  var line = document.createElement("span");
  line.className = "omnia-mm-line";
  var mark = document.createElement("span");
  mark.className = "omnia-mm-mark";
  mark.setAttribute("aria-hidden", "true");
  mark.textContent = entry.checked ? "✓" : (entry.on ? "•" : "");
  line.appendChild(mark);
  var name = document.createElement("span");
  name.className = "omnia-mm-name";
  name.textContent = item._label;
  line.appendChild(name);
  if (entry.badge) {
    var badge = document.createElement("span");
    badge.className = "omnia-mm-badge";
    badge.textContent = entry.badge;
    line.appendChild(badge);
  }
  if (entry.sub) {
    var arrow = document.createElement("span");
    arrow.className = "omnia-mm-arrow";
    arrow.setAttribute("aria-hidden", "true");
    arrow.textContent = "▸";
    line.appendChild(arrow);
  }
  item.appendChild(line);
  [["note", "omnia-mm-note"], ["warn", "omnia-mm-warn"]].forEach(function (part) {
    if (entry[part[0]]) {
      var words = document.createElement("span");
      words.className = part[1];
      words.textContent = entry[part[0]];
      item.appendChild(words);
    }
  });
  if (entry.sub) {
    item.setAttribute("role", "menuitem");
    item.setAttribute("aria-haspopup", "menu");
    item.setAttribute("aria-expanded", "false");
  } else if (entry.pick) {
    item.setAttribute("role", "menuitemradio");
    item.setAttribute("aria-checked", entry.checked ? "true" : "false");
  } else {
    item.setAttribute("role", "menuitem");
  }
  if (entry.disabled) { item.setAttribute("aria-disabled", "true"); }
  if (entry.on || entry.checked) { item.classList.add("omnia-mm-on"); }
  if (entry.error) { item.classList.add("omnia-mm-error"); }
  if (entry.busy) { item.classList.add("omnia-mm-busy"); }
  if (entry.retry) { item.classList.add("omnia-mm-retry"); }
  return item;
};

/**
 * Put a level where it can be read whole inside the area that would clip it (the page's
 * scrolling pane, else the window): beside the entry it opens from, to the left first (the
 * button sits at the right of its row), else to the right, else under that entry; upwards
 * when it would run past the area's foot. The first level opens under the button, or above it
 * near the foot.
 */
OmniaModelMenu.prototype.place = function (box, from) {
  if (!box.getBoundingClientRect) { return; }
  var area = this.area();
  var rect = box.getBoundingClientRect();
  if (from && rect.left < area.left) {
    box.classList.add("omnia-mm-right");
    rect = box.getBoundingClientRect();
    if (rect.right > area.right) {
      box.classList.remove("omnia-mm-right");
      box.classList.add("omnia-mm-below");
      rect = box.getBoundingClientRect();
    }
  }
  if (area.bottom && rect.bottom > area.bottom && rect.top - rect.height > area.top) {
    box.classList.add("omnia-mm-up");
  }
};

/** The rectangle that clips the menu: the nearest scrolling ancestor's, inside the window. */
OmniaModelMenu.prototype.area = function () {
  var view = {left: 0, top: 0, right: window.innerWidth || 0, bottom: window.innerHeight || 0};
  for (var node = this.element.parentNode; node && node.nodeType === 1; node = node.parentNode) {
    var style = window.getComputedStyle ? window.getComputedStyle(node) : null;
    if (style && style.overflowX !== "visible") {
      var rect = node.getBoundingClientRect();
      return {left: Math.max(view.left, rect.left), top: Math.max(view.top, rect.top),
        right: Math.min(view.right, rect.right), bottom: Math.min(view.bottom, rect.bottom)};
    }
  }
  return view;
};

/** The children of `node` with class `cls`, in order. */
OmniaModelMenu.prototype.childrenOf = function (node, cls) {
  return Array.prototype.filter.call(node.children, function (n) { return n.classList.contains(cls); });
};

/** The entries of a level, in order. */
OmniaModelMenu.prototype.items = function (box) {
  return this.childrenOf(box, "omnia-mm-item");
};

/** The entry on the path to the choice in a level, or null. */
OmniaModelMenu.prototype.checkedIn = function (box) {
  return this.items(box).filter(function (n) { return n.classList.contains("omnia-mm-on"); })[0] || null;
};

/** The level an entry's own submenu is, or null when it is closed. */
OmniaModelMenu.prototype.subOf = function (item) {
  return this.childrenOf(item, "omnia-mm-sub")[0] || null;
};

/** Focus an entry. */
OmniaModelMenu.prototype.focus = function (item) {
  if (item && item.focus) { item.focus(); }
};

/** Open `item`'s level (closing its siblings'); with `enter`, focus its first entry. */
OmniaModelMenu.prototype.expand = function (item, enter) {
  var self = this;
  var entry = item._entry;
  if (!entry.sub) { return; }
  this.items(item.parentNode).forEach(function (other) { if (other !== item) { self.collapse(other); } });
  var box = this.subOf(item);
  if (!box) {
    box = this.level(item, item, entry.sub());
    item.setAttribute("aria-expanded", "true");
    if (entry.provider) { this.levels[entry.provider] = {box: box, item: item}; }
  }
  if (enter) {
    var items = this.items(box);
    this.focus(this.checkedIn(box) || items[0]);
  }
};

/** Close `item`'s level, if it is open. */
OmniaModelMenu.prototype.collapse = function (item) {
  var box = this.subOf(item);
  if (!box) { return; }
  item.removeChild(box);
  item.setAttribute("aria-expanded", "false");
  var entry = item._entry;
  if (entry.provider && this.levels[entry.provider] && this.levels[entry.provider].item === item) {
    delete this.levels[entry.provider];
  }
};

/** The pointer is over `item`: its level opens, its siblings' close. */
OmniaModelMenu.prototype.hover = function (item) {
  var self = this;
  // The entry under the pointer is the one the keys go on from: one highlight for both.
  this.focus(item);
  if (item._entry.sub) {
    this.expand(item, false);
  } else {
    this.items(item.parentNode).forEach(function (other) { self.collapse(other); });
  }
};

/** Enter, Space or a click on `item`: pick it, open its level, or ask again. */
OmniaModelMenu.prototype.activate = function (item, byKey) {
  var entry = item._entry;
  if (entry.disabled) { return; }
  if (entry.sub) {
    if (byKey || !this.subOf(item)) { this.expand(item, true); }
    return;
  }
  if (entry.retry) {
    this.choice.ask(entry.retry, true);
    this.refill(entry.retry.id);
    return;
  }
  if (entry.pick) {
    var pick = entry.pick;
    var before = this.choice.value();
    this.choice.choose(pick.source, pick.provider, pick.model, pick.mode);
    this.update();
    this.close(true);
    var after = this.choice.value();
    if (before.provider !== after.provider || before.model !== after.model ||
        before.mode !== after.mode || pick.source === "inherit") {
      this.say(null);  // what was said was about the choice before this one
      this.choice.told();
    }
  }
};

/** Say under the button what the endpoint answered a pick in a mode; null clears it. */
OmniaModelMenu.prototype.say = function (answer) {
  var words = (answer && answer.ensured !== "ok" && answer.message) || "";
  this.status.textContent = words;
  this.status.hidden = !words;
  this.status.classList.toggle("omnia-mm-status-error", !!answer && answer.ensured === "refused");
};

/** Draw a provider's open models level again (its list came, or is asked for again), keeping
 * the focus inside it: an endpoint with modes becomes its CPU | GPU level. */
OmniaModelMenu.prototype.refill = function (id) {
  var open = this.levels[id];
  if (!open) { return; }
  var provider = this.choice.find(id);
  var focused = document.activeElement;
  var had = !!focused && open.box.contains(focused);
  var entries = this.modelEntries(provider);
  this.fillLevel(open.box, entries);
  // A level with levels inside must not scroll (it would clip them).
  open.box.classList.toggle("omnia-mm-leaf", !entries.some(function (entry) { return entry.sub; }));
  if (had) {
    var items = this.items(open.box);
    this.focus(this.checkedIn(open.box) || items.filter(function (n) {
      return !n.getAttribute("aria-disabled");
    })[0] || items[0]);
  }
};

/** An endpoint's answer came: its open level fills in, and the button says the choice. */
OmniaModelMenu.prototype.heard = function (provider) {
  this.update();
  this.refill(provider.id);
};

/** The menu's keys (see the file's overview). */
OmniaModelMenu.prototype.key = function (event) {
  var item = this.itemOf(event.target);
  if (!item || !this.root) { return; }
  var box = item.parentNode;
  var items = this.items(box);
  var at = items.indexOf(item);
  var parentItem = box === this.root ? null : box.parentNode;
  var key = event.key;
  var handled = true;
  if (key === "ArrowDown") {
    this.focus(items[(at + 1) % items.length]);
  } else if (key === "ArrowUp") {
    this.focus(items[(at - 1 + items.length) % items.length]);
  } else if (key === "Home") {
    this.focus(items[0]);
  } else if (key === "End") {
    this.focus(items[items.length - 1]);
  } else if (key === "ArrowRight") {
    if (item._entry.sub) {
      this.expand(item, true);
    } else {
      handled = false;  // nothing to open: the key is not the menu's
    }
  } else if (key === "ArrowLeft" || key === "Escape") {
    if (parentItem) {
      this.collapse(parentItem);
      this.focus(parentItem);
    } else if (key === "Escape") {
      this.close(true);
    }
  } else if (key === "Enter" || key === " ") {
    this.activate(item, true);
  } else if (key === "Tab") {
    this.close(false);
    handled = false;
  } else if (key && key.length === 1 && !event.ctrlKey && !event.metaKey && !event.altKey) {
    this.typeahead(items, at, key);
  } else {
    handled = false;
  }
  if (handled) {
    event.preventDefault();
    // The page's own Esc (leave the pane) is not for a key the menu used.
    if (event.stopPropagation) { event.stopPropagation(); }
  }
};

/** Jump to the next entry of the level whose name starts with what was just typed. */
OmniaModelMenu.prototype.typeahead = function (items, at, key) {
  var now = new Date().getTime();
  this.typed = (now - this.typedAt > 700 ? "" : this.typed) + key.toLowerCase();
  this.typedAt = now;
  var typed = this.typed;
  // The same letter again moves on to the next entry with it, as a native list does.
  var repeat = typed.length > 1 && typed.split("").every(function (c) { return c === typed[0]; });
  var wanted = repeat ? typed[0] : typed;
  for (var step = 1; step <= items.length; step += 1) {
    var next = items[(at + (repeat || typed.length === 1 ? step : step - 1) + items.length) % items.length];
    if (next._label.toLowerCase().replace(/^\s+/, "").indexOf(wanted) === 0) {
      this.focus(next);
      return;
    }
  }
};
