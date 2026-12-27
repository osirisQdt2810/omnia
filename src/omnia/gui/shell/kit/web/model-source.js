/**
 * @fileoverview The model picker: one ordered list of providers (ADR-073) — the learner's own
 * endpoints first, then cloud providers by name — and, where a choice may be left to Omnia,
 * Omnia's default.
 *
 * One control for every place a model is chosen (the AI settings defaults, the speech
 * playground's "Compare with", a settings form's model row, the Pronunciation check's re-check).
 * ES5 and self-contained: the reviewer evaluates it inside a snippet of its own, together with
 * `model-menu.js`, which must follow it. What it offers comes from Python
 * (`core/intelligence/providers/hub/views/model_sources.py`): each provider already named and ordered
 * (`providers`), with its label, its quiet kind hint (`"omnia-infer · this computer"`, never
 * stored) and whether it opens a CPU | GPU level. The value it gives back is the plain
 * `{provider, model}` pair the provider hub is asked with; the hint is display only. Omnia's
 * default is the blank pair. An endpoint that runs each model in a mode of its own (omnia-infer,
 * ADR-067) answers its installed models per mode, with the modes it offers: the value then
 * carries `mode` ("cpu" | "gpu") too, and a mode it cannot run is shown disabled with its
 * reason, never swapped for the other. Sound (`kind` "tts") is always three levels, for every
 * provider — Provider → Model → Voice: a cloud provider brings its models and voices with it
 * (`voices`, each naming the model it speaks with), an endpoint is asked for the voices of the
 * model chosen (`voices_of`); the value then carries `voice` too ("" the model's own). Sound's
 * `auto_voice` ({value, label, offered}) is Auto-detect: one more voice of every model, after
 * the model's own, while `offered` (or while it is the voice chosen).
 *
 * Two layouts of the same choice, both drawn from one {@link OmniaModelChoice}:
 * - the selects (`OmniaModelSelects`): **Provider** (Omnia's default where offered, then every
 *   provider in its order), **Model**, **Mode** — CPU | GPU for an endpoint with modes, none
 *   otherwise — and **Voice** for sound. AI settings and the reviewer's panel use it.
 * - the cascading menu (`options.compact`, `OmniaModelMenu` in model-menu.js): ONE button on the
 *   row's line that opens Omnia's default / Provider ▸ (CPU | GPU ▸) model (▸ voice). Every
 *   feature pane's model row uses it.
 *
 * The learner never types a model name, and nothing is reloaded by a button. A cloud provider
 * lists the models Omnia knows; one of the learner's own endpoints (`live`) is asked for its
 * models through the page's `window.omniaModelLoader({token, provider, kind, refresh})` when it
 * is chosen (the selects), and Python answers with
 * `omniaModelSourceLoaded(token, {models, error, hint, mode})`. The answer is kept per endpoint
 * and kind for the page's life. Each time the learner OPENS an endpoint's model list (the Model
 * select, or the provider's submenu in the menu) it is asked afresh (`refresh`, past the list
 * Python keeps): one request of a picker on its way at a time, and none sooner than
 * `refreshGap` after its last. While it comes the list is a muted line alone ("Loading
 * models…"), never what was listed before; when the endpoint cannot be reached or lists nothing it
 * says why in a muted line that cannot be picked. There is no Retry: opening the list again
 * asks again. The models the endpoint's card names stay on offer beside its list.
 */

