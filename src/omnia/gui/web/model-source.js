/**
 * @fileoverview The two-source model picker: a builtin engine's model, or a remote endpoint's;
 * and, where a choice may be left to Omnia, Omnia's default.
 *
 * One control for every place a model is chosen (the AI settings defaults, the speech
 * playground's "Compare with", a settings form's model row, the Pronunciation check's re-check).
 * ES5 and self-contained: the reviewer evaluates it inside a snippet of its own, together with
 * `model-menu.js`, which must follow it. What it offers comes from Python
 * (`core/providers/views/model_sources.py`), each provider already tagged `builtin::<name>` or
 * `remote::<name>`, and so do all its words (`labels`). The value it gives back is the plain
 * `{provider, model}` pair the provider hub is asked with; the tags are display only. Omnia's
 * default is the blank pair. An endpoint that runs each model in a mode of its own (omnia-infer,
 * ADR-067) answers its models per mode, with the modes it offers: the value then carries
 * `mode` ("cpu" | "gpu") too, and a mode it cannot run is shown disabled with its reason, never
 * swapped for the other.
 *
 * Two layouts of the same choice, both drawn from one {@link OmniaModelChoice}:
 * - the selects (`OmniaModelSelects`): **Provider** (Omnia's default where offered, the
 *   builtin engines, then the remote providers), **Model**, and **Mode** — CPU | GPU for an
 *   endpoint with modes, the device a builtin engine runs on (read-only), none otherwise. AI
 *   settings and the reviewer's panel use it.
 * - the cascading menu (`options.compact`, `OmniaModelMenu` in model-menu.js): ONE button on the
 *   row's line that opens Omnia's default / Builtin ▸ engine ▸ model / Remote ▸ endpoint ▸
 *   (CPU | GPU ▸) model. Every feature pane's model row uses it.
 * Neither offers Builtin where there is no builtin engine for the kind: a source with nothing in
 * it is a dead end.
 *
 * The learner never types a model name, and nothing is reloaded by a button. A builtin engine
 * lists its sizes and a cloud provider the models Omnia knows; one of the learner's own endpoints
 * (`live`) is asked for its models through the page's
 * `window.omniaModelLoader({token, provider, kind, refresh})` when it is chosen (the selects) or
 * its submenu opens (the menu), and Python answers with
 * `omniaModelSourceLoaded(token, {models, error, hint, mode})`. The answer is kept per endpoint
 * and kind for the page's life; while it comes the list says so ("Loading models…"), and when
 * the endpoint cannot be reached or lists nothing it says why, with a Retry entry inside the
 * list. The models the endpoint's card names stay on offer beside its list, and a stored model
 * neither offers stays selectable as "{model} (saved)".
 */

/**
 * Take an endpoint's models answered for a request, and hand them to the control that asked.
 * Called by Python (`ModelListRequest.script`).
 * @param {string} token The request's token.
 * @param {!Object} payload {models: [{value, label, name, runs_on, note, warn, mode?, served?}],
 *     error, hint, mode, modes?: [{id, label, supported, reason}], can_setup?} — or, for an
 *     `ensure` request, {ensured, message}.
 */
function omniaModelSourceLoaded(token, payload) {
  var waiting = window.__omniaModelWaiting || {};
  var done = waiting[token];
  delete waiting[token];
  if (done) { done(payload || {}); }
}
// Python calls it by its window name: in the reviewer this file runs inside a snippet's function.
window.omniaModelSourceLoaded = omniaModelSourceLoaded;

/**
 * Forget every endpoint's answer, so each picker asks again on its next draw. Cleared in place:
 * a picker already drawn holds the same object, so it sees the change too.
 */
function omniaForgetModelLists() {
  var lists = window.__omniaModelLists || {};
  Object.keys(lists).forEach(function (key) { delete lists[key]; });
}
window.omniaForgetModelLists = omniaForgetModelLists;

