
  /**
   * Smart Notes config page — part 5 of 6 of the page IIFE.
   * Top-level event handlers: load a note type, change base field, create a field, run
   * Auto-smart, Improve-all, and save. Each posts the matching pycmd op through `send`.
   * Provider/model/voice options come from the baked catalog, not from the load response.
   */

  /**
   * Apply a `load`/`set_base_field` response to the page.
   * @param {?Object} res The op response (all_fields, base_field, rows).
   */
  function applyLoad(res) {
    if (!res) {
      return;
    }
    fill(baseSel, res.all_fields || [], res.base_field || "");
    renderRows(res.rows || []);
    allDecks = res.all_decks || [];
    selectedDecks = (res.decks || []).map(function (d) {
      return parseInt(d, 10);
    });
    deckAllMode = selectedDecks.length === 0;
    deckTree = buildDeckTree();
    renderDecks();
    applyOptions(res.options);
    // Seed the dependency-graph view with the server-laid-out graph (refreshes it if open).
    seedGraph(res.graph);
    setMsg("");
    // What was loaded is what is saved (12-window's Save bar).
    markSaved();
  }

  /**
   * The selected deck-id subset for the current note type ([] = all decks).
   * @return {!Array<number>}
   */
  function selectedDeckIds() {
    return deckAllMode ? [] : selectedDecks.slice();
  }

  // "All decks" mode = no restriction (persisted []), with every deck shown ticked + disabled.
  // Unticking it enables the tree for a subset; the toolbar button opens the modal (✕ / Done /
  // backdrop close it).
  decksAll.addEventListener("change", function () {
    deckAllMode = decksAll.checked;
    if (deckAllMode) {
      selectedDecks = [];
    }
    renderDecks();
  });
  decksSearch.addEventListener("input", renderDecks);

  function closeDecks() {
    decksModal.hidden = true;
  }

  decksBtn.addEventListener("click", function () {
    renderDecks();
    decksModal.hidden = false;
    decksSearch.focus();
  });
  decksClose.addEventListener("click", closeDecks);
  decksDone.addEventListener("click", closeDecks);
  decksModal.addEventListener("click", function (e) {
    if (e.target === decksModal) {
      closeDecks();
    }
  });

  // Clicking a Generate / Lock / Overwrite header toggles that column for ALL rows.
  Array.prototype.forEach.call(
    document.querySelectorAll(".sn-th-toggle"),
    function (th) {
      th.addEventListener("click", function () {
        toggleAllColumn(th.dataset.toggle);
      });
    }
  );

  // The sort button on the FIELD header sorts rows by field name (asc ↔ desc).
  sortBtn.addEventListener("click", sortByField);

  // Options modal — global Smart Notes flags, seeded from the load response, collected on save.
  /**
   * Seed the option checkboxes from the load response (regenerate defaults to true).
   * @param {?Object} opts {generate_at_review, batch_in_background, regenerate_when_batching,
   *     allow_empty_fields,
   *     auto_generate_integrations, integration_status}
   */
  function applyOptions(opts) {
    opts = opts || {};
    optGenReview.checked = !!opts.generate_at_review;
    if (optRefreshEdit) optRefreshEdit.checked = !!opts.refresh_after_review_edit;
    optBatchBackground.checked = !!opts.batch_in_background;
    // Falls back to "always" — what Overwrite did before this setting existed — so a config
    // written by an older Omnia does not land on whichever option happens to be first.
    optOverwriteScope.value = opts.overwrite_scope || "always";
    optRegenBatch.checked = opts.regenerate_when_batching !== false;
    optAllowEmpty.checked = !!opts.allow_empty_fields;
    if (optRegenClippers) {
      optRegenClippers.checked = opts.regenerate_from_clippers !== false;
    }
    if (optDiscardUnfilled) {
      optDiscardUnfilled.checked = opts.discard_unfilled_clips !== false;
    }
    if (optGenStatusField) optGenStatusField.checked = !!opts.gen_status_field;
    // Seeding matters as much as reading back: an unseeded control posts its own blank value
    // on the next save and silently resets what another device set.
    //
    // The four fallbacks below (two here, two in collectOptions) MUST equal
    // SmartNotesSettings.max_concurrent_generations / .batch_notes_per_call. They are pinned to
    // the Python model by test_the_pane_fallbacks_match_the_python_defaults — a stale number
    // here seeds a control whose key is absent, posts it, and writes it, which is exactly the
    // clobbering the absent-key rule exists to prevent.
    if (optConcurrency) {
      // A STORED value is shown as stored, never clamped to this build's range. Clamping it
      // would let an older Omnia narrow a newer one's setting just by opening this pane: a
      // stored 64 would display as 16, differ from stored, and be written back — destroying a
      // value this build simply does not understand yet. That is the loss ADR-010 exists to
      // prevent. Only the ABSENT-key fallback is this build's own number.
      optConcurrency.value =
        opts.max_concurrent_generations === undefined ||
        opts.max_concurrent_generations === null
          ? "8"
          : String(opts.max_concurrent_generations);
    }
    if (optBatchNotes) {
      // 10, not 1, when the key is absent: it is the model's default (see
      // SmartNotesSettings.batch_notes_per_call), and seeding a 1 here would show "off" for a
      // collection that is in fact grouping — and write that 1 back on the next save.
      optBatchNotes.value =
        opts.batch_notes_per_call === undefined || opts.batch_notes_per_call === null
          ? "10"
          : String(opts.batch_notes_per_call);
    }
    renderIntegrations(opts);
  }

  /**
   * Render one row per registered integration from the backend list, so adding an Integration
   * server-side (the INTEGRATIONS tuple) appears here with no HTML change. Each row is a checkbox
   * (seeded from auto_generate_integrations[key]) + name/description + a "Detected N cards" line.
   * @param {!Object} opts {integrations, auto_generate_integrations, integration_status}
   */
  function renderIntegrations(opts) {
    if (!integrationsList) return;
    const list = opts.integrations || [];
    const enabled = opts.auto_generate_integrations || {};
    const status = opts.integration_status || {};
    integrationsList.textContent = "";
    for (const integ of list) {
      const label = document.createElement("label");
      label.className = "sn-opt-row";
      label.title = t(
        "ON: when this tool saves a card (tagged {tag}) with auto-generate on, Omnia fills that note's empty smart fields in the background.\nOFF: clipped cards are saved as-is — run a batch to fill them later.",
        "BẬT: khi công cụ này lưu một thẻ (gắn tag {tag}) và đang bật tự tạo, Omnia điền các field thông minh còn trống của note đó ở chế độ nền.\nTẮT: thẻ đã clip được lưu nguyên như vậy — chạy hàng loạt để điền sau.",
        {tag: integ.key}
      );

      const checkbox = document.createElement("input");
      checkbox.type = "checkbox";
      checkbox.className = "sn-check sn-opt-integ";
      checkbox.dataset.integKey = integ.key;
      checkbox.checked = !!enabled[integ.key];

      const span = document.createElement("span");
      const name = document.createElement("b");
      name.textContent = integ.name;
      span.appendChild(name);
      span.appendChild(document.createTextNode(" — " + integ.description));

      const statusEl = document.createElement("span");
      statusEl.className = "sn-integ-status";
      const count = status[integ.key];
      statusEl.textContent =
        typeof count === "number" // i18n: keep (a type test)
          ? t(
            "Detected {count} card(s) from this integration.",
            "Đã thấy {count} thẻ từ tích hợp này.",
            {count: count}
          )
          : "";
      span.appendChild(statusEl);

      label.appendChild(checkbox);
      label.appendChild(span);

      const row = document.createElement("div");
      row.className = "sn-integ-row";
      row.appendChild(label);
      if (integ.install_kind) {
        row.appendChild(integrationInstallActions(integ));
      }
      integrationsList.appendChild(row);
    }
    // Their explanation, like every option's, behind an ⓘ after the name.
    omniaInfoFromTitles(integrationsList, ".sn-opt-row[title]");
    // Buttons render as "Checking…"; the actual status request is fired by refreshInstallStatus()
    // when the Options modal OPENS — NOT here. renderIntegrations runs during the server-baked
    // initial page render (see 07-init.js), and at that instant Anki's `pycmd` bridge isn't defined
    // yet, so a send() here throws "pycmd is not defined" and the request never goes out (buttons
    // then sit on "Checking…" forever). By modal-open time the bridge is always ready.
  }

  /**
   * Ask the backend which integrations are installed / have an upgrade, and resolve the buttons
   * from the result (Install / Upgrade / Up-to-date). Called from the Options-modal open handler,
   * where `pycmd` is guaranteed ready. Best-effort: guarded against a not-yet-ready bridge, and a
   * 10s safety net resolves any button still on "Checking…" so it can never be permanently stuck.
   */
  function refreshInstallStatus() {
    if (typeof pycmd === "undefined") return; // bridge not ready (shouldn't happen from a click)
    if (!document.querySelector("[data-install-key]")) return; // no installable integrations
    send("refresh_install_status", {});
    setTimeout(function () {
      const btns = document.querySelectorAll("[data-install-key]");
      for (const btn of btns) {
        if (btn.textContent === t("Checking…", "Đang kiểm tra…")) {
          applyInstallState(btn, {installed: false, upgrade: false});
        }
      }
    }, 10000);
  }

  /**
   * Build the one-click "Install" (desktop) / "Set up…" (web) button + its progress line.
   * Clicking posts `install_integration`; the backend streams progress via
   * window.__snClipperInstallProgress and finishes via window.__snClipperInstallDone.
   * @param {!Object} integ {key, install_kind, ...}
   * @return {!HTMLElement}
   */
  function integrationInstallActions(integ) {
    const actions = document.createElement("div");
    actions.className = "sn-integ-actions";
    actions.appendChild(integrationLookupButton(integ));
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-btn";
    btn.id = "sn-install-btn-" + integ.key;
    btn.dataset.installKey = integ.key;
    btn.dataset.installKind = integ.install_kind;
    // Starts disabled as "Checking…"; refresh_install_status resolves it to the real label.
    btn.textContent = t("Checking…", "Đang kiểm tra…");
    btn.disabled = true;
    btn.title =
      integ.install_kind === "web" // i18n: keep (an install kind)
        ? t(
          "Clone the extension + open chrome://extensions to load it (Chrome can't auto-install).",
          "Tải tiện ích về + mở chrome://extensions để nạp nó (Chrome không tự cài được)."
        )
        : t(
          "One click: clone, build, install, and open the app (first run takes a few minutes).",
          "Một cú bấm: tải về, build, cài và mở ứng dụng (lần đầu mất vài phút)."
        );
    const prog = document.createElement("span");
    prog.className = "sn-integ-status";
    prog.id = "sn-install-status-" + integ.key;
    btn.addEventListener("click", function () {
      btn.disabled = true;
      prog.textContent = t("Starting…", "Đang bắt đầu…");
      send("install_integration", {key: integ.key}, function (res) {
        if (!res || res.started === false) {
          btn.disabled = false;
          prog.textContent = (res && res.error) || t("Could not start.", "Không bắt đầu được.");
        }
      });
    });
    actions.appendChild(btn);
    actions.appendChild(integrationLaunchButton(integ, prog));
    actions.appendChild(prog);
    return actions;
  }

  /**
   * Build the "Lookup…" button — the clipper's own word-lookup field picker.
   *
   * Sits to the LEFT of Install / Up to date because it is about what this clipper SHOWS,
   * which is a thing you revisit, while the install button is a thing you press once. Each
   * clipper keeps its own profile: a browser panel a few centimetres wide and a desktop panel
   * with room for a note switcher do not want the same fields back.
   * @param {!Object} integ The integration record.
   * @return {!Element}
   */
  function integrationLookupButton(integ) {
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-btn";
    btn.id = "sn-lookup-btn-" + integ.key;
    btn.textContent = t("Lookup…", "Tra cứu…");
    btn.title = t(
      "Choose which note types this clipper searches, and which fields it shows, when you look a word up from it. Saved separately for each clipper.",
      "Chọn những note type mà clipper này tìm, và những field nó hiện, khi bạn tra một từ từ nó. Lưu riêng cho từng clipper."
    );
    btn.addEventListener("click", function () {
      send("configure_lookup", {key: integ.key}, null);
    });
    return btn;
  }

  /**
   * Build the "Open" (desktop) / "Reload" (web) button that acts on an ALREADY-installed
   * clipper, so both live under Omnia rather than being hunted for in the OS.
   *
   * Starts disabled: until refresh_install_status says the integration is installed there is
   * nothing to open, and offering it would fail in a way the user cannot act on.
   * @param {!Object} integ {key, install_kind, name, ...}
   * @param {!HTMLElement} prog The row's shared status line.
   * @return {!HTMLElement}
   */
  function integrationLaunchButton(integ, prog) {
    const web = integ.install_kind === "web";
    const btn = document.createElement("button");
    btn.type = "button";
    btn.className = "sn-btn";
    btn.id = "sn-launch-btn-" + integ.key;
    btn.textContent = web ? t("Reload", "Nạp lại") : t("Open", "Mở");
    btn.disabled = true;
    btn.title = web
      ? t(
        "Reload the extension in whichever Chrome profile it is loaded in, and open its Settings. Needs Chrome installed and the extension already loaded.",
        "Nạp lại tiện ích trong profile Chrome đang chứa nó, rồi mở phần Settings của nó. Cần đã cài Chrome và đã nạp tiện ích."
      )
      : t(
        "Re-open the installed Omnia Desktop Clipper.",
        "Mở lại Omnia Desktop Clipper đã cài."
      );
    btn.addEventListener("click", function () {
      btn.disabled = true;
      prog.textContent = web ? t("Reloading…", "Đang nạp lại…") : t("Opening…", "Đang mở…");
      send("launch_integration", {key: integ.key}, function (res) {
        if (!res || res.started === false) {
          btn.disabled = false;
          prog.textContent = (res && res.error) || t("Could not start.", "Không bắt đầu được.");
        }
      });
    });
    return btn;
  }

  /**
   * Set an install button's label + enabled state from its {installed, upgrade} status:
   * not installed → actionable "Install app"/"Set up…"; new commits on main → "Upgrade";
   * already at the latest commit → "Up to date" (disabled — nothing to do).
   * @param {!HTMLButtonElement} btn
   * @param {{installed: boolean, upgrade: boolean}} st
   */
  function applyInstallState(btn, st) {
    const web = btn.dataset.installKind === "web";
    // The launch button tracks the same status: nothing to open until something is installed.
    const launch = document.getElementById("sn-launch-btn-" + btn.dataset.installKey);
    if (launch) launch.disabled = !(st && st.installed);
    if (!st || !st.installed) {
      btn.textContent = web ? t("Set up…", "Thiết lập…") : t("Install app", "Cài ứng dụng");
      btn.disabled = false;
    } else if (st.upgrade) {
      btn.textContent = t("Upgrade", "Nâng cấp");
      btn.disabled = false;
    } else {
      btn.textContent = t("Up to date", "Đã mới nhất");
      btn.disabled = true;
    }
  }

  // Backend push targets for the one-click install (defined once; find rows by id, re-render safe).
  window.__snClipperInstallProgress = function (key, message) {
    const el = document.getElementById("sn-install-status-" + key);
    if (el) el.textContent = message;
  };
  // Resolves every "Checking…" button. Missing/empty states → treated as not-installed (actionable),
  // so a status-check failure leaves the button usable rather than stuck on "Checking…".
  window.__snClipperInstallStatus = function (states) {
    states = states || {};
    const btns = document.querySelectorAll("[data-install-key]");
    for (const btn of btns) applyInstallState(btn, states[btn.dataset.installKey]);
  };
  window.__snClipperInstallDone = function (key, result) {
    const btn = document.getElementById("sn-install-btn-" + key);
    const el = document.getElementById("sn-install-status-" + key);
    const launch = document.getElementById("sn-launch-btn-" + key);
    // Which job finished is TOLD to us, never inferred: opening an app proves nothing about
    // whether the clone is current, so only an install may relabel the button to "Up to date".
    const wasLaunch = result && result.action === "launch";
    if (result && result.ok) {
      if (wasLaunch) {
        if (launch) launch.disabled = false;
        if (el) el.textContent = result.message || t("Done ✓", "Xong ✓");
      } else {
        // Just cloned/pulled + built → now at the latest commit: reflect "Up to date".
        if (btn) applyInstallState(btn, {installed: true, upgrade: false});
        if (el) el.textContent = t("Done ✓", "Xong ✓");
      }
    } else {
      if (wasLaunch) {
        if (launch) launch.disabled = false;
      } else if (btn) {
        btn.disabled = false; // let them retry (label stays the actionable one)
      }
      if (el) {
        el.textContent = t("Failed: {error}", "Không thành công: {error}", {
          error: (result && result.error) || t("unknown error", "lỗi không rõ"),
        });
      }
    }
  };

  /**
   * Read the option checkboxes back into the flags object sent with `save`.
   * @return {!Object}
   */
  function collectOptions() {
    const autoGenerateIntegrations = {};
    if (integrationsList) {
      const boxes = integrationsList.querySelectorAll(".sn-opt-integ");
      for (const box of boxes) {
        autoGenerateIntegrations[box.dataset.integKey] = box.checked;
      }
    }
    const opts = {
      generate_at_review: optGenReview.checked,
      batch_in_background: optBatchBackground.checked,
      overwrite_scope: optOverwriteScope.value,
      regenerate_when_batching: optRegenBatch.checked,
      allow_empty_fields: optAllowEmpty.checked,
      discard_unfilled_clips: optDiscardUnfilled ? optDiscardUnfilled.checked : true,
      auto_generate_integrations: autoGenerateIntegrations
    };
    // Same rule as the two Advanced numbers below: OMITTED, not defaulted, when the control is
    // missing, so a page that failed to render this row cannot switch the option off on a save.
    if (optRegenClippers) {
      opts.regenerate_from_clippers = optRegenClippers.checked;
    }
    if (optRefreshEdit) opts.refresh_after_review_edit = optRefreshEdit.checked;
    if (optGenStatusField) opts.gen_status_field = optGenStatusField.checked;
    // OMITTED, not defaulted, when the control is missing. The controller's contract is that an
    // ABSENT key keeps the stored value verbatim — which is what a device whose Advanced pane
    // failed to render needs, so it does not overwrite a number set on another device. Posting
    // a hard-coded fallback here would send the key, bypass that branch, and do exactly the
    // clobbering the branch was written to prevent.
    if (optConcurrency) {
      opts.max_concurrent_generations = clampInt(optConcurrency.value, 1, 16, 8);
    }
    if (optBatchNotes) {
      opts.batch_notes_per_call = clampInt(optBatchNotes.value, 1, 20, 10);
    }
    return opts;
  }

  /**
   * Coerce a numeric input to a whole number inside [lo, hi], or `dflt` when it is not one.
   * Number("1e999") is Infinity and Number("") is 0 — either would reach the backend as a
   * worker count, so the bound is applied here as well as in the controller.
   * @param {*} raw
   * @param {number} lo
   * @param {number} hi
   * @param {number} dflt
   * @return {number}
   */
  function clampInt(raw, lo, hi, dflt) {
    const n = Math.round(Number(raw));
    return Number.isFinite(n) ? Math.min(Math.max(n, lo), hi) : dflt;
  }

  function closeOptions() {
    optionsModal.hidden = true;
  }

  /** Open Options on its General tab; Tools loads its data each time it is shown. */
  function openOptions() {
    showTab("general");
    optionsModal.hidden = false;
    // Fire the integrations status check now (bridge is ready on a user click, unlike the baked
    // initial render) so the buttons resolve to Install / Upgrade / Up-to-date.
    refreshInstallStatus();
  }

  optionsBtn.addEventListener("click", openOptions);
  optionsClose.addEventListener("click", closeOptions);
  optionsDone.addEventListener("click", closeOptions);
  optionsModal.addEventListener("click", function (e) {
    if (e.target === optionsModal) {
      closeOptions();
    }
  });

  // --- Options tabs ------------------------------------------------------------------
  // The Options tab on screen.
  let optionsTab = "general";

  /**
   * Switch the visible Options tab; load each tab's data when it is shown.
   * @param {string} name "general" | "tools" | "integrations" | "advanced".
   */
  function showTab(name) {
    optionsTab = name;
    Array.prototype.forEach.call(document.querySelectorAll(".sn-tab"), function (tab) {
      tab.classList.toggle("sn-tab-active", tab.dataset.tab === name);
    });
    Array.prototype.forEach.call(document.querySelectorAll(".sn-tabpane"), function (p) {
      p.hidden = p.dataset.pane !== name;
    });
    if (name === "tools") {
      loadUserTools();  // re-read user_files/tools each time (the folder is editable by hand)
    }
  }

  // `[data-tab]`: the "AI settings ↗" button wears .sn-tab to sit in the strip, but it opens a
  // window rather than a pane — switching to its (missing) tab would hide every pane.
  Array.prototype.forEach.call(document.querySelectorAll(".sn-tab[data-tab]"), function (tab) {
    tab.addEventListener("click", function () {
      showTab(tab.dataset.tab);
    });
  });

  // The settings window keeps the reader's place across a language switch, which draws this
  // page anew (gui/shell/settings 06-embed): Options left open, on its tab. Its tabs are one
  // form, so a switch between them keeps every edit; a switch of language waits for them to be
  // saved (`omniaUnsaved`, 12-window).
  window.omniaPlace = function () {
    return {options: !optionsModal.hidden, tab: optionsTab};
  };
  /** @param {{options: boolean, tab: string}} place What `omniaPlace` said. */
  window.omniaRestorePlace = function (place) {
    if (!place.options) {
      return;
    }
    openOptions();
    const known = Array.prototype.some.call(document.querySelectorAll(".sn-tab[data-tab]"),
      function (tab) { return tab.dataset.tab === place.tab; });
    if (known) {
      showTab(place.tab);
    }
  };

  // --- AI settings ---------------------------------------------------------------------
  // Providers, keys, usage and native runtimes are Omnia's, shared by every AI feature, so
  // they live in the AI settings window. These open it on the subtab the reader came for.
  document.getElementById("sn-open-ai-settings").addEventListener("click", function () {
    send("open_ai_settings", {tab: "keys"}, null);
  });
  document.getElementById("sn-open-ai-runtimes").addEventListener("click", function () {
    send("open_ai_settings", {tab: "runtimes"}, null);
  });

  /**
   * Receive the catalog rebuilt after the AI settings window closed, and re-offer it.
   *
   * The catalog is baked when this dialog opens; an endpoint added (or removed) in the AI
   * settings window, or voices refreshed there, would otherwise stay out of (or in) every
   * picker here until the dialog was reopened. Each row's Provider/Model/Voice pickers are
   * rebuilt from it, keeping what the row has selected (one no longer offered shows as
   * "(saved)", as on first paint).
   * @param {?Object} fresh The full catalog, as baked into window.__SN_CATALOG.
   */
  window.__snCatalogRefreshed = function (fresh) {
    Object.keys(fresh || {}).forEach(function (key) {
      CATALOG[key] = fresh[key];
    });
    // The models in use may have changed there too (12-window).
    renderModels();
    Array.prototype.forEach.call(tbody.querySelectorAll("tr"), function (tr) {
      const provider = tr.querySelector(".sn-provider");
      rebuildProvider(tr, tr.querySelector(".sn-type").value, provider ? provider.value : "");
    });
  };

  /**
   * HTML-escape a string for safe table insertion.
   * @param {*} value The value to escape.
   * @return {string}
   */
  function esc(value) {
    const div = document.createElement("div");
    div.textContent = value == null ? "" : String(value);
    return div.innerHTML;
  }

  /** Load the currently selected note type (or clear the table when none). */
  function loadNoteType() {
    const nt = noteTypeSel.value;
    if (!nt) {
      renderRows([]);
      return;
    }
    send("load", {note_type: nt}, applyLoad);
  }

  noteTypeSel.addEventListener("change", loadNoteType);
  baseSel.addEventListener("change", function () {
    send(
      "set_base_field",
      {note_type: noteTypeSel.value, base_field: baseSel.value},
      applyLoad
    );
  });

  document.getElementById("sn-create").addEventListener("click", function () {
    const name = window.prompt(t("New field name:", "Tên field mới:"));
    if (!name) {
      return;
    }
    send("create_field", {note_type: noteTypeSel.value, field_name: name}, function (res) {
      if (res && res.all_fields) {
        fill(baseSel, res.all_fields, baseSel.value);
        send(
          "set_base_field",
          {note_type: noteTypeSel.value, base_field: baseSel.value},
          applyLoad
        );
      } else if (res && res.error) {
        setMsg(esc(res.error), true); // untrusted error text → escape (setMsg is an innerHTML sink)
      }
    });
  });

  // Auto-smart and Improve-all run the LLM OFF the Qt main thread, so their results can't come
  // back through the synchronous bridge callback. Each handler kicks the work off (returning
  // immediately) and pushes the outcome back through a window.__sn*Result hook, leaving its
  // button disabled and the spinner up until then.
  window.__snAutoResult = function (res) {
    autoBtn.disabled = false;
    if (res && res.rows) {
      // renderRows seeds each row's data-depends-on from row.depends_on, so the proposed graph
      // is already on the rows. The optional res.deps map (the prompt→graph fold) carries the
      // RECONCILED depends_on per field; apply it on top so classifier-coloured edges (with their
      // `auto` flag) override the rows' seed before the graph re-lays out.
      renderRows(res.rows);
      const colored = applyDepsMap(res.deps);
      refreshGraphIfOpen();
      const n = typeof res.filled === "number" ? res.filled : res.rows.length;
      setMsg(
        t(
          "Auto-prompt wrote prompts for {n} field(s).",
          "Auto-prompt đã viết prompt cho {n} field.",
          {n: n}
        ) + depsSuffix(colored),
        false
      );
    } else {
      setMsg(
        esc(
          (res && res.error) ||
            t("Auto-prompt failed — see logs.", "Auto-prompt không thành công — xem log.")
        ),
        true
      );
    }
  };
  autoBtn.addEventListener("click", function () {
    autoBtn.disabled = true;
    setMsg(
      '<span class="sn-spin"></span>' +
        t("Auto-prompt is writing prompts…", "Auto-prompt đang viết prompt…"),
      false
    );
    send(
      "auto_smart",
      {
        note_type: noteTypeSel.value,
        base_field: baseSel.value,
        rows: collectRows(),
        decks: selectedDeckIds()
      },
      null
    );
  });

  window.__snImproveAllResult = function (res) {
    improveAllBtn.disabled = false;
    if (res && res.improved) {
      let n = 0;
      Object.keys(res.improved).forEach(function (field) {
        const tr = rowByField(field);
        if (tr) {
          tr.dataset.prompt = res.improved[field];
          updatePromptSummary(tr);
          n += 1;
        }
      });
      // The improve-all fold returns a {field: prompt} map (applied above) PLUS an optional deps
      // map (the prompt→graph classify against the improved prompts); apply the latter per field.
      const colored = applyDepsMap(res.deps);
      refreshGraphIfOpen();
      setMsg(
        t("Improved {n} prompt(s).", "Đã cải thiện {n} prompt.", {n: n}) + depsSuffix(colored),
        false
      );
    } else {
      setMsg(
        esc(
          (res && res.error) ||
            t("Improve all failed — see logs.", "Improve mọi prompt không thành công — xem log.")
        ),
        true
      );
    }
  };

  /**
   * Apply a {field: [{field, kind, auto}]} deps map onto the rows (the auto/improve prompt→graph
   * fold), returning the count of fields with at least one edge (for the completion message).
   * @param {?Object} deps The deps map ({field: depends_on[]}), or null/absent.
   * @return {number} The number of fields that ended up with one or more dependency edges.
   */
  function applyDepsMap(deps) {
    if (!deps) {
      return 0;
    }
    let colored = 0;
    Object.keys(deps).forEach(function (field) {
      const list = deps[field] || [];
      applyFieldDeps(field, list);
      if (list.length) {
        colored += 1;
      }
    });
    return colored;
  }

  /**
   * Build the " Updated dependency colours for N field(s)." suffix appended to the auto/improve
   * completion message (empty when no field gained an edge).
   * @param {number} colored The number of fields with at least one dependency edge.
   * @return {string}
   */
  function depsSuffix(colored) {
    return colored
      ? " " +
        t(
          "Updated dependency colours for {n} field(s).",
          "Đã cập nhật màu phụ thuộc cho {n} field.",
          {n: colored}
        )
      : "";
  }
  improveAllBtn.addEventListener("click", function () {
    improveAllBtn.disabled = true;
    setMsg(
      '<span class="sn-spin"></span>' +
        t("Improving all unlocked prompts…", "Đang cải thiện mọi prompt chưa khóa…"),
      false
    );
    send(
      "improve_all",
      {
        note_type: noteTypeSel.value,
        base_field: baseSel.value,
        rows: collectRows(),
        decks: selectedDeckIds()
      },
      null
    );
  });

  // Save first reconciles any changed edges through the review popovers, then persists.
  // beginSaveWithSync/performSave are hoisted function declarations in 06-graph.js (which is
  // concatenated after this file), so hoisting makes them callable here.
  saveBtn.addEventListener("click", beginSaveWithSync);

  // Cancel names the note type on screen: in its pane the page is drawn again, as saved, on it.
  document.getElementById("sn-cancel").addEventListener("click", function () {
    send("cancel", {note_type: noteTypeSel.value}, null);
  });
