
  /**
   * AI settings page — part 3 of 5 of the page IIFE.
   * The 🔑 Keys subtab: one card per credentialed provider we ship and per endpoint the user
   * added, the "Add endpoint" row, model listing and GPU control for an endpoint, and the
   * OpenRouter quota bar.
   */

  // --- Keys subtab -----------------------------------------------------------------
  // Per-provider credential cards: masked key/secret inputs with an eye reveal, an inline
  // Save (or Browse for a file field), an honest quota story (a live bar only for OpenRouter;
  // a note for providers whose quota lives in their console), and a console link.

  /**
   * Render the Keys subtab from the account_keys response.
   * @param {?Object} res {providers: [{id, label, console, credit, note, active, fields}]}.
   */
  /**
   * Apply an add/remove reply: the Keys cards, the provider list the default picker is built
   * from, and the central defaults.
   *
   * The catalog is baked when the dialog opens, so without this a removed endpoint stayed
   * selectable in the Account default picker — and choosing a model for it wrote its section
   * back, resurrecting in Keys an endpoint whose key had already been shredded. A newly added
   * one, conversely, could not be chosen as a default until the dialog was reopened.
   * @param {?Object} res The reply from add_endpoint / remove_endpoint.
   */
  function applyEndpointChange(res) {
    applyLlmCatalog(res);
    if (res && res.defaults) {
      acctDefaults = res.defaults;
    }
    renderKeys(res);
  }

  function renderKeys(res) {
    keysData = (res && res.providers) || [];
    keysEl.innerHTML = "";
    if (!keysData.length) {
      keysEl.innerHTML = '<div class="sn-acct-empty">No managed providers.</div>';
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
    input.placeholder = "Name your endpoint — e.g. my-gpu-box";

    const button = document.createElement("button");
    button.type = "button";
    button.className = "sn-btn sn-key-add-btn";
    button.textContent = "Add endpoint";

    const status = document.createElement("span");
    status.className = "sn-key-add-status";

    const submit = function () {
      const label = input.value.trim();
      if (!label) {
        status.textContent = "Give it a name first.";
        input.focus();
        return;
      }
      button.disabled = true;
      status.textContent = "Adding…";
      send("add_endpoint", {label: label}, function (res) {
        button.disabled = false;
        if (!res || res.error) {
          // The server's own words: "already an endpoint called X" is more use than a
          // generic failure, and it is the message that tells the user what to change.
          status.textContent = (res && res.error) || "Could not add.";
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
   * Build one provider's credential card: a header (title + active chip + an inline Save on the
   * right), its credential field rows, then the credit/quota block. ONE Save per card; keeping it
   * in the header row (rather than a separate footer) makes the card compact so several cards fit
   * without pushing the dialog off-screen.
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
    if (card.active) {
      const chip = document.createElement("span");
      chip.className = "sn-key-chip";
      chip.textContent = "active";
      head.appendChild(chip);
    }
    if (card.custom) {
      // Only on an endpoint the user added. A shipped provider has no Remove, because
      // removing `gemini` would mean removing support for it rather than a setting.
      const remove = document.createElement("button");
      remove.type = "button";
      remove.className = "sn-iconbtn sn-key-remove";
      remove.textContent = "✕";
      remove.title = "Remove this endpoint";
      remove.addEventListener("click", function () {
        // Confirmed, because it also deletes the stored key and there is no undo.
        if (!window.confirm("Remove “" + card.label + "” and its saved key?")) {
          return;
        }
        remove.disabled = true;
        send("remove_endpoint", {provider: card.id}, function (res) {
          if (!res || res.error) {
            remove.disabled = false;
            window.alert((res && res.error) || "Could not remove.");
            return;
          }
          applyEndpointChange(res);
        });
      });
      head.appendChild(remove);
    }

    // Save + status pushed to the far right of the header (one Save per card; a file field
    // already persists on Browse).
    const actions = document.createElement("div");
    actions.className = "sn-key-actions";
    const status = document.createElement("span");
    status.className = "sn-key-status";
    const save = document.createElement("button");
    save.type = "button";
    save.className = "sn-btn sn-btn-primary sn-key-save";
    save.textContent = "Save";
    save.addEventListener("click", function () {
      saveKeyCard(card, el, status);
    });
    actions.appendChild(status);
    actions.appendChild(save);
    head.appendChild(actions);
    el.appendChild(head);

    (card.fields || []).forEach(function (f) {
      el.appendChild(keyField(card.id, f));
    });

    // An endpoint whose ids belong to its operator lists them itself (GET /models): offer
    // those instead of making the user type one. The boxes stay editable — a server that
    // cannot list is still usable, and so is a model it does not list.
    if ((card.fields || []).some(function (f) { return f.type === "model"; })) {
      el.appendChild(modelsRow(card, el));
      // The same server may free its GPU on request (omnia-llm does): the row asks it.
      el.appendChild(serverRow(card, el));
      const url = (card.fields || []).filter(function (f) { return f.key === "base_url"; })[0];
      const key = (card.fields || []).filter(function (f) { return f.key === "api_key"; })[0];
      if (url && url.value) {
        loadEndpointModels(card.id, el, true);
        if (key && key.value) {
          sendEndpointServer("endpoint_server_settings", card.id, el, {auto: true});
        }
      }
    }

    el.appendChild(keyCredit(card));
    return el;
  }

  /**
   * The "↻ Load models" button and the line that says what the endpoint listed.
   * @param {!Object} card The provider card payload.
   * @param {!HTMLElement} el The card element.
   * @return {!HTMLElement}
   */
  function modelsRow(card, el) {
    const row = document.createElement("div");
    row.className = "sn-key-field sn-key-models";
    const label = document.createElement("div");
    label.className = "sn-key-label";
    label.textContent = "Models";
    row.appendChild(label);
    const controls = document.createElement("div");
    controls.className = "sn-key-controls";
    const load = document.createElement("button");
    load.type = "button";
    load.className = "sn-btn sn-key-load-models";
    load.textContent = "↻ Load models";
    load.title = "Ask this endpoint which models it serves (GET /models)";
    load.addEventListener("click", function () {
      loadEndpointModels(card.id, el);
    });
    const note = document.createElement("span");
    note.className = "sn-key-models-note";
    controls.appendChild(load);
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
    const label = document.createElement("div");
    label.className = "sn-key-label";
    label.textContent = "GPU";
    row.appendChild(label);
    const controls = document.createElement("div");
    controls.className = "sn-key-controls";
    const actions = document.createElement("span");
    actions.className = "sn-key-server-actions";
    const stop = document.createElement("button");
    stop.type = "button";
    stop.className = "sn-btn sn-key-stop-gpu";
    stop.textContent = "■ Stop GPU now";
    stop.title = "Stop the models running on this server now, freeing its GPU";
    stop.addEventListener("click", function () {
      stop.disabled = true;
      sendEndpointServer("endpoint_stop_gpu", card.id, el, {}, "Stopping…");
    });
    const after = document.createElement("span");
    after.className = "sn-key-server-text";
    after.textContent = "Auto-stop after";
    const idle = document.createElement("input");
    idle.type = "number";
    idle.className = "sn-input-num sn-key-idle";
    idle.min = "1";
    idle.max = "1440";
    idle.step = "1";
    idle.title = "Minutes an unused model keeps the GPU before the server stops it";
    const unit = document.createElement("span");
    unit.className = "sn-key-server-text";
    unit.textContent = "min";
    const apply = document.createElement("button");
    apply.type = "button";
    apply.className = "sn-btn sn-key-idle-apply";
    apply.textContent = "Apply";
    apply.addEventListener("click", function () {
      apply.disabled = true;
      sendEndpointServer("endpoint_server_settings", card.id, el,
                         {minutes: idle.value.trim()}, "Saving…");
    });
    [stop, after, idle, unit, apply].forEach(function (part) {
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
    send(op, Object.assign({provider: provider, base_url: value("base_url"),
                            api_key: value("api_key")}, extra), null);
  }

  /**
   * Receive a remote-control result: the idle timeout, a save, a stop, no support, or an error.
   * @param {string} provider The card's provider id.
   * @param {!Object} res {idle_timeout_minutes, default_idle_timeout_minutes, saved?} |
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
    ["sn-key-stop-gpu", "sn-key-idle-apply"].forEach(function (cls) {
      const button = el.querySelector("." + cls);
      if (button) {
        button.disabled = false;
      }
    });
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
      say("This server does not support remote GPU control.", "");
    } else if (res.error) {
      say(res.error, "sn-err");
    } else if (res.stopped) {
      say("Stopped — the GPU is free", "sn-key-ok");
    } else if (typeof res.idle_timeout_minutes === "number") {
      if (idle) {
        idle.value = String(res.idle_timeout_minutes);
      }
      if (res.saved) {
        say("Saved: models stop after " + res.idle_timeout_minutes + " min idle", "sn-key-ok");
      } else {
        say("Idle models stop after " + res.idle_timeout_minutes + " min (server default " +
            res.default_idle_timeout_minutes + ").", "");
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
    const note = el.querySelector(".sn-key-models-note");
    const button = el.querySelector(".sn-key-load-models");
    if (button && button.disabled) {
      return;  // one load at a time per card
    }
    if (button) {
      button.disabled = true;
    }
    if (note) {
      note.className = "sn-key-models-note";
      note.textContent = "Loading models…";
    }
    send("list_endpoint_models", {provider: provider, base_url: value("base_url"),
                                  api_key: value("api_key"), auto: !!auto}, null);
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
    const note = el.querySelector(".sn-key-models-note");
    const button = el.querySelector(".sn-key-load-models");
    if (button) {
      button.disabled = false;
    }
    if (res && res.error) {
      if (note) {
        note.className = "sn-key-models-note sn-err";
        note.textContent = res.error + " — you can still type a model id.";
      }
      return;
    }
    const found = {text: (res && res.text) || [], image: (res && res.image) || []};
    const unlisted = [];
    Array.prototype.forEach.call(el.querySelectorAll('.sn-key-input[data-ftype="model"]'),
      function (input) {
        const ids = found[input.dataset.kind] || [];
        const list = document.getElementById(input.getAttribute("list"));
        if (list) {
          list.textContent = "";
          ids.forEach(function (id) {
            const option = document.createElement("option");
            option.value = id;
            list.appendChild(option);
          });
        }
        const pick = el.querySelector('.sn-key-model-pick[data-kind="' + input.dataset.kind + '"]');
        if (pick) {
          pick.textContent = "";
          const head = document.createElement("option");
          head.value = "";
          head.textContent = "Pick…";
          pick.appendChild(head);
          ids.forEach(function (id) {
            const option = document.createElement("option");
            option.value = id;
            option.textContent = id;
            pick.appendChild(option);
          });
          pick.selectedIndex = 0;
          pick.hidden = !ids.length;
          // Assigned, not added: a reload replaces the handler instead of stacking another.
          pick.onchange = function () {
            if (pick.value) {
              input.value = pick.value;
            }
            pick.selectedIndex = 0;
          };
        }
        if (!input.value && ids.length) {
          input.value = ids[0];
        } else if (input.value && ids.length && ids.indexOf(input.value) < 0) {
          unlisted.push(input.value);
        }
      });
    const baseInput = el.querySelector('.sn-key-input[data-key="base_url"]');
    if (res && res.base_url && baseInput) {
      baseInput.value = res.base_url;
    }
    if (note) {
      const parts = [found.text.length + " text · " + found.image.length + " image model(s)"];
      if (res && res.base_url) {
        parts.push("the Base URL now ends in /v1");
      }
      if (unlisted.length) {
        parts.push(unlisted.join(", ") + (unlisted.length > 1 ? " are" : " is") +
            " not on this server — pick one");
      }
      note.className = "sn-key-models-note sn-key-ok";
      note.textContent = parts.join(" · ") + ". Then Save.";
    }
  };

  /** Makes each model box's suggestion list id unique on the page. */
  let modelListSeq = 0;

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

    const label = document.createElement("div");
    label.className = "sn-key-label";
    label.textContent = f.label;
    row.appendChild(label);

    const controls = document.createElement("div");
    controls.className = "sn-key-controls";

    const input = document.createElement("input");
    input.type = f.type === "secret" ? "password" : "text";
    input.className = "sn-key-input";
    input.value = f.value || "";
    input.dataset.key = f.key;
    input.dataset.ftype = f.type;
    if (f.type === "file") {
      input.readOnly = true;
      input.placeholder = f.placeholder || "No file selected";
    } else if (f.type === "secret") {
      input.placeholder = f.placeholder || "Not set";
    } else if (f.placeholder) {
      input.placeholder = f.placeholder;
    }
    controls.appendChild(input);

    if (f.type === "model") {
      // Suggestions, not a lock: the box stays free text (see modelsRow).
      input.dataset.kind = f.key === "image_model" ? "image" : "text";
      const list = document.createElement("datalist");
      list.id = "sn-models-" + (++modelListSeq);
      input.setAttribute("list", list.id);
      controls.appendChild(list);
      // A datalist only offers what matches the text already in its box, so a filled box
      // hides every other model. This picker lists them all; __snEndpointModels fills it.
      const pick = document.createElement("select");
      pick.className = "sn-select sn-key-model-pick";
      pick.dataset.kind = input.dataset.kind;
      pick.title = "Models this endpoint lists";
      pick.hidden = true;
      controls.appendChild(pick);
    }

    if (f.type === "secret") {
      const eye = document.createElement("button");
      eye.type = "button";
      eye.className = "sn-eye";
      eye.textContent = "👁";
      eye.title = "Show / hide";
      eye.addEventListener("click", function () {
        const reveal = input.type === "password";
        input.type = reveal ? "text" : "password";
        eye.classList.toggle("sn-eye-on", reveal);
      });
      controls.appendChild(eye);
    }

    if (f.type === "file") {
      const browse = document.createElement("button");
      browse.type = "button";
      browse.className = "sn-btn sn-key-browse";
      browse.textContent = "Browse…";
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
      fields.push({key: inp.dataset.key, type: inp.dataset.ftype, value: inp.value});
    });
    status.className = "sn-key-status";
    status.textContent = "Saving…";
    send("set_secrets", {provider: card.id, fields: fields}, function (r) {
      if (r && r.ok) {
        status.className = "sn-key-status sn-key-ok";
        status.textContent = "✓ Saved";
        if (card.credit === "live") {
          send("account_keys_credit", {}, null);
        }
        if (el.querySelector(".sn-key-models")) {
          loadEndpointModels(card.id, el);
        }
        if (el.querySelector(".sn-key-server")) {
          sendEndpointServer("endpoint_server_settings", card.id, el, {});
        }
      } else {
        status.className = "sn-key-status sn-err";
        status.textContent = (r && r.error) || "Save failed";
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
        '<div class="sn-quota-text">Checking credit…</div>';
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
      link.textContent = "Open " + card.console[0] + " ↗";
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
          ? "$" +
            res.remaining.toFixed(2) +
            " left of $" +
            total.toFixed(2) +
            " (" +
            pct.toFixed(0) +
            "%)"
          : "$" + res.remaining.toFixed(2) + " available (no prepaid credit on this key).";
      if (res.remaining <= 0 && total > 0) {
        showReset(box);
      }
    } else {
      fill.style.width = "0%";
      text.textContent = (res && res.error) || "Credit unavailable.";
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
    btn.textContent = "Out of credit — top up ↗";
    btn.addEventListener("click", function () {
      send("open_url", {url: "https://openrouter.ai/settings/credits"}, null);
    });
    box.appendChild(btn);
  }
