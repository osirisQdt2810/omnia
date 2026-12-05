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
 * line: Omnia's default, saying what it resolves to; every builtin engine's models; every remote
 * provider. A remote provider names its model beside it, as the full layout does. Neither offers
 * Builtin where there is no builtin engine for the kind: a source with nothing in it is a dead
 * end.
 */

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
 * @param {?Object=} options {compact: true} for the one-select layout.
 * @return {{element: !Element, value: function(): !Object, source: function(): string}}
 *     `source` is the source on screen: "inherit", "builtin" or "remote". A blank pair is
 *     Omnia's default only while it is "inherit"; under Remote it means no endpoint exists yet.
 */
function omniaModelSource(sources, value, labels, onChange, options) {
  var lists = {builtin: (sources && sources.builtin) || [], remote: (sources && sources.remote) || []};
  var inherit = (sources && sources.inherit) || null;
  var compact = !!(options && options.compact);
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

  /** The provider's models, with its stored one when the list does not offer it. */
  function modelsOf(provider) {
    var models = (provider.models || []).slice();
    var listed = models.some(function (m) { return m.value === kept.model; });
    if (kept.model && provider.id === kept.provider && models.length && !listed) {
      var words = String(labels.kept || "{model}").replace("{model}", kept.model);
      models.push({value: kept.model, label: words});
    }
    return models;
  }

  function drawSource() {
    var options = [{value: "remote", label: labels.remote}];
    if (lists.builtin.length) {
      options.unshift({value: "builtin", label: labels.builtin});
    }
    if (inherit) {
      options.unshift({value: "inherit", label: labels.inherit});
    }
    select(field(labels.source), options, state.source, function (picked) {
      state.source = picked;
      state.provider = "";
      state.model = "";
      draw();
      changed();
    });
  }

  function drawModel(provider) {
    var model = field(labels.model);
    var models = modelsOf(provider);
    if (models.length) {
      if (!models.some(function (m) { return m.value === state.model; })) {
        state.model = models[0].value;
      }
      select(model, models, state.model, function (picked) {
        state.model = picked;
        changed();
      });
    } else if (provider.note) {
      var note = document.createElement("span");
      note.className = "omnia-ms-note";
      note.textContent = provider.note;
      model.appendChild(note);
    } else {
      var input = document.createElement("input");
      input.type = "text";
      input.value = state.model;
      input.placeholder = labels.model_default || "";
      input.addEventListener("change", function () {
        state.model = input.value.trim();
        changed();
      });
      model.appendChild(input);
    }
  }

  /**
   * The compact layout's one select: Omnia's default, then each builtin engine's models, then
   * each remote provider, whose model `drawModel` names beside it.
   */
  function drawCompact() {
    var entries = [];
    var items = [];
    var node = document.createElement("select");
    node.setAttribute("aria-label", labels.model || "");
    function add(parent, entry, label) {
      var item = document.createElement("option");
      item.value = String(entries.length);
      item.textContent = label;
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
          add(builtin, {source: "builtin", provider: provider.id, model: null}, provider.label);
        }
        models.forEach(function (m) {
          add(builtin, {source: "builtin", provider: provider.id, model: m.value},
            provider.label + " \u00b7 " + m.label);
        });
      });
    }
    var remote = group(labels.remote);
    lists.remote.forEach(function (provider) {
      add(remote, {source: "remote", provider: provider.id, model: null}, provider.label);
    });
    if (!lists.remote.length) {
      var none = document.createElement("option");
      none.disabled = true;
      none.textContent = labels.no_endpoint || "";
      remote.appendChild(none);
    }
    // The entry on screen: the stored choice; else that provider's first entry; else the first
    // one, as the full layout starts on its first engine and model.
    function same(entry) {
      return entry.source === state.source && entry.provider === state.provider;
    }
    var at = -1;
    var first = -1;
    entries.forEach(function (entry, index) {
      if (!same(entry)) { return; }
      if (first < 0) { first = index; }
      if (at < 0 && (entry.model === null || entry.model === state.model)) { at = index; }
    });
    if (at < 0) { at = first >= 0 ? first : entries.length ? 0 : -1; }
    if (at >= 0) {
      var chosen = entries[at];
      items[at].selected = true;
      state.source = chosen.source;
      state.provider = chosen.provider;
      if (chosen.model !== null) { state.model = chosen.model; }
    }
    node.addEventListener("change", function () {
      var entry = entries[Number(node.value)];
      if (!entry) { return; }
      var moved = entry.provider !== state.provider || entry.source !== state.source;
      state.source = entry.source;
      state.provider = entry.provider;
      state.model = entry.model !== null ? entry.model : moved ? "" : state.model;
      draw();
      changed();
    });
    box.appendChild(node);
    var provider = at >= 0 && entries[at].model === null && state.source !== "inherit"
      ? find(state.provider) : null;
    if (provider) { drawModel(provider); }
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
    }), state.provider, function (picked) {
      state.provider = picked;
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
