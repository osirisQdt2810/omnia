/**
 * @fileoverview The two-source model picker: Builtin → a provider → its model, or Remote → an
 * endpoint → its model.
 *
 * One control for every place a model is chosen (the speech playground, the Pronunciation
 * check's re-check, and later the other pickers). ES5 and self-contained: the reviewer evaluates
 * it inside a snippet of its own. What it offers comes from Python
 * (`core/providers/views/model_sources.py`), each provider already tagged `builtin::<name>` or
 * `remote::<name>`, and so do all its words (`labels`). The value it gives back is the plain
 * `{provider, model}` pair the provider hub is asked with; the tags are display only.
 */

/**
 * Build the picker.
 * @param {!Object} sources {builtin: [{id, label, models: [{value, label}]}], remote: [...]}.
 * @param {?Object} value {provider, model} to start on ("" model: the provider's own).
 * @param {!Object} labels The control's words: source, builtin, remote, engine, endpoint, model,
 *     model_default, no_endpoint.
 * @return {{element: !Element, value: function(): !Object}}
 */
function omniaModelSource(sources, value, labels) {
  var lists = {builtin: (sources && sources.builtin) || [], remote: (sources && sources.remote) || []};
  var start = value || {};
  var state = {source: "builtin", provider: start.provider || "", model: start.model || ""};
  if (lists.remote.some(function (p) { return p.id === state.provider; })) {
    state.source = "remote";
  }
  var box = document.createElement("div");
  box.className = "omnia-ms";

  function find(id) {
    return lists[state.source].filter(function (p) { return p.id === id; })[0] || null;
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

  function select(parent, options, chosen, onChange) {
    var node = document.createElement("select");
    options.forEach(function (option) {
      var item = document.createElement("option");
      item.value = option.value;
      item.textContent = option.label;
      item.selected = option.value === chosen;
      node.appendChild(item);
    });
    node.addEventListener("change", function () { onChange(node.value); });
    parent.appendChild(node);
    return node;
  }

  function draw() {
    box.textContent = "";
    var provider = find(state.provider);
    if (!provider) {
      provider = lists[state.source][0] || null;
      state.provider = provider ? provider.id : "";
    }
    select(field(labels.source), [
      {value: "builtin", label: labels.builtin},
      {value: "remote", label: labels.remote},
    ], state.source, function (picked) {
      state.source = picked;
      state.provider = "";
      state.model = "";
      draw();
    });
    var engine = field(state.source === "remote" ? labels.endpoint : labels.engine);
    if (!lists[state.source].length) {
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
    });
    var models = provider ? provider.models || [] : [];
    var model = field(labels.model);
    if (models.length) {
      if (!models.some(function (m) { return m.value === state.model; })) {
        state.model = models[0].value;
      }
      select(model, models, state.model, function (picked) { state.model = picked; });
    } else {
      var input = document.createElement("input");
      input.type = "text";
      input.value = state.model;
      input.placeholder = labels.model_default || "";
      input.addEventListener("change", function () { state.model = input.value.trim(); });
      model.appendChild(input);
    }
  }

  draw();
  return {
    element: box,
    value: function () { return {provider: state.provider, model: state.model}; },
  };
}
