/**
 * @fileoverview The two-source model picker: Builtin → a provider → its model, or Remote → an
 * endpoint → its model; and, where a choice may be left to Omnia, Omnia's default.
 *
 * One control for every place a model is chosen (the AI settings defaults, the speech
 * playground's "Compare with", a settings form's model field, the Pronunciation check's
 * re-check). ES5 and self-contained: the reviewer evaluates it inside a snippet of its own. What
 * it offers comes from Python (`core/providers/views/model_sources.py`), each provider already
 * tagged `builtin::<name>` or `remote::<name>`, and so do all its words (`labels`). The value it
 * gives back is the plain `{provider, model}` pair the provider hub is asked with; the tags are
 * display only. Omnia's default is the blank pair.
 *
 * Two layouts of the same choice. The full one draws Source, then Engine or Endpoint, then
 * Model, each a select of its own (AI settings, the reviewer's panel). The compact one
 * (`options.compact`, a settings form's row) is ONE select, small enough to sit on the row's
 * line: Omnia's default, saying what it resolves to; every builtin engine's models; then one
 * group per remote provider with its models. Neither offers Builtin where there is no builtin
 * engine for the kind: a source with nothing in it is a dead end.
 *
 * The learner never types a model name. A builtin engine lists its sizes and a cloud provider the
 * models Omnia knows; one of the learner's own endpoints (`live`) is asked for its models through
 * the page's `window.omniaModelLoader({token, provider, kind, refresh})`, and Python answers with
 * `omniaModelSourceLoaded(token, {models, error, hint})`. The answer is kept per endpoint and kind
 * for the page's life (↻ asks again); while it comes the control says so ("Loading models…"),
 * and when the endpoint cannot be reached or lists nothing it says why, with Retry. The models
 * the endpoint's card names stay on offer beside its list, and a stored model neither offers
 * stays selectable as "{model} (saved)".
 */

/**
 * Take an endpoint's models answered for a request, and hand them to the control that asked.
 * Called by Python (`ModelListRequest.script`).
 * @param {string} token The request's token.
 * @param {!Object} payload {models: [{value, label}], error, hint}.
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
 * Build the picker.
 * @param {!Object} sources {kind, builtin: [{id, label, models: [{value, label}], note}],
 *     remote: [{id, label, models, live}], inherit: {label}}. A provider with no models offers
 *     its own default, or shows its `note` instead when it has one (a voice-less engine); a
 *     `live` one (an endpoint of the learner's) is asked for its models of `kind`. `inherit`,
 *     when present, offers Omnia's default, its label saying what that resolves to now.
 * @param {?Object} value {provider, model} to start on ("" model: the provider's own; both "":
 *     Omnia's default, when offered). A stored model the provider does not list is kept, and
 *     so is a stored provider neither source lists (a removed endpoint, a newer build's engine):
 *     it is offered under Remote, marked, rather than swapped for the first one silently.
 * @param {!Object} labels The control's words: source, builtin, remote, inherit, engine,
 *     endpoint, model, model_default, no_endpoint, kept ("{model} (saved)"), loading, retry,
 *     refresh, no_loader.
 * @param {?function(!Object)=} onChange Called with the new value after each change made in it.
 * @param {?Object=} options {compact: true} for the one-select layout.
 * @return {{element: !Element, value: function(): !Object, source: function(): string}}
 *     `source` is the source on screen: "inherit", "builtin" or "remote". A blank pair is
 *     Omnia's default only while it is "inherit"; under Remote it means no endpoint exists yet.
 */
