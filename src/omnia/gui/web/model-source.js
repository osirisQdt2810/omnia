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
 * The learner never types a model name. A builtin engine lists its sizes and a cloud provider the
 * models Omnia knows; one of the learner's own endpoints (`live`) is asked for its models through
 * the page's `window.omniaModelLoader({token, provider, kind, refresh})`, and Python answers with
 * `omniaModelSourceLoaded(token, {models, error, hint})`. The answer is kept per endpoint and kind
 * for the page's life (↻ asks again); while it comes the control says so, and when the endpoint
 * cannot be reached or lists nothing it says why, with Retry. A stored model the list does not
 * offer stays selectable as "{model} (saved)".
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
 * Build the picker.
 * @param {!Object} sources {builtin: [{id, label, models: [{value, label}], note}], remote:
 *     [...], inherit: {label}}. A provider with no models takes a typed one, or shows its
 *     `note` instead when it has one (a voice-less engine). `inherit`, when present, offers
 *     Omnia's default, its label saying what that resolves to now.
 * @param {?Object} value {provider, model} to start on ("" model: the provider's own; both "":
 *     Omnia's default, when offered). A stored model the provider does not list is kept, and
 *     so is a stored provider neither source lists (a removed endpoint, a newer build's engine):
 *     it is offered under Remote, marked, rather than swapped for the first one silently.
 * @param {!Object} labels The control's words: source, builtin, remote, inherit, engine,
 *     endpoint, model, model_default, no_endpoint, kept ("{model} (saved)").
 * @param {?function(!Object)=} onChange Called with the new value after each change made in it.
 *     `labels` also carries loading, retry, refresh, no_loader for an endpoint's live list.
 * @return {{element: !Element, value: function(): !Object, source: function(): string}}
 *     `source` is the source on screen: "inherit", "builtin" or "remote". A blank pair is
 *     Omnia's default only while it is "inherit"; under Remote it means no endpoint exists yet.
 */
function omniaModelSource(sources, value, labels, onChange) {
  var lists = {builtin: (sources && sources.builtin) || [], remote: (sources && sources.remote) || []};
  var inherit = (sources && sources.inherit) || null;
  var start = value || {};
  var state = {source: "builtin", provider: start.provider || "", model: start.model || ""};
  var listed = function (id) {
    return lists.builtin.concat(lists.remote).some(function (p) { return p.id === id; });
  };
  if (state.provider && !listed(state.provider)) {
    var keptLabel = String(labels.kept || "{model}").replace("{model}", state.provider);
    lists.remote = lists.remote.concat([{id: state.provider, label: keptLabel, models: []}]);
  }
  if (lists.remote.some(function (p) { return p.id === state.provider; })) {
    state.source = "remote";
  } else if (inherit && !state.provider && !state.model) {
    state.source = "inherit";
  }
  // The stored model of the provider it was stored for, kept on offer while that is chosen.
  var kept = {provider: state.provider, model: state.model};
  var kind = (sources && sources.kind) || "";
  // Whether the learner picked a source or provider here: only then may a list that comes later
  // change the value (merely opening a picker never does).
  var picked = false;
  // Each endpoint's answer, by "provider|kind", shared by every picker on the page.
  var asked = window.__omniaModelLists = window.__omniaModelLists || {};
  window.__omniaModelWaiting = window.__omniaModelWaiting || {};
  var box = document.createElement("div");
  box.className = "omnia-ms";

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

  function select(parent, options, chosen, onPick) {
    var node = document.createElement("select");
    options.forEach(function (option) {
      var item = document.createElement("option");
      item.value = option.value;
      item.textContent = option.label;
      item.selected = option.value === chosen;
      node.appendChild(item);
    });
    node.addEventListener("change", function () { onPick(node.value); });
    parent.appendChild(node);
    return node;
  }

  /** The provider's models (an endpoint's own list once it answered), with its stored one when
   * the list does not offer it. */
  function modelsOf(provider) {
    var answer = provider.live ? asked[provider.id + "|" + kind] : null;
    var models = ((answer && answer.models) || []).slice();
    // The models its card names stay on offer beside what the endpoint lists (or instead of
    // it, while it cannot be reached).
    (provider.models || []).forEach(function (m) {
      if (!models.some(function (n) { return n.value === m.value; })) { models.push(m); }
    });
    var listed = models.some(function (m) { return m.value === kept.model; });
    if (kept.model && provider.id === kept.provider && !listed) {
      var words = String(labels.kept || "{model}").replace("{model}", kept.model);
      models.push({value: kept.model, label: words});
    }
    return models;
  }

  /** Ask the page for an endpoint's models (once, or again with `refresh`), then draw again. */
  function ask(provider, refresh) {
    var key = provider.id + "|" + kind;
    var token = "m" + String(Math.random()).slice(2) + String(new Date().getTime());
    asked[key] = {loading: true, models: (asked[key] && asked[key].models) || null};
    window.__omniaModelWaiting[token] = function (payload) {
      asked[key] = {
        models: payload.models || [],
        error: payload.error || "",
        hint: payload.hint || "",
      };
      if (state.provider === provider.id) {
        // The list just came: the model on screen may be its first one now, as a list known at
        // once would have shown; whoever drew the picker is told, as for any change.
        var before = state.model;
        draw();
        if (picked && state.model !== before) { changed(); }
      }
    };
    window.omniaModelLoader({token: token, provider: provider.id, kind: kind, refresh: !!refresh});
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

  /** An endpoint's own list: loading, its models with ↻, or why there are none with Retry. */
  function drawLive(provider, model) {
    var key = provider.id + "|" + kind;
    var answer = asked[key];
    if (!answer && typeof window.omniaModelLoader === "function" && kind) {
      ask(provider, false);
      answer = asked[key];
    }
    var models = modelsOf(provider);
    if (answer && answer.loading && !models.length) {
      note(model, labels.loading || "", "omnia-ms-loading");
      return;
    }
    if (models.length) {
      if (!models.some(function (m) { return m.value === state.model; })) {
        state.model = models[0].value;
      }
      select(model, models, state.model, function (value) {
        state.model = value;
        changed();
      });
    }
    if (answer && answer.loading) {
      note(model, labels.loading || "", "omnia-ms-loading");
    } else if (answer && (answer.error || !(answer.models || []).length)) {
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

  function drawSource() {
    var options = [
      {value: "builtin", label: labels.builtin},
      {value: "remote", label: labels.remote},
    ];
    if (inherit) {
      options.unshift({value: "inherit", label: labels.inherit});
    }
    select(field(labels.source), options, state.source, function (chosen) {
      picked = true;
      state.source = chosen;
      state.provider = "";
      state.model = "";
      draw();
      changed();
    });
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
      select(model, models, state.model, function (value) {
        state.model = value;
        changed();
      });
    } else if (provider.note) {
      var note = document.createElement("span");
      note.className = "omnia-ms-note";
      note.textContent = provider.note;
      model.appendChild(note);
    } else {
      // A provider that names no model of its own: its default, never a box to type into.
      state.model = "";
      select(model, [{value: "", label: labels.model_default || ""}], "", function () {});
    }
  }

  function draw() {
    box.textContent = "";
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