/**
 * One model choice and what it may be chosen from: the providers of both sources, the stored
 * value, and each endpoint's answer (shared by every picker on the page). Both layouts draw it.
 * @param {!Object} sources {kind, builtin: [{id, label, models, note}], remote: [{id, label,
 *     models, live, note, status}], inherit: {label}}; each model {value, label, name?,
 *     runs_on?, note?, warn?}. A provider with no models offers its own default, or shows its
 *     `note` when it has one (a voice-less engine). `status` ({loading, error, hint}) is what a
 *     page says of a list it fetches itself; Retry then calls `options.retry(id)`.
 * @param {?Object} value {provider, model, mode?} to start on ("" model: the provider's own; both "":
 *     Omnia's default, when offered). A stored model the provider does not list is kept, and
 *     so is a stored provider neither source lists (a removed endpoint, a newer build's engine):
 *     it is offered under Remote, marked, rather than swapped for the first one silently.
 * @param {!Object} labels The control's words (`ModelSources.labels()`).
 * @param {?function(!Object)} onChange Called with the new value after each change made in it.
 * @param {!Object} options {retry: function(string)} for a page's own `status` lists.
 * @constructor
 */
function OmniaModelChoice(sources, value, labels, onChange, options) {
  var self = this;
  this.labels = labels || {};
  this.kind = (sources && sources.kind) || "";
  this.inherit = (sources && sources.inherit) || null;
  this.lists = {builtin: (sources && sources.builtin) || [], remote: (sources && sources.remote) || []};
  this.onChange = onChange || null;
  this.retry = (options && options.retry) || null;
  var start = value || {};
  this.state = {source: "remote", provider: start.provider || "", model: start.model || "",
    mode: start.mode || ""};
  if (this.state.provider && !this.find(this.state.provider)) {
    this.lists.remote = this.lists.remote.concat([{
      id: this.state.provider, label: this.fill(this.labels.kept, "model", this.state.provider), models: [],
    }]);
  }
  // The stored model of the provider it was stored for, kept on offer while that is chosen.
  this.kept = {provider: this.state.provider, model: this.state.model, mode: this.state.mode};
  if (this.state.provider) {
    this.state.source = this.sourceOf(this.state.provider);
  } else if (this.inherit && !this.state.model) {
    this.state.source = "inherit";
  } else {
    // No Omnia's default to fall back on: the first model offered, as a list would show it.
    var first = this.lists.builtin[0] || this.lists.remote[0] || null;
    if (first) {
      this.state.source = this.sourceOf(first.id);
      this.state.provider = first.id;
      this.state.model = (this.models(first)[0] || {value: ""}).value;
    }
  }
  // Whether the learner picked something here: only then may a list that comes later change
  // the value (merely opening a picker never does).
  this.picked = false;
  // Each endpoint's answer, by "provider|kind", shared by every picker on the page.
  this.asked = window.__omniaModelLists = window.__omniaModelLists || {};
  window.__omniaModelWaiting = window.__omniaModelWaiting || {};
  // Every picker waiting on an answer, by "provider|kind": each is told when it comes, so two
  // pickers of one kind on a page both fill in, whichever asked.
  this.listeners = window.__omniaModelListeners = window.__omniaModelListeners || {};
  // The keys this picker already waits on (it is told once per answer).
  this.listening = {};
  // Set by the layout: told which provider's answer just came.
  this.heard = function () {};
  this.told = function () { if (self.onChange) { self.onChange(self.value()); } };
}

/** `text` with `{name}` replaced by `value` (the control's words carry their placeholders). */
OmniaModelChoice.prototype.fill = function (text, name, value) {
  return String(text || "{" + name + "}").replace("{" + name + "}", function () { return value; });
};

/** The provider `id` in either source, or null. */
OmniaModelChoice.prototype.find = function (id) {
  return this.lists.builtin.concat(this.lists.remote).filter(function (p) { return p.id === id; })[0] || null;
};

/** "builtin" or "remote": where `id` is listed. */
OmniaModelChoice.prototype.sourceOf = function (id) {
  return this.lists.builtin.some(function (p) { return p.id === id; }) ? "builtin" : "remote";
};

/** The plain pair the provider hub is asked with, and `mode` where an endpoint runs the model
 * (only when one is said: any provider without modes gives the pair alone). */
OmniaModelChoice.prototype.value = function () {
  var value = {provider: this.state.provider, model: this.state.model};
  if (this.state.mode) { value.mode = this.state.mode; }
  return value;
};

/** Choose `model` of `provider` ("" provider under "inherit": Omnia's default), run in `mode`
 * on an endpoint with modes ("" otherwise). */