/**
 * Take an endpoint's models answered for a request, and hand them to the control that asked.
 * Called by Python (`ModelListRequest.script`).
 * @param {string} token The request's token.
 * @param {!Object} payload {models: [{value, label, name, note, warn, mode?, loaded?}],
 *     error, hint, mode, modes?: [{id, label, supported, reason}], can_setup?} — for a
 *     `voices_of` request, its `models` are the voices.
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
 * One model choice and what it may be chosen from: the providers, in order, the stored
 * value, and each endpoint's answer (shared by every picker on the page). Both layouts draw it.
 * @param {!Object} sources {kind, providers: [{id, label, hint, modes, live?, models, voices?,
 *     note?, status?}], inherit: {label}, auto_voice?: {value, label, offered}}; each model
 *     {value, label, name?, note?, warn?}, each voice {value, label, model}. A
 *     provider with no models offers its own default, or shows its `note` when it has one (a
 *     voice-less provider). `status` ({loading, error, hint}) is what a page says of a list it fetches
 *     itself; opening that list after it failed calls `options.refresh(id)`.
 * @param {?Object} value {provider, model, mode?, voice?} to start on ("" model: the provider's own; both "":
 *     Omnia's default, when offered). Python hands the choice as the hub reads it (a deleted
 *     engine's choice translated to the endpoint that runs it now); a provider the source still
 *     does not list (a removed endpoint) is never offered as an entry of its own: the choice
 *     then reads as Omnia's default (else the first provider), as a blank one does — on screen
 *     only. Until the learner picks, `value()` hands back the stored choice untouched, so a
 *     page that saves every picker's value never rewrites it (ADR-010).
 * @param {!Object} labels The control's words (`ModelSources.labels()`).
 * @param {?function(!Object)} onChange Called with the new value after each change made in it.
 * @param {!Object} options {refresh: function(string)} for a page's own `status` lists.
 * @constructor
 */
function OmniaModelChoice(sources, value, labels, onChange, options) {
  var self = this;
  this.labels = labels || {};
  this.kind = (sources && sources.kind) || "";
  this.inherit = (sources && sources.inherit) || null;
  this.list = (sources && sources.providers) || [];
  // Sound's Auto-detect voice ({value, label, offered}), or null.
  this.autoVoice = (sources && sources.auto_voice) || null;
  this.onChange = onChange || null;
  this.refreshList = (options && options.refresh) || null;
  // This picker's request on its way (its token), and when it last asked: an opened list is
  // asked again only when neither holds it back (`refresh`).
  this.pending = null;
  this.askedAt = -Infinity;
  var start = value || {};
  // "inherit" (Omnia's default) or "chosen" (a real provider is picked).
  this.state = {source: "chosen", provider: start.provider || "", model: start.model || "",
    mode: start.mode || "", voice: start.voice || ""};
  // A stored provider the source does not list: shown as no choice, but kept as what
  // `value()` answers until a pick (null when the stored choice is listed).
  this.unlisted = null;
  if (this.state.provider && !this.find(this.state.provider)) {
    this.unlisted = {provider: this.state.provider, model: this.state.model, mode: this.state.mode,
      voice: this.state.voice};
    this.state = {source: "chosen", provider: "", model: "", mode: "", voice: ""};
  }
  // The stored model of the provider it was stored for (see `models`).
  this.stored = {provider: this.state.provider, model: this.state.model};
  // Each endpoint's answer, by "provider|kind", shared by every picker on the page — set up
  // before any fallback below, since `this.models()` reads it (a live provider may be first).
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
  if (!this.state.provider) {
    if (this.inherit && !this.state.model) {
      this.state.source = "inherit";
    } else if (this.list[0]) {
      // No Omnia's default to fall back on: the first provider offered, as a list would show it.
      this.state.provider = this.list[0].id;
      this.state.model = (this.models(this.list[0])[0] || {value: ""}).value;
    }
  }
  // Whether the learner picked something here: only then may a list that comes later change
  // the value (merely opening a picker never does).
  this.picked = false;
}

/** `text` with `{name}` replaced by `value` (the control's words carry their placeholders). */
OmniaModelChoice.prototype.fill = function (text, name, value) {
  return String(text || "{" + name + "}").replace("{" + name + "}", function () { return value; });
};

/** The provider `id` in the list, or null. */
OmniaModelChoice.prototype.find = function (id) {
  return this.list.filter(function (p) { return p.id === id; })[0] || null;
};

/** The plain pair the provider hub is asked with, and `mode` where an endpoint runs the model
 * (only when one is said: any provider without modes gives the pair alone), and `voice` for a
 * sound choice that names one. */
OmniaModelChoice.prototype.value = function () {
  var shown = this.unlisted && !this.picked ? this.unlisted : this.state;
  var value = {provider: shown.provider, model: shown.model};
  if (shown.mode) { value.mode = shown.mode; }
  if (shown.voice) { value.voice = shown.voice; }
  return value;
};

/** Whether this choice is a sound one: Provider → Model → Voice. */
OmniaModelChoice.prototype.speaks = function () {
  return this.kind === "tts";
};