function omniaModelSource(sources, value, labels, onChange, options) {
  var lists = {builtin: (sources && sources.builtin) || [], remote: (sources && sources.remote) || []};
  var inherit = (sources && sources.inherit) || null;
  var compact = !!(options && options.compact);
  var kind = (sources && sources.kind) || "";
  var start = value || {};
  var state = {
    source: lists.builtin.length ? "builtin" : "remote",
    provider: start.provider || "",
    model: start.model || "",
  };
  var listed = function (id) {
    return lists.builtin.concat(lists.remote).some(function (p) { return p.id === id; });
  };
  if (state.provider && !listed(state.provider)) {
    var keptLabel = String(labels.kept || "{model}").replace("{model}", function () { return state.provider; });
    lists.remote = lists.remote.concat([{id: state.provider, label: keptLabel, models: []}]);
  }
  if (lists.remote.some(function (p) { return p.id === state.provider; })) {
    state.source = "remote";
  } else if (inherit && !state.provider && !state.model) {
    state.source = "inherit";
  }
  // The stored model of the provider it was stored for, kept on offer while that is chosen.
  var kept = {provider: state.provider, model: state.model};
  // Whether the learner picked something here: only then may a list that comes later change
  // the value (merely opening a picker never does).
  var picked = false;
  // Each endpoint's answer, by "provider|kind", shared by every picker on the page.
  var asked = window.__omniaModelLists = window.__omniaModelLists || {};
  window.__omniaModelWaiting = window.__omniaModelWaiting || {};
  // Every picker waiting on an answer, by "provider|kind": each is told when it comes, so two
  // pickers of one kind on a page both fill in, whichever asked.
  var listeners = window.__omniaModelListeners = window.__omniaModelListeners || {};
  // The keys this picker already waits on (it is told once per answer).
  var listening = {};
  var box = document.createElement("div");
  box.className = compact ? "omnia-ms omnia-ms-compact" : "omnia-ms";

  function find(id) {
    return (lists[state.source] || []).filter(function (p) { return p.id === id; })[0] || null;
  }

  function changed() {
    if (onChange) { onChange({provider: state.provider, model: state.model}); }
  }

  function field(caption) {
    var wrap = document.createElement("label");
    wrap.className = "omnia-ms-field";
    var text = document.createElement("span");
    text.className = "omnia-ms-caption";
    text.textContent = caption;
    wrap.appendChild(text);
    box.appendChild(wrap);
    return wrap;
  }

  function select(parent, choices, chosen, onPick) {
    var node = document.createElement("select");
    choices.forEach(function (choice) {
      var item = document.createElement("option");
      item.value = choice.value;
      item.textContent = choice.label;
      item.selected = choice.value === chosen;
      node.appendChild(item);
    });
    node.addEventListener("change", function () { onPick(node.value); });
    parent.appendChild(node);
    return node;
  }

  function note(parent, text, cls) {
    var line = document.createElement("span");
    line.className = "omnia-ms-note" + (cls ? " " + cls : "");
    line.textContent = text;
    parent.appendChild(line);
    return line;
  }

  function button(parent, text, title, cls, onClick) {
    var node = document.createElement("button");
    node.type = "button";
    node.className = cls;
    node.textContent = text;
    node.title = title || "";
    node.addEventListener("click", function (event) {
      event.preventDefault();
      onClick();
    });
    parent.appendChild(node);
    return node;
  }

  /** The answer an endpoint gave for this kind (asked for it first when none is kept yet);
   * while it is on its way, this picker waits for it too. */
  function answerOf(provider) {
    if (!provider.live) { return null; }
    var key = provider.id + "|" + kind;
    if (!asked[key] && typeof window.omniaModelLoader === "function" && kind) {
      ask(provider, false);
    }
    if (asked[key] && asked[key].loading) { listen(provider); }
    return asked[key] || null;
  }

  /** Wait (once) for the answer about `provider`, then draw again. */
  function listen(provider) {
    var key = provider.id + "|" + kind;
    if (listening[key]) { return; }
    listening[key] = true;
    (listeners[key] = listeners[key] || []).push(function () {
      listening[key] = false;
      if (state.provider === provider.id || compact) {
        // The list just came: the model on screen may be its first one now, as a list known
        // at once would have shown; whoever drew the picker is told, as for any change.
        var before = state.model;
        draw();
        if (picked && state.provider === provider.id && state.model !== before) { changed(); }
      }
    });
  }

  /** Tell every picker waiting on `key`. */
  function tell(key) {
    var waiting = listeners[key] || [];
    delete listeners[key];
    waiting.forEach(function (heard) { heard(); });
  }

  /** The provider's models (an endpoint's own list beside its card's), with its stored one
   * when neither offers it. */
  function modelsOf(provider) {
    var answer = provider.live ? asked[provider.id + "|" + kind] : null;
    var models = ((answer && answer.models) || []).slice();
    // The models its card names stay on offer beside what the endpoint lists (or instead of
    // it, while it cannot be reached).
    (provider.models || []).forEach(function (m) {
      if (!models.some(function (n) { return n.value === m.value; })) { models.push(m); }
    });
    var has = models.some(function (m) { return m.value === kept.model; });
    if (kept.model && provider.id === kept.provider && !has) {
      var words = String(labels.kept || "{model}").replace("{model}", function () { return kept.model; });
      models.push({value: kept.model, label: words});
    }
    return models;
  }

  /** Ask the page for an endpoint's models (once, or again with `refresh`), then draw again. */
  function ask(provider, refresh) {
    var key = provider.id + "|" + kind;
    var token = "m" + String(Math.random()).slice(2) + String(new Date().getTime());
    asked[key] = {loading: true, token: token,
      models: (asked[key] && asked[key].models) || null};
    listen(provider);
    window.__omniaModelWaiting[token] = function (payload) {
      var entry = asked[key];
      if (entry && entry.token !== token) {
        return;  // a newer request (Retry, a corrected key) answers instead
      }
      if (entry) {
        asked[key] = {
          token: token,
          models: payload.models || [],
          error: payload.error || "",
          hint: payload.hint || "",
        };
      }
      // Forgotten while on its way (a key was saved): the answer is not kept, and the
      // waiting pickers, drawn again, ask anew.
      tell(key);
    };
    window.omniaModelLoader({token: token, provider: provider.id, kind: kind, refresh: !!refresh});
  }

  /** Whether an endpoint's answer says why it has no list (an error, or nothing listed). */
  function failed(answer) {
    return !!answer && !answer.loading && (!!answer.error || !(answer.models || []).length);
  }

  function drawSource() {
    var choices = [{value: "remote", label: labels.remote}];
    if (lists.builtin.length) {
      choices.unshift({value: "builtin", label: labels.builtin});
    }
    if (inherit) {
      choices.unshift({value: "inherit", label: labels.inherit});
    }
    select(field(labels.source), choices, state.source, function (chosen) {
      picked = true;
      state.source = chosen;
      state.provider = "";
      state.model = "";
      draw();
      changed();
    });
  }

  /** An endpoint's own list: loading, its models with ↻, or why there are none with Retry. */
  function drawLive(provider, model) {
    var answer = answerOf(provider);
    var models = modelsOf(provider);
    if (answer && answer.loading && !models.length) {
      note(model, labels.loading || "", "omnia-ms-loading");
      return;
    }
    if (models.length) {
      if (!models.some(function (m) { return m.value === state.model; })) {
        state.model = models[0].value;
      }
      select(model, models, state.model, function (chosen) {
        state.model = chosen;
        changed();
      });
    }
    if (answer && answer.loading) {
      note(model, labels.loading || "", "omnia-ms-loading");
    } else if (failed(answer)) {
      note(model, answer.error || "", "omnia-ms-error");
      if (answer.hint) { note(model, answer.hint, "omnia-ms-hint"); }
      button(model, labels.retry || "", "", "omnia-ms-retry", function () { ask(provider, true); draw(); });
      return;
    } else if (!answer && !models.length) {
      note(model, labels.no_loader || "", "omnia-ms-error");
      return;
    }
    if (answer && !answer.loading) {
      button(model, "↻", labels.refresh || "", "omnia-ms-refresh", function () { ask(provider, true); draw(); });  // i18n: keep (a symbol)
    }
  }

  function drawModel(provider) {
    var model = field(labels.model);
    if (provider.live) {
      drawLive(provider, model);
      return;
    }
    var models = modelsOf(provider);
    if (models.length) {
      if (!models.some(function (m) { return m.value === state.model; })) {
        state.model = models[0].value;
      }
      select(model, models, state.model, function (chosen) {
        state.model = chosen;
        changed();
      });
    } else if (provider.note) {
      note(model, provider.note, "");
    } else {
      // A provider that names no model of its own: its default, never a box to type into.
      state.model = "";
      select(model, [{value: "", label: labels.model_default || ""}], "", function () {});
    }
  }

  /**
   * The compact layout's one select: Omnia's default, then each builtin engine's models, then
   * one group per remote provider with its models; an endpoint's group also says while its list
   * is coming, or why there is none, with an entry that asks again.
   */
  function drawCompact() {
    var entries = [];
    var items = [];
    var node = document.createElement("select");
    node.setAttribute("aria-label", labels.model || "");
    function add(parent, entry, label, disabled) {
      var item = document.createElement("option");
      item.value = String(entries.length);
      item.textContent = label;
      item.disabled = !!disabled;
      entries.push(entry);
      items.push(item);
      parent.appendChild(item);
    }
    function group(label) {
      var holder = document.createElement("optgroup");
      holder.label = label;
      node.appendChild(holder);
      return holder;
    }
    if (inherit) {
      add(node, {source: "inherit", provider: "", model: ""}, inherit.label || labels.inherit);
    }
    if (lists.builtin.length) {
      var builtin = group(labels.builtin);
      lists.builtin.forEach(function (provider) {
        var models = modelsOf(provider);
        if (!models.length) {
          add(builtin, {source: "builtin", provider: provider.id, model: ""}, provider.label);
        }
        models.forEach(function (m) {
          add(builtin, {source: "builtin", provider: provider.id, model: m.value},
            provider.label + " · " + m.label);
        });
      });
    }
    lists.remote.forEach(function (provider) {
      var holder = group(provider.label);
      var answer = answerOf(provider);
      var models = modelsOf(provider);
      models.forEach(function (m) {
        add(holder, {source: "remote", provider: provider.id, model: m.value}, m.label);
      });
      if (answer && answer.loading) {
        add(holder, {source: "remote", provider: provider.id, model: state.model, wait: true},
          labels.loading || "", true);
      } else if (failed(answer)) {
        add(holder, {source: "remote", provider: provider.id, model: state.model, wait: true},
          [answer.error, answer.hint].filter(Boolean).join(" "), true);
        add(holder, {source: "remote", provider: provider.id, action: "retry"},
          "↻ " + (labels.retry || ""));  // i18n: keep (a symbol before the word)
      } else if (provider.live && answer) {
        add(holder, {source: "remote", provider: provider.id, action: "retry"},
          "↻ " + (labels.refresh || ""));  // i18n: keep (a symbol before the word)
      } else if (provider.live && !models.length) {
        add(holder, {source: "remote", provider: provider.id, model: "", wait: true},
          labels.no_loader || "", true);
      } else if (!models.length) {
        // A provider that names no model of its own: its default (or why there is nothing
        // to pick, for a voice-less engine).
        add(holder, {source: "remote", provider: provider.id, model: ""},
          provider.note || labels.model_default || "");
      }
    });
    if (!lists.remote.length) {
      var none = document.createElement("option");
      none.disabled = true;
      none.textContent = labels.no_endpoint || "";
      group(labels.remote).appendChild(none);
    }
    // The entry on screen: the stored choice; else, while that endpoint's list is coming (or
    // failed), its line saying so; else that provider's first model; else the first model, as
    // the full layout starts on its first engine and model.
    function pick(test) {
      for (var index = 0; index < entries.length; index += 1) {
        if (test(entries[index])) { return index; }
      }
      return -1;
    }
    function mine(entry) {
      return !entry.action && entry.source === state.source && entry.provider === state.provider;
    }
    var at = pick(function (e) { return mine(e) && !e.wait && e.model === state.model; });
    if (at < 0) { at = pick(function (e) { return mine(e) && e.wait; }); }
    if (at < 0) { at = pick(function (e) { return mine(e) && !e.wait; }); }
    if (at < 0) { at = pick(function (e) { return !e.action && !e.wait; }); }
    if (at >= 0) {
      var chosen = entries[at];
      items[at].selected = true;
      state.source = chosen.source;
      state.provider = chosen.provider;
      if (!chosen.wait) { state.model = chosen.model; }
    }
    node.addEventListener("change", function () {
      var entry = entries[Number(node.value)];
      if (!entry) { return; }
      if (entry.action === "retry") {
        var provider = find(entry.provider) ||
          lists.remote.filter(function (p) { return p.id === entry.provider; })[0];
        if (provider) { ask(provider, true); }
        draw();  // back on the choice that stands, the list now coming
        return;
      }
      picked = true;
      state.source = entry.source;
      state.provider = entry.provider;
      state.model = entry.model;
      draw();
      changed();
    });
    box.appendChild(node);
  }

  function draw() {
    box.textContent = "";
    if (compact) {
      drawCompact();
      return;
    }
    drawSource();
    if (state.source === "inherit") {
      state.provider = "";
      state.model = "";
      var resolved = document.createElement("span");
      resolved.className = "omnia-ms-note omnia-ms-inherit";
      resolved.textContent = inherit.label || labels.inherit;
      box.appendChild(resolved);
      return;
    }
    var provider = find(state.provider);
    if (!provider) {
      provider = lists[state.source][0] || null;
      state.provider = provider ? provider.id : "";
    }
    var engine = field(state.source === "remote" ? labels.endpoint : labels.engine);
    if (!provider) {
      var none = select(engine, [{value: "", label: labels.no_endpoint}], "", function () {});
      none.disabled = true;
      return;
    }
    select(engine, lists[state.source].map(function (p) {
      return {value: p.id, label: p.label};
    }), state.provider, function (chosen) {
      picked = true;
      state.provider = chosen;
      state.model = "";
      draw();
      changed();
    });
    drawModel(provider);
  }

  draw();
  return {
    element: box,
    value: function () { return {provider: state.provider, model: state.model}; },
    source: function () { return state.source; },
  };
}
