
  /**
   * AI settings page — part 3 of 6 of the page IIFE.
   * The 🔑 Keys subtab: one card per credentialed provider we ship and per endpoint the user
   * added, the "Add endpoint" row, model listing (each model row with its CPU | GPU on an
   * omnia-infer) and GPU control for an endpoint, and the OpenRouter quota bar.
   */

  // --- Keys subtab -----------------------------------------------------------------
  // Per-provider credential cards: masked key/secret inputs with an eye reveal, an inline
  // Save (or Browse for a file field), an honest quota story (a live bar only for OpenRouter;
  // a note for providers whose quota lives in their console), and a console link.

  /**
   * Apply an add/remove reply: the Keys cards, the provider list the default picker is built
   * from, and the central defaults.
   *
   * The catalog is baked when the dialog opens, so without this a removed endpoint stayed
   * selectable in the default picker — and choosing a model for it wrote its section
   * back, resurrecting in Keys an endpoint whose key had already been shredded. A newly added
   * one, conversely, could not be chosen as a default until the dialog was reopened.
   * @param {?Object} res The reply from add_endpoint / remove_endpoint.
   */
  function applyEndpointChange(res) {
    // An endpoint added or removed: the model pickers ask the endpoints anew.
    if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
    applyEndpointCatalog(res);
    if (res && res.defaults) {
      acctDefaults = res.defaults;
    }
    renderKeys(res);
  }

  /**
   * Render the Keys subtab from the account_keys response.
   * @param {?Object} res {providers: [{id, label, console, credit, note, active, fields}]}.
   */
  function renderKeys(res) {
    keysData = (res && res.providers) || [];
    // New cards ask for their lists anew: a list still on its way for a card drawn over (an
    // endpoint removed meanwhile) must not keep the new card from asking.
    Object.keys(modelsLoading).forEach(function (provider) { delete modelsLoading[provider]; });
    keysEl.innerHTML = "";
    if (!keysData.length) {
      keysEl.innerHTML =
        '<div class="sn-acct-empty">' +
        esc(t("No managed providers.", "Không có nhà cung cấp nào để quản lý.")) +
        "</div>";
      return;
    }
    keysData.forEach(function (card) {
      keysEl.appendChild(keyCard(card));
    });
    keysEl.appendChild(addEndpointRow());
  }

  /**
   * The "add your own endpoint" row, under the cards.
   *
   * Under rather than above: the shipped providers are what most profiles use, and a form for
   * a thing you probably do not have should not be the first thing in the list.
   *
   * The reply carries the refreshed cards, so the new card is on screen as part of the click
   * that made it. Refetching instead would leave a window in which the page and the config
   * disagree about what exists.
   * @return {!HTMLElement}
   */
  function addEndpointRow() {
    const row = document.createElement("div");
    row.className = "sn-key-add";

    const input = document.createElement("input");
    input.type = "text";
    input.className = "sn-key-add-name";
    input.placeholder = t("Name your endpoint — e.g. my-gpu-box", "Đặt tên cho endpoint — vd. my-gpu-box");

    const button = document.createElement("button");
    button.type = "button";
    button.className = "sn-btn sn-key-add-btn";
    button.textContent = t("Add endpoint", "Thêm endpoint");

    const status = document.createElement("span");
    status.className = "sn-key-add-status";

    const submit = function () {
      const label = input.value.trim();
      if (!label) {
        status.textContent = t("Give it a name first.", "Hãy đặt tên trước đã.");
        input.focus();
        return;
      }
      button.disabled = true;
      status.textContent = t("Adding…", "Đang thêm…");
      send("add_endpoint", {label: label}, function (res) {
        button.disabled = false;
        if (!res || res.error) {
          // The server's own words: "already an endpoint called X" is more use than a
          // generic failure, and it is the message that tells the user what to change.
          status.textContent = (res && res.error) || t("Could not add.", "Không thêm được.");
          return;
        }
        input.value = "";
        status.textContent = "";
        applyEndpointChange(res);
      });
    };
    button.addEventListener("click", submit);
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        ev.preventDefault();
        submit();
      }
    });

    row.appendChild(input);
    row.appendChild(button);
    row.appendChild(status);
    return row;
  }

  /**
   * The chip after a card's title: "active" for Omnia's default text provider once it is set
   * up; "not set up" while it is the default with nothing filled in, said in a neutral grey
   * (a fresh profile is not an error); none otherwise.
   * @param {!Object} card The provider card payload ({active, unset}).
   * @return {?HTMLElement}
   */
  function keyChip(card) {
    if (!card.active && !card.unset) {
      return null;
    }
    const chip = document.createElement("span");
    chip.className = "sn-key-chip" + (card.active ? "" : " sn-key-chip-unset");
    chip.textContent = card.active
      ? t("active", "đang dùng") // i18n: keep (a provider in use; elsewhere "active" is a running plugin)
      : t("not set up", "chưa thiết lập");
    return chip;
  }

  /**
   * Build one provider's credential card: a header (title + active chip on the left; status, an
   * endpoint's ✕ Remove and an inline Save on the right), its credential field rows, then the
   * credit/quota block. ONE Save per card; keeping it in the header row (rather than a separate
   * footer) makes the card compact so several cards fit without pushing the dialog off-screen.
   * @param {!Object} card The provider card payload.
   * @return {!HTMLElement}
   */
  function keyCard(card) {
    const el = document.createElement("div");
    el.className = "sn-key-card";
    el.dataset.provider = card.id;

    const head = document.createElement("div");
    head.className = "sn-key-head";
    const title = document.createElement("div");
    title.className = "sn-key-title";
    title.textContent = card.label;
    head.appendChild(title);
    const chip = keyChip(card);
    if (chip) {
      head.appendChild(chip);
    }
    // Status, Remove and Save pushed to the far right of the header, together: the name and
    // its chip read on the left, what you can do to the card on the right (one Save per card;
    // a file field already persists on Browse).
    const actions = document.createElement("div");
    actions.className = "sn-key-actions";
    const status = document.createElement("span");
    status.className = "sn-key-status";
    actions.appendChild(status);
    const save = document.createElement("button");
    save.type = "button";
    save.className = "sn-btn sn-btn-primary sn-key-save";
    save.textContent = t("Save", "Lưu");
    save.addEventListener("click", function () {
      saveKeyCard(card, el, status);
    });
    if (card.custom) {
      // Only on an endpoint the user added. A shipped provider has no Remove, because
      // removing `gemini` would mean removing support for it rather than a setting.
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "sn-iconbtn sn-key-remove";
      remove.textContent = "✕";
      remove.title = t("Remove this endpoint", "Gỡ endpoint này");
      remove.setAttribute("aria-label", remove.title);
      remove.addEventListener("click", function () {
        // Confirmed, because it also deletes the stored key and there is no undo.
        if (!window.confirm(t("Remove “{name}” and its saved key?", "Gỡ “{name}” cùng key đã lưu của nó?", {name: card.label}))) {
          return;
        }
        remove.disabled = true;
        send("remove_endpoint", {provider: card.id}, function (res) {
          if (!res || res.error) {
            remove.disabled = false;
            window.alert((res && res.error) || t("Could not remove.", "Không gỡ được."));
            return;
          }
          applyEndpointChange(res);
        });
      });
      actions.appendChild(remove);
    }
    actions.appendChild(save);
    head.appendChild(actions);
    el.appendChild(head);
    if (card.local_runtime) {
      // An endpoint at the address of this computer's omnia-infer (ADR-068).
      const local = document.createElement("div");
      local.className = "sn-key-local";
      local.textContent = t(
        "This is this computer's omnia-infer (Local models).",
        "Đây là omnia-infer trên máy tính này (Model trên máy).");
      el.appendChild(local);
    }

    (card.fields || []).forEach(function (f) {
      el.appendChild(keyField(card.id, f));
    });

    // An endpoint whose ids belong to its operator lists them itself (GET /models): its model
    // fields are lists of what it serves, asked for when the card is drawn (and again after a
    // Save, or each time the learner opens one of the lists). Nothing is typed; the model a card
    // already holds stays on offer, marked, when the server does not list it.
    if ((card.fields || []).some(function (f) { return f.type === "model"; })) {
      el.appendChild(modelsRow(card, el));
      // The same server may free its GPU on request (omnia-infer does): the row asks it.
      el.appendChild(serverRow(card, el));
      // omnia-infer says what it can run: each row becomes its list of models, installed or
      // not, beside CPU | GPU, and a download Save starts shows under them
      // (05-installed-models.js).
      el.appendChild(servingBlock());
      const url = (card.fields || []).filter(function (f) { return f.key === "base_url"; })[0];
      const key = (card.fields || []).filter(function (f) { return f.key === "api_key"; })[0];
      if (url && url.value) {
        loadEndpointModels(card.id, el, true);
        if (key && key.value) {
          sendEndpointServer("endpoint_server_settings", card.id, el, {auto: true});
          loadEndpointCapabilities(card.id, el, true);
        }
      }
    }

    el.appendChild(keyCredit(card));
    return el;
  }

  /**
   * The line that says what the endpoint listed (its model fields fill in themselves).
   * @param {!Object} card The provider card payload.
   * @param {!HTMLElement} el The card element.
   * @return {!HTMLElement}
   */
  function modelsRow(card, el) {
    const row = document.createElement("div");
    row.className = "sn-key-field sn-key-models";
    const label = document.createElement("div");
    label.className = "sn-key-label";
    label.textContent = t("Models", "Model");
    row.appendChild(label);
    const controls = document.createElement("div");
    controls.className = "sn-key-controls";
    const note = document.createElement("span");
    note.className = "sn-key-models-note sn-key-models-count";
    controls.appendChild(note);
    row.appendChild(controls);
    return row;
  }

  /**
   * The GPU row: "■ Stop GPU now", and "Auto-stop after [N] min" with Apply. Both talk to the
   * server's own remote control, which a stock OpenAI-compatible server does not have; the
   * receiver then hides them and says so.
   * @param {!Object} card The provider card payload.
   * @param {!HTMLElement} el The card element.
   * @return {!HTMLElement}
   */
  function serverRow(card, el) {
    const row = document.createElement("div");
    row.className = "sn-key-field sn-key-server";
    row.appendChild(keyLabel("GPU", t(  // i18n: keep (an acronym, the same in both)
      "Frees the server's GPU now, or sets how many minutes an unused model keeps it before the server stops it. Only a server with remote control (omnia-infer) offers this.",
      "Giải phóng GPU của server ngay, hoặc đặt số phút một model không dùng còn giữ GPU trước khi server dừng nó. Chỉ server có điều khiển từ xa (omnia-infer) mới có mục này.")));
    const controls = document.createElement("div");
    controls.className = "sn-key-controls";
    const actions = document.createElement("span");
    actions.className = "sn-key-server-actions";
    const stop = document.createElement("button");
    stop.type = "button";
    stop.className = "sn-btn sn-key-stop-gpu";
    stop.textContent = t("■ Stop GPU now", "■ Dừng GPU ngay");
    stop.title = t("Stop the models running on this server now, freeing its GPU", "Dừng ngay các model đang chạy trên server này để giải phóng GPU");
    stop.addEventListener("click", function () {
      stop.disabled = true;
      sendEndpointServer("endpoint_stop_gpu", card.id, el, {}, t("Stopping…", "Đang dừng…"));
    });
    const after = document.createElement("span");
    after.className = "sn-key-server-text";
    after.textContent = t("Auto-stop after", "Tự dừng sau");
    const idle = document.createElement("input");
    idle.type = "number";
    idle.className = "sn-input-num sn-key-idle";
    idle.min = "1";
    idle.max = "1440";
    idle.step = "1";
    idle.title = t("Minutes an unused model keeps the GPU before the server stops it", "Số phút một model không dùng còn giữ GPU trước khi server dừng nó");
    const unit = document.createElement("span");
    unit.className = "sn-key-server-text";
    unit.textContent = t("min", "phút");
    const apply = document.createElement("button");
    apply.type = "button";
    apply.className = "sn-btn sn-key-idle-apply";
    apply.textContent = t("Apply", "Áp dụng");
    apply.addEventListener("click", function () {
      apply.disabled = true;
      sendEndpointServer("endpoint_server_settings", card.id, el,
                         {minutes: idle.value.trim()}, t("Saving…", "Đang lưu…"));
    });
    // What is LOADED on the GPU now: filled from the server's catalog
    // (05-installed-models.js, gpuRowFollows).
    const state = document.createElement("span");
    state.className = "sn-key-server-text sn-key-gpu-state";
    [stop, state, after, idle, unit, apply].forEach(function (part) {
      actions.appendChild(part);
    });
    const note = document.createElement("span");
    note.className = "sn-key-models-note sn-key-server-note";
    controls.appendChild(actions);
    controls.appendChild(note);
    row.appendChild(controls);
    return row;
  }

  /**
   * Send a remote-control op for the card's server, with the Base URL + key in the card now.
   * @param {string} op endpoint_server_settings or endpoint_stop_gpu.
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {!Object} extra More payload ({auto} or {minutes}).
   * @param {string=} pending The note to show while it runs.
   */
  function sendEndpointServer(op, provider, el, extra, pending) {
    const value = function (key) {
      const input = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      return input ? input.value.trim() : "";
    };
    const note = el.querySelector(".sn-key-server-note");
    if (note && pending) {
      note.className = "sn-key-models-note sn-key-server-note";
      note.textContent = pending;
    }
    if (el._gpuOnly && (op === "endpoint_stop_gpu" || "minutes" in extra)) {
      // A server that runs each model in its own mode stops, and times out, only the GPU's
      // models from this row (ADR-067).
      extra = Object.assign({device: "gpu"}, extra);
    }
    send(op, Object.assign({provider: provider, base_url: value("base_url"),
                            api_key: value("api_key")}, extra), null);
  }

  /**
   * Receive a remote-control result: the idle timeout, a save, a stop, no support, or an error.
   * @param {string} provider The card's provider id.
   * @param {!Object} res {idle_timeout_minutes, saved?} |
   *     {stopped} | {unsupported} | {error}.
   */
  window.__snEndpointServer = function (provider, res) {
    const el = Array.prototype.filter.call(
      document.querySelectorAll(".sn-key-card"),
      function (card) { return card.dataset.provider === provider; })[0];
    if (!el) {
      return;
    }
    const note = el.querySelector(".sn-key-server-note");
    const actions = el.querySelector(".sn-key-server-actions");
    const idle = el.querySelector(".sn-key-idle");
    // Usable again after an answer: Stop unless nothing is loaded on the GPU, Apply unless the
    // card may not change the server's settings (05-installed-models.js, gpuRowFollows).
    const stop = el.querySelector(".sn-key-stop-gpu");
    if (stop) {
      stop.disabled = !!el._gpuStopOff;
    }
    const apply = el.querySelector(".sn-key-idle-apply");
    if (apply) {
      apply.disabled = !!el._serverSettingsOff;
    }
    const say = function (text, state) {
      if (note) {
        note.className = "sn-key-models-note sn-key-server-note" + (state ? " " + state : "");
        note.textContent = text;
      }
    };
    res = res || {};
    if (actions) {
      // Shown again on any other answer: the Base URL may have been fixed and saved since.
      actions.hidden = !!res.unsupported;
    }
    if (res.unsupported) {
      say(t("This server is not an omnia-infer: it has no GPU control.", "Server này không phải omnia-infer: không có điều khiển GPU."), "");
    } else if (res.error) {
      say(res.error, "sn-err");
    } else if (res.stopped) {
      say(t("Stopped — the GPU is free", "Đã dừng — GPU đã rảnh"), "sn-key-ok");
    } else if (typeof res.idle_timeout_minutes === "number") {
      if (idle) {
        idle.value = String(res.idle_timeout_minutes);
      }
      if (res.saved) {
        say(t("Saved: models stop after {minutes} min idle", "Đã lưu: model sẽ dừng sau {minutes} phút không dùng",
              {minutes: res.idle_timeout_minutes}), "sn-key-ok");
      } else {
        say(t("Idle models stop after {minutes} min.", "Model không dùng sẽ dừng sau {minutes} phút.",
              {minutes: res.idle_timeout_minutes}), "");
      }
    }
  };

  /**
   * Ask the endpoint for its models, using what is in the card now (saved or not).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} el The card element.
   * @param {boolean=} auto True when nobody clicked: the add-on then gives up in seconds.
   */
  function loadEndpointModels(provider, el, auto) {
    const value = function (key) {
      const input = el.querySelector('.sn-key-input[data-key="' + key + '"]');
      return input ? input.value.trim() : "";
    };
    if (modelsLoading[provider]) {
      return;  // one load at a time per card
    }
    modelsLoading[provider] = true;
    modelsAskedAt[provider] = Date.now();
    const note = el.querySelector(".sn-key-models-count");
    if (note && !el._caps) {
      note.className = "sn-key-models-note sn-key-models-count";
      note.textContent = "";
    }
    // A row showing an omnia-infer's catalog keeps it: the listing only fills the plain ones.
    modelSelects(el).forEach(function (select) {
      if (!select._catalog) { fillModelSelect(select, {loading: true}); }
    });
    send("list_endpoint_models", {provider: provider, base_url: value("base_url"),
                                  api_key: value("api_key"), auto: !!auto}, null);
  }

  // The cards whose model list is on its way, by provider id.
  const modelsLoading = {};
  // When each card last asked for its model list (ms), and the least time between two asks
  // that the learner's opening a list makes.
  const modelsAskedAt = {};
  const MODELS_GAP = 2000;

  /**
   * The learner opened one of a card's model lists: the endpoint is asked for them again, not
   * while a list is on its way nor sooner than MODELS_GAP after the last ask. A row showing an
   * omnia-infer's catalog asks that server again what it can run instead, keeping the card's
   * unsaved picks (refreshEndpointCapabilities, 05-installed-models.js).
   * @param {string} provider The card's provider id.
   * @param {!HTMLElement} select The list opened.
   */
  function modelListOpened(provider, select) {
    const el = endpointCard(provider);
    if (el && select._catalog) {
      // An omnia-infer's own rows: its server is asked again what it offers.
      refreshEndpointCapabilities(provider, el);
      return;
    }
    if (!el || Date.now() - (modelsAskedAt[provider] || 0) < MODELS_GAP) {
      return;
    }
    loadEndpointModels(provider, el);
  }

  /**
   * The model fields of an endpoint card (Text, Image, Speech model), each a list.
   * @param {!HTMLElement} el The card element.
   * @return {!Array<!HTMLElement>}
   */
  function modelSelects(el) {
    return Array.prototype.slice.call(el.querySelectorAll(".sn-key-model"));
  }

  /**
   * Fill a model field: "(not set)", the models the endpoint lists for its kind, the one it
   * holds when the list does not name it ("… (saved)"), and, while the list is coming or after
   * it failed, a muted line saying so that cannot be picked (opening the list asks again).
   * @param {!HTMLElement} select The field's select.
   * @param {?Object} status {loading} | {error} | null once listed.
   */
  function fillModelSelect(select, status) {
    const ids = select._ids || [];
    const current = select._current || "";
    select.textContent = "";
    const add = function (value, label, disabled) {
      const option = document.createElement("option");
      option.value = value;
      option.textContent = label;
      option.disabled = !!disabled;
      if (disabled) {
        option.className = "sn-key-model-note";
      }
      select.appendChild(option);
    };
    add("", t("(not set)", "(chưa đặt)"));
    ids.forEach(function (id) { add(id, id); });
    if (current && ids.indexOf(current) < 0) {
      add(current, t("{model} (saved)", "{model} (đã lưu)", {model: current}));
    }
    if (status && status.loading) {
      add(":loading", t("Loading models…", "Đang tải danh sách model…"), true);
    } else if (status && status.error) {
      add(":failed", t("Could not load the list", "Không tải được danh sách"), true);
    }
    select.value = current;
  }

  /**
   * Put `value` in a model field (adding it when its list does not have it): what the server
   * serves after a job, written onto the card by Python.
   * @param {!HTMLElement} select The field's select.
   * @param {string} value The model id.
   */
  function chooseModel(select, value) {
    select._current = value;
    fillModelSelect(select, null);
  }

  /**
   * Receive an endpoint's model list: fill each model box's suggestions, and an empty box with
   * the first one listed (the user still presses Save).
   * @param {string} provider The card's provider id.
   * @param {!Object} res {text: [ids], image: [ids]} or {error}.
   */
  window.__snEndpointModels = function (provider, res) {
    const el = Array.prototype.filter.call(
      document.querySelectorAll(".sn-key-card"),
      function (card) { return card.dataset.provider === provider; })[0];
    if (!el) {
      return;
    }
    delete modelsLoading[provider];
    // An omnia-infer's rows and its models line follow its catalog (05-installed-models.js).
    const note = el._caps ? null : el.querySelector(".sn-key-models-count");
    const plain = modelSelects(el).filter(function (select) { return !select._catalog; });
    if (res && res.error) {
      if (note) {
        note.className = "sn-key-models-note sn-key-models-count sn-err";
        note.textContent = res.error;
      }
      plain.forEach(function (select) { fillModelSelect(select, {error: res.error}); });
      return;
    }
    const found = {};
    Object.keys(MODEL_KINDS).forEach(function (key) {
      const kind = MODEL_KINDS[key];
      found[kind] = (res && res[kind]) || [];
    });
    const unlisted = [];
    modelSelects(el).forEach(function (select) {
      const ids = found[select.dataset.kind] || [];
      select._ids = ids;
      if (select._catalog) {
        return;  // kept for when the row goes back to its plain list
      }
      // Only an empty text or image field starts on the first one listed: a speech, sound or
      // sentence-vectors model is never picked for the learner.
      if (!select._current && ids.length && ["text", "image"].indexOf(select.dataset.kind) >= 0) {
        select._current = ids[0];
      } else if (select._current && ids.length && ids.indexOf(select._current) < 0) {
        unlisted.push(select._current);
      }
      fillModelSelect(select, null);
    });
    const baseInput = el.querySelector('.sn-key-input[data-key="base_url"]');
    if (res && res.base_url && baseInput) {
      baseInput.value = res.base_url;
    }
    if (note) {
      const parts = [t("{text} text · {image} image · {stt} speech model(s)", "{text} model văn bản · {image} model ảnh · {stt} model giọng nói",
                       {text: found.text.length, image: found.image.length, stt: found.stt.length})];
      if (res && res.base_url) {
        parts.push(t("the Base URL now ends in /v1", "Base URL giờ đã kết thúc bằng /v1"));
      }
      if (unlisted.length > 1) {
        parts.push(t("{models} are not on this server — pick one", "{models} không có trên server này — hãy chọn một model khác",
                     {models: unlisted.join(", ")}));
      } else if (unlisted.length) {
        parts.push(t("{models} is not on this server — pick one", "{models} không có trên server này — hãy chọn một model khác",
                     {models: unlisted[0]}));
      }
      note.className = "sn-key-models-note sn-key-models-count sn-key-ok";
      note.textContent = t("{parts}. Then Save.", "{parts}. Sau đó bấm Lưu.", {parts: parts.join(" · ")});
    }
  };

  /**
   * A card row's name, with an ⓘ saying what it means when there is more to say than its
   * name (gui/shell/kit/web/info-marker.js).
   * @param {string} name The row's name.
   * @param {string=} info What it means ("" or absent: no ⓘ).
   * @return {!HTMLElement}
   */
  function keyLabel(name, info) {
    const label = document.createElement("div");
    label.className = "sn-key-label";
    const words = document.createElement("span");
    words.textContent = name;
    label.appendChild(words);
    if (info) {
      label.appendChild(omniaInfoMarker(name, info));
    }
    return label;
  }

  /**
   * Build one credential field row: a masked/text/file input + an eye reveal (secret) or a
   * Browse button (file). The field's key + kind ride on the input's dataset so the card's
   * single Save can collect them.
   * @param {string} provider The owning provider id.
   * @param {!Object} f {key, label, type, value}.
   * @return {!HTMLElement}
   */
  function keyField(provider, f) {
    const row = document.createElement("div");
    row.className = "sn-key-field";

    row.appendChild(keyLabel(f.label, f.info));

    const controls = document.createElement("div");
    controls.className = "sn-key-controls";

    if (f.type === "model") {
      // The list, and beside it CPU | GPU once an omnia-infer says it has modes (ADR-067).
      const select = modelField(provider, f);
      select._seg = rowModeControl();
      controls.appendChild(select);
      controls.appendChild(select._seg);
      row.classList.add("sn-key-model-row");
      row.appendChild(controls);
      return row;
    }
    const input = document.createElement("input");
    input.type = f.type === "secret" ? "password" : "text";
    input.className = "sn-key-input";
    input.value = f.value || "";
    input.dataset.key = f.key;
    input.dataset.ftype = f.type;
    if (f.type === "file") {
      input.readOnly = true;
      input.placeholder = f.placeholder || t("No file selected", "Chưa chọn tệp");
    } else if (f.type === "secret") {
      input.placeholder = f.placeholder || t("Not set", "Chưa đặt");
    } else if (f.placeholder) {
      input.placeholder = f.placeholder;
    }
    controls.appendChild(input);

    if (f.type === "secret") {
      const eye = document.createElement("button");
      eye.type = "button";
      eye.className = "sn-eye";
      eye.textContent = "👁";
      eye.title = t("Show / hide", "Hiện / ẩn");
      eye.addEventListener("click", function () {
        const reveal = input.type === "password";
        input.type = reveal ? "text" : "password"; // i18n: keep (input types)
        eye.classList.toggle("sn-eye-on", reveal);
      });
      controls.appendChild(eye);
    }

    if (f.type === "file") {
      const browse = document.createElement("button");
      browse.type = "button";
      browse.className = "sn-btn sn-key-browse";
      // A file picker's "Browse…", not Anki's Browse window (a protected term), so kept out
      // of the glossary check.
      browse.textContent = t("Browse…", "Chọn tệp…"); // i18n: keep
      browse.addEventListener("click", function () {
        send("browse_file", {provider: provider, field: f.key}, function (r) {
          if (r && r.path) {
            input.value = r.path;
          } else if (r && r.error) {
            flashKey(row, r.error, true);
          }
        });
      });
      controls.appendChild(browse);
    }

    row.appendChild(controls);
    return row;
  }

  // A model field's key → the kind of model its list holds.
  const MODEL_KINDS = {text_model: "text", image_model: "image", stt_model: "stt",
    tts_model: "tts", embedding_model: "embeddings"};

  /**
   * A model field of an endpoint card: a list of what the endpoint serves for its kind (never a
   * box to type into). It carries the field's key like every card input, so Save collects it.
   * @param {string} provider The owning provider id.
   * @param {!Object} f {key, label, type: "model", value}.
   * @return {!HTMLElement}
   */
  function modelField(provider, f) {
    const select = document.createElement("select");
    select.className = "sn-select sn-key-input sn-key-model";
    select.dataset.key = f.key;
    select.dataset.ftype = f.type;
    select.dataset.kind = MODEL_KINDS[f.key] || "text";
    select.setAttribute("aria-label", f.label);
    select._ids = [];
    select._current = f.value || "";
    // Where the card keeps it running (``text_mode``…): the row starts there.
    select._savedMode = f.mode || "";
    fillModelSelect(select, null);
    select.addEventListener("change", function () {
      select._current = select.value;
    });
    // A native select opens on the pointer, on the focus and on its keys: each asks again
    // (modelListOpened lets one through).
    const opened = function () { modelListOpened(provider, select); };
    select.addEventListener("mousedown", opened);
    select.addEventListener("focus", opened);
    select.addEventListener("keydown", function (event) {
      if (["ArrowDown", "ArrowUp", "Enter", " ", "F4"].indexOf(event.key) >= 0) { opened(); }  // i18n: keep (key names)
    });
    return select;
  }

  /**
   * Save a whole provider card's editable fields in one request, then refresh the quota bar
   * (so a freshly-pasted OpenRouter key re-checks credit immediately).
   * @param {!Object} card The provider card payload.
   * @param {!HTMLElement} el The card element.
   * @param {!HTMLElement} status The card's status span.
   */
  function saveKeyCard(card, el, status) {
    const fields = [];
    Array.prototype.forEach.call(el.querySelectorAll(".sn-key-input"), function (inp) {
      // An omnia-infer row's model not installed yet is not one of them: Save downloads it
      // (savePicks), and it is written onto the card once installed.
      fields.push({key: inp.dataset.key, type: inp.dataset.ftype, value: inp.value});
    });
    status.className = "sn-key-status";
    status.textContent = t("Saving…", "Đang lưu…");
    send("set_secrets", {provider: card.id, fields: fields}, function (r) {
      if (r && r.ok) {
        status.className = "sn-key-status sn-key-ok";
        status.textContent = t("✓ Saved", "✓ Đã lưu");
        // A key or an address changed: the model pickers ask the endpoints anew, the other tabs
        // offer what the card now holds, and the credit line is asked again when next shown.
        if (window.omniaForgetModelLists) { window.omniaForgetModelLists(); }
        applyEndpointCatalog(r);
        creditLoaded = false;
        if (r.card) {
          card.active = r.card.active;
          card.unset = r.card.unset;
          const head = el.querySelector(".sn-key-head");
          const old = head && head.querySelector(".sn-key-chip");
          if (old) { old.parentNode.removeChild(old); }
          const chip = keyChip(card);
          if (head && chip) { head.insertBefore(chip, head.children[1] || null); }
        }
        if (card.credit === "live") {
          send("account_keys_credit", {}, null);
        }
        // The rows' models not installed yet are downloaded now (05-installed-models.js).
        savePicks(card.id, el);
        if (el.querySelector(".sn-key-models")) {
          loadEndpointModels(card.id, el);
          // The address or key may be new (a card's first Save): what the server can run is
          // read again, or the rows would stay the plain listing until the window is
          // reopened. A download just started reads it again when it ends.
          if (!pendingSelectionSent(el)) {
            loadEndpointCapabilities(card.id, el, false);
          }
        }
        if (el.querySelector(".sn-key-server")) {
          sendEndpointServer("endpoint_server_settings", card.id, el, {});
        }
      } else {
        status.className = "sn-key-status sn-err";
        status.textContent = (r && r.error) || t("Save failed", "Không lưu được");
      }
    });
  }

  /**
   * Show a transient error in a key field row (used by Browse failures).
   * @param {!HTMLElement} row The field row.
   * @param {string} text The status text.
   * @param {boolean} isErr Whether to render it as an error.
   */
  function flashKey(row, text, isErr) {
    let status = row.querySelector(".sn-key-status");
    if (!status) {
      status = document.createElement("span");
      status.className = "sn-key-status";
      row.querySelector(".sn-key-controls").appendChild(status);
    }
    status.className = "sn-key-status" + (isErr ? " sn-err" : " sn-key-ok");
    status.textContent = text;
  }

  /**
   * Build the credit/quota block for a card: a live bar for OpenRouter, an honest note
   * otherwise, plus a console link.
   * @param {!Object} card The provider card payload.
   * @return {!HTMLElement}
   */
  function keyCredit(card) {
    const box = document.createElement("div");
    box.className = "sn-key-credit";
    box.dataset.provider = card.id;
    if (card.credit === "live") {
      const quota = document.createElement("div");
      quota.className = "sn-quota";
      quota.innerHTML =
        '<div class="sn-quota-bar"><div class="sn-quota-fill"></div></div>' +
        '<div class="sn-quota-text">' +
        esc(t("Checking credit…", "Đang kiểm tra credit…")) +
        "</div>";
      box.appendChild(quota);
    } else if (card.note) {
      const note = document.createElement("div");
      note.className = "sn-key-note";
      note.textContent = card.note;
      box.appendChild(note);
    }
    if (card.console && card.console.length === 2) {
      const link = document.createElement("button");
      link.type = "button";
      link.className = "sn-key-link";
      link.textContent = t("Open {name} ↗", "Mở {name} ↗", {name: card.console[0]});
      link.addEventListener("click", function () {
        send("open_url", {url: card.console[1]}, null);
      });
      box.appendChild(link);
    }
    return box;
  }

  /**
   * Receive an OpenRouter balance for a Keys card (off-thread): fill the quota bar, or show
   * the error. At zero balance, reveal a red "top up" button.
   * @param {string} provider The provider id the credit is for.
   * @param {?Object} res {remaining, total, used} or {error}.
   */
  window.__snKeysCreditResult = function (provider, res) {
    const box = keysEl.querySelector(
      '.sn-key-credit[data-provider="' + provider + '"]'
    );
    if (!box) {
      return;
    }
    const fill = box.querySelector(".sn-quota-fill");
    const text = box.querySelector(".sn-quota-text");
    if (!fill || !text) {
      return;
    }
    if (res && typeof res.remaining === "number") {
      // total can legitimately be 0 (a key with no purchased credit) — still show the
      // balance rather than the "unavailable" fallback (that was the old bug).
      const total = res.total || 0;
      const pct = total > 0 ? Math.max(0, Math.min(100, (res.remaining / total) * 100)) : 0;
      fill.style.width = pct.toFixed(0) + "%";
      box.classList.toggle("sn-quota-low", total > 0 && pct <= 10);
      text.textContent =
        total > 0
          ? t("${remaining} left of ${total} ({percent}%)", "Còn ${remaining} trên ${total} ({percent}%)", {
              remaining: res.remaining.toFixed(2),
              total: total.toFixed(2),
              percent: pct.toFixed(0),
            })
          : t("${remaining} available (no prepaid credit on this key).",
              "Còn ${remaining} (key này không có credit trả trước).",
              {remaining: res.remaining.toFixed(2)});
      if (res.remaining <= 0 && total > 0) {
        showReset(box);
      }
    } else {
      fill.style.width = "0%";
      text.textContent = (res && res.error) || t("Credit unavailable.", "Không xem được credit.");
    }
  };

  /**
   * Reveal the red "out of credit — top up" button on a card (once).
   * @param {!HTMLElement} box The card's credit block.
   */
  function showReset(box) {
    if (box.querySelector(".sn-key-reset")) {
      return;
    }
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-key-reset";
    btn.textContent = t("Out of credit — top up ↗", "Hết credit — nạp thêm ↗");
    btn.addEventListener("click", function () {
      send("open_url", {url: "https://openrouter.ai/settings/credits"}, null);
    });
    box.appendChild(btn);
  }