OmniaModelChoice.prototype.choose = function (source, provider, model, mode) {
  this.picked = true;
  this.state.source = source;
  this.state.provider = source === "inherit" ? "" : provider;
  this.state.model = source === "inherit" ? "" : model;
  this.state.mode = source === "inherit" || !model ? "" : (mode || "");
};

/** The key an endpoint's answer is kept under. */
OmniaModelChoice.prototype.keyOf = function (provider) {
  return provider.id + "|" + this.kind;
};

/** What is known of `provider`'s list now (never asks): an endpoint's answer, a page's own
 * `status`, or null. */
OmniaModelChoice.prototype.answer = function (provider) {
  if (!provider) { return null; }
  if (provider.live) { return this.asked[this.keyOf(provider)] || null; }
  return provider.status || null;
};

/** `provider`'s list, asked for first when it is an endpoint not asked yet; while it is on its
 * way, this picker waits for it too. */
OmniaModelChoice.prototype.load = function (provider) {
  if (provider && provider.live) {
    var key = this.keyOf(provider);
    if (!this.asked[key] && this.canAsk()) { this.ask(provider, false); }
    if (this.asked[key] && this.asked[key].loading) { this.listen(provider); }
  }
  return this.answer(provider);
};

/** Whether this page can ask an endpoint for its models. */
OmniaModelChoice.prototype.canAsk = function () {
  return typeof window.omniaModelLoader === "function" && !!this.kind;
};

/** Wait (once) for the answer about `provider`, then tell the layout. */
OmniaModelChoice.prototype.listen = function (provider) {
  var self = this;
  var key = this.keyOf(provider);
  if (this.listening[key]) { return; }
  this.listening[key] = true;
  (this.listeners[key] = this.listeners[key] || []).push(function () {
    self.listening[key] = false;
    self.heard(provider);
  });
};

/** Ask for `provider`'s list (again, with `refresh`): an endpoint through the page's loader, a
 * page's own list through `options.retry`. */
OmniaModelChoice.prototype.ask = function (provider, refresh) {
  if (!provider.live) {
    if (this.retry) { this.retry(provider.id); }
    return;
  }
  var self = this;
  var key = this.keyOf(provider);
  var token = "m" + String(Math.random()).slice(2) + String(new Date().getTime());
  this.asked[key] = {loading: true, token: token,
    models: (this.asked[key] && this.asked[key].models) || null,
    mode: (this.asked[key] && this.asked[key].mode) || "",
    modes: (this.asked[key] && this.asked[key].modes) || []};
  this.listen(provider);
  window.__omniaModelWaiting[token] = function (payload) {
    var entry = self.asked[key];
    if (entry && entry.token !== token) {
      return;  // a newer request (Retry, a corrected key) answers instead
    }
    if (entry) {
      self.asked[key] = {token: token, models: payload.models || [], error: payload.error || "",
        hint: payload.hint || "", mode: payload.mode || "", modes: payload.modes || []};
    }
    // Forgotten while on its way (a key was saved): the answer is not kept, and the
    // waiting pickers, drawn again, ask anew.
    var waiting = self.listeners[key] || [];
    delete self.listeners[key];
    waiting.forEach(function (heard) { heard(); });
  };
  window.omniaModelLoader({token: token, provider: provider.id, kind: this.kind, refresh: !!refresh});
};

/** Whether an answer says why there is no list (an error, or nothing listed). */
OmniaModelChoice.prototype.failed = function (answer) {
  return !!answer && !answer.loading && (!!answer.error || (!!answer.token && !(answer.models || []).length));
};

/** The provider's models (an endpoint's own list beside its card's), with its stored one
 * when neither offers it. For an endpoint with modes, `mode` narrows it to that mode's list
 * (none given: every mode's). */
OmniaModelChoice.prototype.models = function (provider, mode) {
  var answer = provider.live ? this.asked[this.keyOf(provider)] : null;
  var listed = ((answer && answer.models) || []).slice();
  var modal = this.modes(provider).length > 0;
  var models = modal && mode ? listed.filter(function (m) { return (m.mode || "") === mode; }) : listed;
  // The models its card names stay on offer beside what the endpoint lists (or instead of
  // it, while it cannot be reached).
  (provider.models || []).forEach(function (m) {
    if (!listed.some(function (n) { return n.value === m.value; })) { models.push(m); }
  });
  var kept = this.kept;
  var keptHere = !modal || !mode || !kept.mode || kept.mode === mode;
  if (kept.model && provider.id === kept.provider && keptHere &&
      !models.some(function (m) { return m.value === kept.model; })) {
    models.push({value: kept.model, label: this.fill(this.labels.kept, "model", kept.model),
      mode: modal ? (mode || kept.mode) : ""});
  }
  return models;
};

