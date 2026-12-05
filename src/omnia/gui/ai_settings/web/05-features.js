
  /**
   * AI settings page — part 5 of 6 of the page IIFE.
   * The Per feature subtab: one card per feature that does AI work, and for each kind it uses
   * a provider + model of its own, or Omnia's default (ADR-034).
   */

  // The cards as presets_data last answered them; null until the first answer arrives.
  let featureCards = null;

  /**
   * Take a presets_data / set_preset reply: the cards. (The speech-to-text engines and sizes
   * their pickers offer come with the baked catalog, as CATALOG.stt.)
   * @param {?Object} res {features, error?}.
   */
  function applyPresets(res) {
    if (res && res.features) {
      featureCards = res.features;
    }
  }

  /**
   * A kind as its own subtab names it.
   * @param {string} kind text | image | stt
   * @return {string}
   */
  function kindLabel(kind) {
    if (kind === "image") {
      return t("Image", "Hình ảnh");
    }
    if (kind === "stt") {
      return t("Speech recognition", "Nhận dạng giọng nói");
    }
    return t("Text", "Văn bản");
  }

  /**
   * What Omnia's default currently is for a kind, as "provider · model".
   * @param {string} kind text | image | stt
   * @return {string}
   */
  function omniaDefaultLabel(kind) {
    const def = acctDefaults[kind] || {provider: "", model: ""};
    if (!def.provider) {
      return t("Omnia’s default", "Mặc định của Omnia");
    }
    const choice = def.model ? def.provider + " · " + def.model : def.provider;
    return t("Omnia’s default ({choice})", "Mặc định của Omnia ({choice})", {choice: choice});
  }

  /** Render every card (or the reason there are none) into the Per feature list. */
  function renderFeatures() {
    featureListEl.innerHTML = "";
    if (!featureCards) {
      featureListEl.innerHTML =
        '<div class="sn-acct-empty">' + esc(t("Loading…", "Đang tải…")) + "</div>";
      return;
    }
    if (!featureCards.length) {
      featureListEl.innerHTML =
        '<div class="sn-acct-empty">' +
        esc(t("No feature uses AI yet.", "Chưa có tính năng nào dùng AI.")) +
        "</div>";
      return;
    }
    featureCards.forEach(function (card) {
      featureListEl.appendChild(featureCard(card));
    });
  }

  /**
   * One feature's card: its name, whether it is on, its usage line, Details →, and a row per
   * kind it uses.
   * @param {!Object} card {id, name, usage, guide, enabled, needs}.
   * @return {!HTMLElement}
   */
  function featureCard(card) {
    const box = document.createElement("div");
    box.className = "sn-acct-section sn-feature-card";
    const head = document.createElement("div");
    head.className = "sn-feature-head";
    const name = document.createElement("span");
    name.className = "sn-feature-name";
    name.textContent = card.name;
    head.appendChild(name);
    if (!card.enabled) {
      const off = document.createElement("span");
      off.className = "sn-feature-off";
      off.textContent = t("Off", "Tắt");
      off.title = t(
        "Switched off — its choices apply once you turn it on.",
        "Đang tắt — lựa chọn ở đây có tác dụng khi bạn bật nó."
      );
      head.appendChild(off);
    }
    if (card.guide) {
      const details = document.createElement("button");
      details.type = "button";
      details.className = "sn-btn sn-feature-details";
      details.textContent = t("Details →", "Chi tiết →");
      details.addEventListener("click", function () {
        send("open_feature_guide", {id: card.id}, null);
      });
      head.appendChild(details);
    }
    box.appendChild(head);
    if (card.usage) {
      const usage = document.createElement("div");
      usage.className = "sn-feature-usage";
      usage.textContent = card.usage;
      box.appendChild(usage);
    }
    (card.needs || []).forEach(function (need) {
      box.appendChild(needRow(card.id, need));
    });
    return box;
  }

  /**
   * One kind a feature uses: what it does with it, then its provider and model.
   *
   * The provider select leads with Omnia's default, named with what that currently is; a
   * model only means something on the provider it was picked for, so it is offered only once
   * a provider is chosen.
   * @param {string} pluginId The feature's id.
   * @param {!Object} need {kind, purpose, provider, model}.
   * @return {!HTMLElement}
   */
  function needRow(pluginId, need) {
    const wrap = document.createElement("div");
    wrap.className = "sn-feature-need";
    const what = document.createElement("div");
    what.className = "sn-acct-default-title";
    const kind = document.createElement("span");
    kind.className = "sn-feature-kind";
    kind.textContent = kindLabel(need.kind);
    what.appendChild(kind);
    what.appendChild(document.createTextNode(" — " + need.purpose));
    wrap.appendChild(what);

    const row = document.createElement("div");
    row.className = "sn-acct-default-row";
    // Each provider wears its builtin:: / remote:: tag (ProviderLabels, as the defaults' pickers
    // show it), builtin ones first; the stored value stays the plain id.
    const tagged = kindProviders(need.kind).map(function (p) {
      return {value: p, label: providerTag(need.kind, p).label, builtin: providerTag(need.kind, p).builtin};
    });
    const provOpts = [{value: "", label: omniaDefaultLabel(need.kind)}].concat(
      tagged.filter(function (o) { return o.builtin; }),
      tagged.filter(function (o) { return !o.builtin; })
    );
    const prov = labeledCell(t("Provider", "Nhà cung cấp"));
    fillCellSelect(prov.cell, "sn-acct-default-sel", provOpts, need.provider, function (value) {
      savePreset(pluginId, need.kind, value, "");
    });
    const mdl = labeledCell(t("Model", "Model"));
    if (!need.provider) {
      const note = document.createElement("span");
      note.className = "sn-acct-default-note";
      note.textContent = t("— follows Omnia’s default —", "— theo mặc định của Omnia —");
      mdl.cell.appendChild(note);
    } else {
      fillModelCell(mdl.cell, need.kind, need.provider, need.model, true, function (value) {
        savePreset(pluginId, need.kind, need.provider, value);
      });
    }
    row.appendChild(prov.label);
    row.appendChild(mdl.label);
    wrap.appendChild(row);
    return wrap;
  }

  /**
   * Store one feature's choice for one kind, then redraw from the cards the reply carries.
   * @param {string} pluginId The feature's id.
   * @param {string} kind text | image | stt
   * @param {string} provider "" for Omnia's default.
   * @param {string} model "" for the provider's configured model.
   */
  function savePreset(pluginId, kind, provider, model) {
    send(
      "set_preset",
      {plugin: pluginId, kind: kind, provider: provider, model: model},
      function (res) {
        applyPresets(res);
        const error = res && res.error;
        featuresMsgEl.className = error ? "sn-msg sn-err" : "sn-msg";
        featuresMsgEl.textContent = error || t("Saved", "Đã lưu");
        renderFeatures();
      }
    );
  }