/** Choose `model` of `provider` ("" provider under "inherit": Omnia's default), run in `mode`
 * on an endpoint with modes ("" otherwise), spoken in `voice` for sound ("" the model's own). */
OmniaModelChoice.prototype.choose = function (source, provider, model, mode, voice) {
  this.picked = true;
  if ((source === "inherit" ? "" : provider) !== this.state.provider) {
    // Another provider: an answer still on its way is about the one left, so it no longer
    // holds back asking for this one's list (it is kept for its own provider, never drawn here).
    this.pending = null;
  }
  this.state.source = source;
  this.state.provider = source === "inherit" ? "" : provider;
  this.state.model = source === "inherit" ? "" : model;
  this.state.mode = source === "inherit" || !model ? "" : (mode || "");
  this.state.voice = source === "inherit" ? "" : (voice || "");
};

/** The key an endpoint's answer is kept under (`model`: the voices of that model). */
OmniaModelChoice.prototype.keyOf = function (provider, model) {
  return provider.id + "|" + this.kind + (model === undefined ? "" : "|voices:" + model);
};

/** What is known of `provider`'s list now (never asks): an endpoint's answer, a page's own
 * `status`, or null. */
OmniaModelChoice.prototype.answer = function (provider) {
  if (!provider) { return null; }
  if (provider.live) { return this.asked[this.keyOf(provider)] || null; }
  // A sound provider's own list is about its voices: said in its Voice list, not its models'.
  return this.speaks() ? null : (provider.status || null);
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

/** Wait (once) for the answer about `provider` (or its `model`'s voices), then tell the
 * layout. */
OmniaModelChoice.prototype.listen = function (provider, model) {
  var self = this;
  var key = this.keyOf(provider, model);
  if (this.listening[key]) { return; }
  this.listening[key] = true;
  (this.listeners[key] = this.listeners[key] || []).push(function () {
    self.listening[key] = false;
    self.heard(provider);
  });
};

/** The shortest time between two requests of one picker, in milliseconds. */
OmniaModelChoice.prototype.refreshGap = 2000;

/** The time now, in milliseconds (a test sets its own clock). */
OmniaModelChoice.prototype.now = function () {
  return new Date().getTime();
};

/**
 * The learner opened `provider`'s list: ask for it afresh — an endpoint past the list Python
 * keeps, a page's own list that failed through `options.refresh`. Not while this picker's last
 * request is on its way, nor sooner than `refreshGap` after it, nor while another picker's
 * request for the same list is on its way (its answer fills this one too).
 * @return {boolean} Whether it asked (the list now says it is loading).
 */
OmniaModelChoice.prototype.refresh = function (provider) {
  if (!provider || this.pending || this.now() - this.askedAt < this.refreshGap) { return false; }
  if (provider.live) {
    var entry = this.asked[this.keyOf(provider)];
    if (!this.canAsk() || (entry && entry.loading)) { return false; }
    this.ask(provider, true);
    return true;
  }
  if (!this.refreshList || !provider.status || provider.status.loading) { return false; }
  this.askedAt = this.now();
  provider.status = {loading: true};
  this.refreshList(provider.id);
  return true;
};

/** Ask the page's loader for endpoint `provider`'s list (afresh, with `refresh`) — or, given a
 * `model`, for that model's voices. */
OmniaModelChoice.prototype.ask = function (provider, refresh, model) {
  var self = this;
  var key = this.keyOf(provider, model);
  var token = "m" + String(Math.random()).slice(2) + String(new Date().getTime());
  if (model === undefined) {
    this.pending = token;
    this.askedAt = this.now();
  }
  this.asked[key] = {loading: true, token: token,
    models: (this.asked[key] && this.asked[key].models) || null,
    mode: (this.asked[key] && this.asked[key].mode) || "",
    modes: (this.asked[key] && this.asked[key].modes) || []};
  this.listen(provider, model);
  window.__omniaModelWaiting[token] = function (payload) {
    if (self.pending === token) { self.pending = null; }
    var entry = self.asked[key];
    if (entry && entry.token !== token) {
      return;  // a newer request (the list opened again, a corrected key) answers instead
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
  var request = {token: token, provider: provider.id, kind: this.kind, refresh: !!refresh};
  if (model !== undefined) { request.voices_of = model; }
  window.omniaModelLoader(request);
};

/**
 * The voices of `model` on `provider`, for sound's third level: a cloud provider's own (those
 * speaking that model, and those naming none); an endpoint's asked of it the first time, and
 * afresh with `refresh` (the learner opened the list). While it comes, `{loading}`.
 * @return {{voices: !Array<!Object>, loading: boolean, error: string}}
 */
OmniaModelChoice.prototype.voices = function (provider, model, refresh) {
  if (!provider) { return {voices: [], loading: false, error: ""}; }
  if (!provider.live) {
    var own = (provider.voices || []).filter(function (v) {
      return !v.model || !model || v.model === model;
    });
    // A page's own voice list on its way, or why it did not come (`status`).
    var status = provider.status || null;
    return {voices: own, loading: !!(status && status.loading),
      error: status && !status.loading && status.error ? status.error : ""};
  }
  if (!model) { return {voices: [], loading: false, error: ""}; }
  var key = this.keyOf(provider, model);
  var entry = this.asked[key];
  if ((!entry || refresh) && this.canAsk() && !(entry && entry.loading)) {
    this.ask(provider, !!refresh, model);
    entry = this.asked[key];
  }
  if (entry && entry.loading) { this.listen(provider, model); }
  return {voices: (entry && entry.models) || [], loading: !!(entry && entry.loading),
    error: (entry && this.failed(entry)) ? [entry.error, entry.hint].filter(Boolean).join(" ") : ""};
};

/** The voices every model offers ahead of its own: Auto-detect, while it is offered or is the
 * voice chosen. */
OmniaModelChoice.prototype.sharedVoices = function () {
  var auto = this.autoVoice;
  if (!auto || !auto.value || !(auto.offered || this.state.voice === auto.value)) { return []; }
  return [{value: auto.value, label: auto.label}];
};

/** The words of `voice` among `provider`'s voices of `model` known now (never asks), else the
 * id itself. */
OmniaModelChoice.prototype.voiceName = function (provider, model, voice) {
  if (this.autoVoice && voice === this.autoVoice.value) { return this.autoVoice.label; }
  var known = provider.live ? ((this.asked[this.keyOf(provider, model)] || {}).models || [])
    : (provider.voices || []);
  var found = known.filter(function (v) { return v.value === voice; })[0];
  return (found && found.label) || voice;
};

/** Whether an answer says why there is no list (an error, or nothing listed). */
OmniaModelChoice.prototype.failed = function (answer) {
  return !!answer && !answer.loading && (!!answer.error || (!!answer.token && !(answer.models || []).length));
};

/** The provider's models (an endpoint's own list beside its card's). For an endpoint with
 * modes, `mode` narrows it to that mode's list (none given: every mode's). A cloud provider's
 * list is the models Omnia knows of, not all it has: a stored model it does not name (set by
 * hand) is still one of its own, offered under its plain id. An endpoint's list is what it
 * serves: a model it no longer lists is not offered. */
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
  var stored = this.stored;
  if (!provider.live && stored.model && provider.id === stored.provider &&
      !models.some(function (m) { return m.value === stored.model; })) {
    models.push({value: stored.model, label: stored.model});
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
 * the server runs it now, else the first the endpoint can run. "" without modes. */
OmniaModelChoice.prototype.startMode = function (provider, model) {
  var modes = this.modes(provider).filter(function (m) { return m.supported; });
  if (!modes.length) { return ""; }
  var listed = ((this.asked[this.keyOf(provider)] || {}).models) || [];
  var loaded = listed.filter(function (m) { return m.loaded && (!model || m.value === model); })[0];
  return (loaded && loaded.mode) || modes[0].id;
};

/** What the choice reads as, closed: Omnia's default with what it resolves to, or
 * "my-mac · qwen3 · GPU", or "my-mac · kokoro-82m · GPU · af_heart" for sound. */
OmniaModelChoice.prototype.summary = function () {
  if (this.state.source === "inherit") {
    if (this.inherit) { return this.inherit.label || this.labels.inherit || ""; }
    // Nothing to choose from, and no default to stand in for it: said, not an empty button.
    return this.labels.no_endpoint || "";
  }
  var provider = this.find(this.state.provider);
  if (!provider) { return this.labels.no_endpoint || ""; }
  var model = this.state.model;
  var shown = this.models(provider).filter(function (m) { return m.value === model; })[0];
  var name = model ? ((shown && shown.name) || model) : (provider.live ? this.labels.pick_model : this.labels.model_default);
  var mode = model && this.state.mode ? " · " + this.state.mode.toUpperCase() : "";
  var voice = this.speaks() && this.state.voice
    ? " · " + this.voiceName(provider, model, this.state.voice) : "";
  return provider.label + " · " + (name || "") + mode + voice;
};

/**
 * The selects: Provider, Model, then Mode (CPU | GPU for an endpoint with modes; none
 * otherwise), then Voice for sound. A live endpoint's list is asked for when it is chosen, and
 * afresh each time its Model select is opened (its Voice select asks for that model's voices
 * the same way); while it comes, or when it fails or lists nothing, the select says so in a
 * muted line that cannot be picked. An answer fills the selects in place, so a list the learner
 * holds open stays open.
 * @param {!OmniaModelChoice} choice The choice it draws.
 * @constructor
 */
function OmniaModelSelects(choice) {
  var self = this;
  this.choice = choice;
  this.element = document.createElement("div");
  this.element.className = "omnia-ms";
  // The Model, Mode and Voice selects on screen (null when not drawn), and how many modes it
  // shows.
  this.modelNode = null;
  this.modeNode = null;
  this.voiceNode = null;
  this.modeCount = 0;
  choice.heard = function (provider) {
    // An answer about a provider no longer chosen (the learner moved on while it came) is
    // kept for that provider, never drawn here.
    if (choice.state.provider !== provider.id) { return; }
    // The list just came: the model on screen may be its first one now, as a list known at
    // once would have shown; whoever drew the picker is told, as for any change.
    var before = choice.state.model;
    self.refill(provider);
    if (choice.picked && choice.state.model !== before) { choice.told(); }
  };
  this.draw();
}

/** The keys that open a native select's list (with the focus, which opens it too). */
OmniaModelSelects.prototype.openKeys = ["ArrowDown", "ArrowUp", "Enter", " ", "F4"];  // i18n: keep (key names)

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
  this.fillSelect(node, entries, at);
  node.addEventListener("change", function () {
    var picked = node._entries.filter(function (entry) { return !entry.disabled && entry.value === node.value; })[0];
    if (picked) { onPick(picked); }
  });
  parent.appendChild(node);
  return node;
};

/** Put `entries` in `node`, in place (a list held open stays open), the one at `at` on screen.
 * A line that only says something (disabled) is muted, never read as a choice; so is the
 * select while it shows one. */
OmniaModelSelects.prototype.fillSelect = function (node, entries, at) {
  node.textContent = "";
  node._entries = entries;
  entries.forEach(function (entry, index) {
    var item = document.createElement("option");
    item.value = entry.value;
    item.textContent = entry.label;
    item.disabled = !!entry.disabled;
    if (entry.disabled) { item.className = "omnia-ms-muted"; }
    item.selected = index === at;
    node.appendChild(item);
  });
  var shown = entries[at >= 0 ? at : 0];
  node.classList.toggle("omnia-ms-muted", !!shown && !!shown.disabled);
};

/** Draw both selects again from the choice. */
OmniaModelSelects.prototype.draw = function () {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var state = choice.state;
  this.element.textContent = "";
  this.modelNode = null;
  this.modeNode = null;
  this.voiceNode = null;
  this.modeCount = 0;
  var entries = [];
  if (choice.inherit) {
    entries.push({value: ":inherit", label: choice.inherit.label || labels.inherit, source: "inherit", id: ""});
  }
  choice.list.forEach(function (p) {
    var label = p.hint ? p.label + " · " + p.hint : p.label;
    entries.push({value: p.id, label: label, source: "chosen", id: p.id});
  });
  if (!choice.list.length) {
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
    if (choice.speaks()) { this.drawVoice(provider); }
  }
};

/** The Voice select's entries for the model on screen: the model's own voice, then each of
 * its voices; while they come, or when they could not be, a muted line says so. */
OmniaModelSelects.prototype.voiceEntries = function (provider, refresh) {
  var choice = this.choice;
  var labels = choice.labels;
  var found = choice.voices(provider, choice.state.model, refresh);
  var entries = [{value: "", label: labels.voice_default || ""}].concat(choice.sharedVoices(),
    found.voices.map(function (v) { return {value: v.value, label: v.label}; }));
  if (found.loading) {
    entries.push({value: ":loading", label: labels.loading_voices || "", disabled: true});
  } else if (found.error) {
    entries.push({value: ":failed", label: found.error, disabled: true});
  }
  var at = 0;
  entries.forEach(function (entry, index) {
    if (!entry.disabled && entry.value === choice.state.voice) { at = index; }
  });
  return {entries: entries, at: at};
};

/** The Voice cell of a sound choice (Provider → Model → Voice). Opening it asks an endpoint
 * for the model's voices afresh. */
OmniaModelSelects.prototype.drawVoice = function (provider) {
  var self = this;
  var choice = this.choice;
  var shown = this.voiceEntries(provider, false);
  var cell = this.field(choice.labels.voice);
  var node = this.select(cell, shown.entries, shown.at, function (entry) {
    choice.choose(choice.state.source, provider.id, choice.state.model, choice.state.mode, entry.value);
    choice.told();
  });
  node.setAttribute("aria-label", choice.labels.voice || "");
  var opened = function () {
    if (!provider.live) {
      // A page's own voice list that failed is asked again by opening it.
      if (choice.refresh(provider)) {
        var listed = self.voiceEntries(provider, false);
        self.fillSelect(node, listed.entries, listed.at);
      }
      return;
    }
    if (choice.now() - (self.voicesAt || 0) < choice.refreshGap) { return; }
    self.voicesAt = choice.now();
    var again = self.voiceEntries(provider, true);
    self.fillSelect(node, again.entries, again.at);
  };
  node.addEventListener("mousedown", opened);
  node.addEventListener("keydown", function (event) {
    if (self.openKeys.indexOf(event.key) >= 0) { opened(); }
  });
  this.voiceNode = node;
};

/** Fill the Model and Mode selects again, in place; drawn anew only when the Mode column comes
 * or goes (or there was no Model select to fill). */
OmniaModelSelects.prototype.refill = function (provider) {
  var shown = this.modelNode && this.choice.modes(provider).length === this.modeCount
    ? this.modelEntries(provider) : null;
  if (!shown) {
    this.draw();
    return;
  }
  this.fillSelect(this.modelNode, shown.entries, shown.at);
  if (this.modeNode) {
    var modes = this.modeEntries(provider);
    this.fillSelect(this.modeNode, modes.entries, modes.at);
  }
  if (this.voiceNode) {
    var voices = this.voiceEntries(provider, false);
    this.fillSelect(this.voiceNode, voices.entries, voices.at);
  }
};

/** The Mode select's entries: CPU | GPU, an unsupported one disabled with its reason. */
OmniaModelSelects.prototype.modeEntries = function (provider) {
  var choice = this.choice;
  var labels = choice.labels;
  var entries = choice.modes(provider).map(function (m) {
    return {value: m.id, disabled: !m.supported,
      label: m.supported ? m.label : choice.fill(choice.fill(labels.mode_unsupported, "mode", m.label), "reason", m.reason || "")};
  });
  var at = -1;
  entries.forEach(function (entry, index) { if (entry.value === choice.state.mode) { at = index; } });
  return {entries: entries, at: at};
};

/** The Mode cell: CPU | GPU for an endpoint with modes, or nothing. */
OmniaModelSelects.prototype.drawMode = function (provider) {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  this.modeCount = choice.modes(provider).length;
  if (!this.modeCount) { return; }
  var shown = this.modeEntries(provider);
  var cell = this.field(labels.mode);
  cell.classList.add("omnia-ms-mode-field");
  var node = this.select(cell, shown.entries, shown.at, function (entry) {
    var listed = choice.models(provider, entry.value);
    var keep = listed.some(function (m) { return m.value === choice.state.model; });
    choice.choose(choice.state.source, provider.id, keep ? choice.state.model : ((listed[0] || {}).value || ""),
      entry.value, keep ? choice.state.voice : "");
    choice.state.mode = entry.value;
    self.draw();
    choice.told();
  });
  node.setAttribute("aria-label", labels.mode || "");
  node.classList.add("omnia-ms-mode");
  this.modeNode = node;
};

/**
 * The Model select's entries for `provider`: its models, or while a list is coming the muted
 * "Loading models…" line alone (a list kept from before may no longer be so), and after it
 * failed or listed nothing, a muted line that says so. The choice is kept while its list comes,
 * and on screen after, when the list still has it.
 * @return {?{entries: !Array<!Object>, at: number}} null for a provider with nothing to pick
 *     (its note is shown instead).
 */
OmniaModelSelects.prototype.modelEntries = function (provider) {
  var choice = this.choice;
  var labels = choice.labels;
  var answer = choice.load(provider);
  if (provider.live && answer && answer.loading) {
    return {entries: [{value: ":loading", label: labels.loading || "", disabled: true, wait: true}], at: 0};
  }
  if (choice.modes(provider).length && !choice.state.mode) {
    choice.state.mode = choice.startMode(provider, choice.state.model);
  }
  var models = choice.models(provider, choice.state.mode);
  if (!models.length && !answer && provider.note) {
    choice.state.model = "";
    return null;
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
    // A page's own list on its way (an endpoint's says so alone, above): its seed stays.
    entries.push({value: ":loading", label: labels.loading || "", disabled: true, wait: true});
  } else if (choice.failed(answer)) {
    entries.push({value: ":failed", label: [answer.error, answer.hint].filter(Boolean).join(" "),
      disabled: true, wait: true});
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
    if (at < 0 && !entry.wait && entry.value === choice.state.model) { at = index; }
  });
  if (at < 0) {
    entries.forEach(function (entry, index) { if (at < 0 && entry.wait) { at = index; } });
  }
  return {entries: entries, at: at};
};

/** The Model select of `provider` (or its note, when it has nothing to pick). Opening it asks
 * for its list afresh ({@link OmniaModelChoice#refresh}). */
OmniaModelSelects.prototype.drawModel = function (provider) {
  var self = this;
  var choice = this.choice;
  var labels = choice.labels;
  var cell = this.field(labels.model);
  var shown = this.modelEntries(provider);
  if (!shown) {
    var line = document.createElement("span");
    line.className = "omnia-ms-note";
    line.textContent = provider.note;
    cell.appendChild(line);
    return;
  }
  var node = this.select(cell, shown.entries, shown.at, function (entry) {
    // Another model: a voice is its model's, so it goes with the model it was picked for.
    choice.choose(choice.state.source, provider.id, entry.value, choice.state.mode, "");
    if (self.voiceNode) { self.refill(provider); }
    choice.told();
  });
  node.setAttribute("aria-label", labels.model || "");
  // A native select opens on the pointer, on the focus and on its keys: each asks (the choice
  // lets one through).
  var opened = function () { self.opened(provider); };
  node.addEventListener("mousedown", opened);
  node.addEventListener("focus", opened);
  node.addEventListener("keydown", function (event) {
    if (self.openKeys.indexOf(event.key) >= 0) { opened(); }
  });
  this.modelNode = node;
};

/** The learner opened the Model select: its list is asked for afresh, and says it is loading. */
OmniaModelSelects.prototype.opened = function (provider) {
  if (this.choice.refresh(provider)) { this.refill(provider); }
};

/**
 * Build the picker.
 * @param {!Object} sources See {@link OmniaModelChoice}.
 * @param {?Object} value See {@link OmniaModelChoice}.
 * @param {!Object} labels The control's words: provider, inherit, model, model_default,
 *     no_endpoint, loading, mode ("Mode"),
 *     mode_unsupported ("{mode} — not supported: {reason}"), mode_empty ("No model for this in
 *     {mode} mode"), pick_model, no_loader, and for sound voice, voice_default, loading_voices.
 * @param {?function(!Object)=} onChange Called with the new value after each change made in it.
 * @param {?Object=} options {compact: true} for the cascading menu; {refresh} for a page's own
 *     `status` lists.
 * @return {{element: !Element, value: function(): !Object, source: function(): string}}
 *     `source` is the source on screen: "inherit" or "chosen". A blank pair is Omnia's default
 *     only while it is "inherit"; otherwise it means no provider exists yet.
 */
function omniaModelSource(sources, value, labels, onChange, options) {
  var choice = new OmniaModelChoice(sources, value, labels, onChange, options || {});
  var view = options && options.compact ? new OmniaModelMenu(choice) : new OmniaModelSelects(choice);
  return {
    element: view.element,
    value: function () { return choice.value(); },
    source: function () { return choice.state.source; },
  };
}