/** The modes an endpoint offers ([{id, label, supported, reason}]) once it has answered with
 * them; [] for any provider without modes. */
OmniaModelChoice.prototype.modes = function (provider) {
  var answer = provider && provider.live ? this.asked[this.keyOf(provider)] : null;
  return (answer && answer.modes) || [];
};

/** "No model for this in GPU mode": what an endpoint's mode with nothing of this kind says. */
OmniaModelChoice.prototype.modeEmpty = function (mode) {
  return this.fill(this.labels.mode_empty, "mode", String(mode || "").toUpperCase());
};

/** The mode an endpoint with modes starts on for `model`: the one the choice names, else where
 * the server serves it, else the first the endpoint can run. "" without modes. */
OmniaModelChoice.prototype.startMode = function (provider, model) {
  var modes = this.modes(provider).filter(function (m) { return m.supported; });
  if (!modes.length) { return ""; }
  var listed = ((this.asked[this.keyOf(provider)] || {}).models) || [];
  var served = listed.filter(function (m) { return m.served && (!model || m.value === model); })[0];
  return (served && served.mode) || modes[0].id;
};

/** What the choice reads as, closed: Omnia's default with what it resolves to, or
 * "builtin::faster_whisper · small.en", or "remote::gpu · qwen3 · GPU". */
OmniaModelChoice.prototype.summary = function () {
  if (this.state.source === "inherit") {
    return (this.inherit && this.inherit.label) || this.labels.inherit || "";
  }
  var provider = this.find(this.state.provider);
  if (!provider) { return this.labels.no_endpoint || ""; }
  var model = this.state.model;
  var shown = this.models(provider).filter(function (m) { return m.value === model; })[0];
  var name = model ? ((shown && shown.name) || model) : (provider.live ? this.labels.pick_model : this.labels.model_default);
  var mode = model && this.state.mode ? " · " + this.state.mode.toUpperCase() : "";
  return provider.label + " · " + (name || "") + mode;
};

/**
 * Ask the endpoint of the choice to serve its model in its mode, when the choice names one
 * (ADR-067): the server loads it there if the card's key may change it, else the answer says
 * what it runs instead. Nothing is asked for any other choice. Only a page that has SAVED the
 * choice calls this: asking may start a download on the server. An answer overtaken by a newer
 * ask is dropped.
 * @param {function(!Object)} answered Called with {ensured: "ok"|"loading"|"refused", message}.
 * @return {boolean} Whether anything was asked.
 */
OmniaModelChoice.prototype.ensure = function (answered) {
  var self = this;
  var state = this.state;
  var provider = state.source === "remote" ? this.find(state.provider) : null;
  if (!provider || !provider.live || !state.model || !state.mode || !this.canAsk()) { return false; }
  var token = "e" + String(Math.random()).slice(2) + String(new Date().getTime());
  this.ensuring = token;
  window.__omniaModelWaiting[token] = function (payload) {
    // The server now loads the model there: the lists kept from before would go on badging
    // its old selection as served, so every picker asks again on its next draw.
    if (payload && payload.ensured === "loading") { omniaForgetModelLists(); }
    if (self.ensuring === token) { answered(payload || {}); }
  };
  window.omniaModelLoader({token: token, provider: provider.id, kind: this.kind,
    ensure: {model: state.model, mode: state.mode}});
  return true;
};

/**
 * The selects: Provider, Model, then Mode (CPU | GPU for an endpoint with modes; the device of
 * a builtin engine, read-only; none otherwise). A live endpoint's list is asked for when it is
 * chosen; while it comes, or when it fails, the Model select says so, with a Retry entry.
 * @param {!OmniaModelChoice} choice The choice it draws.
 * @constructor
 */
function OmniaModelSelects(choice) {
  var self = this;
  this.choice = choice;
  this.element = document.createElement("div");
  this.element.className = "omnia-ms";
  choice.heard = function (provider) {
    if (choice.state.provider !== provider.id) { return; }
    // The list just came: the model on screen may be its first one now, as a list known at
    // once would have shown; whoever drew the picker is told, as for any change.
    var before = choice.state.model;
    self.draw();
    if (choice.picked && choice.state.model !== before) { choice.told(); }
  };
  this.draw();
}

/** A captioned cell of the layout. */
OmniaModelSelects.prototype.field = function (caption) {
  var wrap = document.createElement("label");
  wrap.className = "omnia-ms-field";
  var text = document.createElement("span");
  text.className = "omnia-ms-caption";
  text.textContent = caption || "";
  wrap.appendChild(text);
  this.element.appendChild(wrap);
  return wrap;
};

/** A select of `entries` ({value, label, disabled?}), the one at `at` on screen; `onPick`
 * gets the entry picked. Each option's value is its entry's (a provider id, a model id; the
 * lines that only say something are marked with a value no id starts with). */
OmniaModelSelects.prototype.select = function (parent, entries, at, onPick) {
  var node = document.createElement("select");
  entries.forEach(function (entry, index) {
    var item = document.createElement("option");
    item.value = entry.value;
    item.textContent = entry.label;
    item.disabled = !!entry.disabled;
    item.selected = index === at;
    node.appendChild(item);
  });
  node.addEventListener("change", function () {
    var picked = entries.filter(function (entry) { return !entry.disabled && entry.value === node.value; })[0];
    if (picked) { onPick(picked); }
  });
  parent.appendChild(node);
  return node;
};

/** Draw both selects again from the choice. */
OmniaModelSelects.prototype.draw = function () {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var state = choice.state;
  this.element.textContent = "";
  var entries = [];
  if (choice.inherit) {
    entries.push({value: ":inherit", label: choice.inherit.label || labels.inherit, source: "inherit", id: ""});
  }
  ["builtin", "remote"].forEach(function (source) {
    choice.lists[source].forEach(function (p) {
      entries.push({value: p.id, label: p.label, source: source, id: p.id});
    });
  });
  if (!choice.lists.remote.length) {
    entries.push({value: ":none", label: labels.no_endpoint || "", disabled: true});
  }
  var at = -1;
  entries.forEach(function (entry, index) {
    if (at < 0 && !entry.disabled && entry.source === state.source &&
        (state.source === "inherit" || entry.id === state.provider)) { at = index; }
  });
  this.select(this.field(labels.provider), entries, at, function (entry) {
    choice.choose(entry.source, entry.id, "", "");
    self.draw();  // its model: the first it lists
    choice.told();
  });
  var provider = state.source === "inherit" ? null : choice.find(state.provider);
  if (provider) {
    this.drawModel(provider);
    this.drawMode(provider);
  }
};

/** The Mode cell: CPU | GPU for an endpoint with modes (an unsupported one disabled, with
 * its reason), the device a builtin model runs on (read-only), or nothing. */
OmniaModelSelects.prototype.drawMode = function (provider) {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var modes = choice.modes(provider);
  if (!modes.length) {
    var model = choice.models(provider).filter(function (m) { return m.value === choice.state.model; })[0];
    if (provider.live || !model || !model.runs_on) { return; }
    var device = document.createElement("span");
    device.className = "omnia-ms-device";
    device.textContent = model.runs_on;
    var shown = this.field(labels.mode);
    shown.classList.add("omnia-ms-mode-field");
    shown.appendChild(device);
    return;
  }
  var entries = modes.map(function (m) {
    return {value: m.id, disabled: !m.supported,
      label: m.supported ? m.label : choice.fill(choice.fill(labels.mode_unsupported, "mode", m.label), "reason", m.reason || "")};
  });
  var at = -1;
  entries.forEach(function (entry, index) { if (entry.value === choice.state.mode) { at = index; } });
  var cell = this.field(labels.mode);
  cell.classList.add("omnia-ms-mode-field");
  var node = this.select(cell, entries, at, function (entry) {
    var listed = choice.models(provider, entry.value);
    var keep = listed.some(function (m) { return m.value === choice.state.model; });
    choice.choose(choice.state.source, provider.id, keep ? choice.state.model : ((listed[0] || {}).value || ""), entry.value);
    choice.state.mode = entry.value;
    self.draw();
    choice.told();
  });
  node.setAttribute("aria-label", labels.mode || "");
  node.classList.add("omnia-ms-mode");
};

/** The Model select of `provider`: its models, and while a list is coming or after it failed,
 * an entry that says so (with Retry). */
OmniaModelSelects.prototype.drawModel = function (provider) {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var cell = this.field(labels.model);
  var answer = choice.load(provider);
  if (choice.modes(provider).length && !choice.state.mode) {
    choice.state.mode = choice.startMode(provider, choice.state.model);
  }
  var models = choice.models(provider, choice.state.mode);
  if (!models.length && !answer && provider.note) {
    var line = document.createElement("span");
    line.className = "omnia-ms-note";
    line.textContent = provider.note;
    cell.appendChild(line);
    choice.state.model = "";
    return;
  }
  var entries = models.map(function (m) { return {label: m.label, value: m.value}; });
  if (!entries.length && choice.modes(provider).length && !(answer && answer.loading)) {
    // A mode the server runs with no model of this kind: said, not an empty list.
    entries.push({value: ":none", label: choice.modeEmpty(choice.state.mode), disabled: true, wait: true});
  }
  if (!entries.length && !provider.live && !answer) {
    // A provider that names no model of its own: its default, never a box to type into.
    entries.push({label: labels.model_default || "", value: ""});
  }
  if (answer && answer.loading) {
    entries.push({value: ":loading", label: labels.loading || "", disabled: true, wait: true});
  } else if (choice.failed(answer)) {
    entries.push({value: ":failed", label: [answer.error, answer.hint].filter(Boolean).join(" "),
      disabled: true, wait: true});
    entries.push({value: ":retry", label: labels.retry || "", retry: true});
  } else if (provider.live && !answer && !models.length) {
    entries.push({value: ":none", label: labels.no_loader || "", disabled: true, wait: true});
  }
  var chosen = models.filter(function (m) { return m.value === choice.state.model; })[0];
  if (!chosen && models.length) {
    choice.state.model = models[0].value;
  } else if (!models.length && entries.length && !entries[0].wait) {
    choice.state.model = entries[0].value;
  }
  var at = -1;
  entries.forEach(function (entry, index) {
    if (at < 0 && !entry.wait && !entry.retry && entry.value === choice.state.model) { at = index; }
  });
  if (at < 0) {
    entries.forEach(function (entry, index) { if (at < 0 && entry.wait) { at = index; } });
  }
  var node = this.select(cell, entries, at, function (entry) {
    if (entry.retry) {
      choice.ask(provider, true);
      self.draw();  // back on the choice that stands, the list now coming
      return;
    }
    choice.choose(choice.state.source, provider.id, entry.value, choice.state.mode);
    choice.told();
  });
  node.setAttribute("aria-label", labels.model || "");
};

/**
 * Build the picker.
 * @param {!Object} sources See {@link OmniaModelChoice}.
 * @param {?Object} value See {@link OmniaModelChoice}.
 * @param {!Object} labels The control's words: provider, builtin, remote, inherit, model,
 *     model_default, no_endpoint, kept ("{model} (saved)"), loading, retry, mode ("Mode"),
 *     mode_unsupported ("{mode} — not supported: {reason}"), mode_empty ("No model for this in
 *     {mode} mode"), pick_model, no_loader.
 * @param {?function(!Object)=} onChange Called with the new value after each change made in it.
 * @param {?Object=} options {compact: true} for the cascading menu; {retry} for a page's own
 *     `status` lists.
 * @return {{element: !Element, value: function(): !Object, source: function(): string,
 *     ensure: function(function(!Object)): boolean}}
 *     `source` is the source on screen: "inherit", "builtin" or "remote". A blank pair is
 *     Omnia's default only while it is "inherit"; under Remote it means no endpoint exists yet.
 *     `ensure` asks the endpoint to serve the choice in its mode ({@link OmniaModelChoice#ensure});
 *     call it once the page has saved the choice. The cascading menu says the answer under its
 *     button too.
 */
function omniaModelSource(sources, value, labels, onChange, options) {
  var choice = new OmniaModelChoice(sources, value, labels, onChange, options || {});
  var view = options && options.compact ? new OmniaModelMenu(choice) : new OmniaModelSelects(choice);
  return {
    element: view.element,
    value: function () { return choice.value(); },
    source: function () { return choice.state.source; },
    ensure: function (answered) {
      return choice.ensure(function (answer) {
        if (view.say) { view.say(answer); }
        if (answered) { answered(answer); }
      });
    },
  };
}
