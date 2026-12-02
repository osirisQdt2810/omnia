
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
      label.title =
        "ON: when this tool saves a card (tagged " + integ.key + ") with auto-generate on, " +
        "Omnia fills that note's empty smart fields in the background.\n" +
        "OFF: clipped cards are saved as-is — run a batch to fill them later.";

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
        typeof count === "number"
          ? "Detected " + count + " card(s) from this integration."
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
        if (btn.textContent === "Checking…") {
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
    btn.textContent = "Checking…";
    btn.disabled = true;
    btn.title =
      integ.install_kind === "web"
        ? "Clone the extension + open chrome://extensions to load it (Chrome can't auto-install)."
        : "One click: clone, build, install, and open the app (first run takes a few minutes).";
    const prog = document.createElement("span");
    prog.className = "sn-integ-status";
    prog.id = "sn-install-status-" + integ.key;
    btn.addEventListener("click", function () {
      btn.disabled = true;
      prog.textContent = "Starting…";
      send("install_integration", {key: integ.key}, function (res) {
        if (!res || res.started === false) {
          btn.disabled = false;
          prog.textContent = (res && res.error) || "Could not start.";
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
    btn.textContent = "Lookup…";
    btn.title =
      "Choose which note types this clipper searches, and which fields it shows, when you " +
      "look a word up from it. Saved separately for each clipper.";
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
    btn.textContent = web ? "Reload" : "Open";
    btn.disabled = true;
    btn.title = web
      ? "Reload the extension in whichever Chrome profile it is loaded in, and open its " +
        "Settings. Needs Chrome installed and the extension already loaded."
      : "Re-open the installed Omnia Desktop Clipper.";
    btn.addEventListener("click", function () {
      btn.disabled = true;
      prog.textContent = web ? "Reloading…" : "Opening…";
      send("launch_integration", {key: integ.key}, function (res) {
        if (!res || res.started === false) {
          btn.disabled = false;
          prog.textContent = (res && res.error) || "Could not start.";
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
      btn.textContent = web ? "Set up…" : "Install app";
      btn.disabled = false;
    } else if (st.upgrade) {
      btn.textContent = "Upgrade";
      btn.disabled = false;
    } else {
      btn.textContent = "Up to date";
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
        if (el) el.textContent = result.message || "Done ✓";
      } else {
        // Just cloned/pulled + built → now at the latest commit: reflect "Up to date".
        if (btn) applyInstallState(btn, {installed: true, upgrade: false});
        if (el) el.textContent = "Done ✓";
      }
    } else {
      if (wasLaunch) {
        if (launch) launch.disabled = false;
      } else if (btn) {
        btn.disabled = false; // let them retry (label stays the actionable one)
      }
      if (el) el.textContent = "Failed: " + ((result && result.error) || "unknown error");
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

  optionsBtn.addEventListener("click", function () {
    // Always open on the General tab; Account + Advanced load their data on first show.
    showTab("general");
    optionsModal.hidden = false;
    // Fire the integrations status check now (bridge is ready on a user click, unlike the baked
    // initial render) so the buttons resolve to Install / Upgrade / Up-to-date.
    refreshInstallStatus();
  });
  optionsClose.addEventListener("click", closeOptions);
  optionsDone.addEventListener("click", closeOptions);
  optionsModal.addEventListener("click", function (e) {
    if (e.target === optionsModal) {
      closeOptions();
    }
  });

  // The per-language Auto-detect voice map opens in its own popup (✕ / Done / backdrop close).
  function closeAutoVoices() {
    autovoicesModal.hidden = true;
  }
  autovoicesClose.addEventListener("click", closeAutoVoices);
  autovoicesDone.addEventListener("click", closeAutoVoices);
  autovoicesModal.addEventListener("click", function (e) {
    if (e.target === autovoicesModal) {
      closeAutoVoices();
    }
  });

  // --- Native runtimes (Advanced tab; ADR-005) -------------------------------------
  // Optional local engines (TTS/...) installed into an isolated venv. Each row is a checkbox
  // (checked = installed) + a status line. Ticking installs OFF-THREAD (the result is pushed
  // back through window.__snNativeRuntime*); unticking uninstalls (fast, synchronous callback).

  // Names with an install in flight. Re-opening the Advanced tab re-renders rows from the
  // server payload (installed=false during an install); without this an in-flight row would
  // render enabled+unchecked and a second click would fire a concurrent install.
  const nativeInFlight = new Set();

  /** Fetch the registered native runtimes and (re)render the panel. */
  function loadNativeRuntimes() {
    send("native_runtimes", {}, renderNativeRuntimes);
  }

  /**
   * Render the grouped native-runtime rows into #sn-native-list.
   * @param {?Object} res {sections: [{section, runtimes: [{name, label, size_hint, installed}]}]}.
   */
  function renderNativeRuntimes(res) {
    nativeListEl.innerHTML = "";
    const sections = (res && res.sections) || [];
    if (!sections.length) {
      nativeListEl.innerHTML = '<div class="sn-acct-empty">No native runtimes available.</div>';
      return;
    }
    sections.forEach(function (group) {
      const head = document.createElement("div");
      head.className = "sn-native-section";
      head.textContent = (group.section || "").toUpperCase();
      nativeListEl.appendChild(head);
      (group.runtimes || []).forEach(function (rt) {
        nativeListEl.appendChild(nativeRuntimeRow(rt));
      });
    });
  }

  /**
   * Build one runtime row: a checkbox (checked = installed) + label/size + a status line.
   * @param {!Object} rt {name, label, size_hint, installed}.
   * @return {!HTMLElement}
   */
  function nativeRuntimeRow(rt) {
    const row = document.createElement("label");
    row.className = "sn-native-row";
    row.dataset.name = rt.name;

    // An install in flight for this runtime wins over the (stale) server ``installed`` flag:
    // render it checked + disabled + "Installing…" so a re-render can't fire a second install.
    const inFlight = nativeInFlight.has(rt.name);

    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "sn-native-toggle";
    check.checked = inFlight || !!rt.installed;
    check.disabled = inFlight;
    check.title = rt.installed ? "Remove this runtime" : "Install this runtime";

    const main = document.createElement("div");
    main.className = "sn-native-main";
    const label = document.createElement("div");
    label.className = "sn-native-label";
    label.textContent = rt.label;
    const size = document.createElement("div");
    size.className = "sn-native-size";
    size.textContent = rt.size_hint || "";
    const status = document.createElement("div");
    status.className = "sn-native-status";
    if (inFlight) {
      setNativeStatus(status, '<span class="sn-spin"></span>Installing…', false, true);
    } else {
      setNativeStatus(status, rt.installed ? "Installed ✓" : "Not installed", rt.installed);
    }
    main.appendChild(label);
    main.appendChild(size);
    main.appendChild(status);

    check.addEventListener("change", function () {
      if (check.checked) {
        check.disabled = true;
        nativeInFlight.add(rt.name);
        setNativeStatus(status, '<span class="sn-spin"></span>Installing…', false, true);
        send("set_native_runtime", {name: rt.name, enabled: true}, null);
      } else {
        setNativeStatus(status, "Removing…", false);
        send("set_native_runtime", {name: rt.name, enabled: false}, function (r) {
          setNativeStatus(status, "Not installed", false);
          if (r && r.error) {
            setNativeStatus(status, "Error: " + r.error, false, false, true);
            check.checked = true;  // uninstall failed → it's still installed
          }
        });
      }
    });

    // Content on the left, the toggle on the right (the row is space-between).
    row.appendChild(main);
    row.appendChild(check);
    return row;
  }

  /**
   * Set a runtime row's status line (text or HTML), styling it as installed/idle/error.
   * @param {!HTMLElement} el The status node.
   * @param {string} text The status content.
   * @param {boolean} ok Whether to style it as installed (accent).
   * @param {boolean=} html Whether `text` is HTML (e.g. the spinner) vs plain text.
   * @param {boolean=} isErr Whether to style it as an error.
   */
  function setNativeStatus(el, text, ok, html, isErr) {
    el.className =
      "sn-native-status" + (ok ? " sn-native-ok" : "") + (isErr ? " sn-err" : "");
    if (html) {
      el.innerHTML = text;
    } else {
      el.textContent = text;
    }
  }

  /** Find a native-runtime row's status node by runtime name. */
  function nativeStatusFor(name) {
    const row = nativeListEl.querySelector('.sn-native-row[data-name="' + name + '"]');
    return row ? row.querySelector(".sn-native-status") : null;
  }

  /**
   * Receive an install progress line (off-thread) and show it on the runtime's status.
   * @param {string} name The runtime name.
   * @param {string} msg The progress line.
   */
  window.__snNativeRuntimeProgress = function (name, msg) {
    const status = nativeStatusFor(name);
    if (status) {
      // The backend message is already a full phrase ("creating runtime environment…",
      // "installing … (this may take a while)") — show it as-is, no "Installing…" prefix.
      setNativeStatus(status, '<span class="sn-spin"></span>' + esc(msg), false, true);
    }
  };

  /**
   * Receive the final install outcome (off-thread): installed ✓ or an error; sync the checkbox.
   * @param {string} name The runtime name.
   * @param {?Object} res {installed} on success, {installed:false, error} on failure.
   */
  window.__snNativeRuntimeDone = function (name, res) {
    nativeInFlight.delete(name);
    const row = nativeListEl.querySelector('.sn-native-row[data-name="' + name + '"]');
    if (!row) {
      return;
    }
    const check = row.querySelector(".sn-native-toggle");
    const status = row.querySelector(".sn-native-status");
    check.disabled = false;
    if (res && res.installed) {
      check.checked = true;
      setNativeStatus(status, "Installed ✓", true);
    } else {
      check.checked = false;
      setNativeStatus(status, "Error: " + ((res && res.error) || "install failed"), false, false, true);
    }
  };

  // --- Account tab -----------------------------------------------------------------
  // The merged models-in-use + usage tables (per kind), the OpenRouter credit line, and the
  // playground all live behind the Account tab. Data is fetched lazily the first time the
  // Account tab is shown so opening Options stays instant.
  let acctModels = {text: [], image: [], sound: []};
  let acctDefaults = {
    text: {provider: "", model: ""},
    image: {provider: "", model: ""},
    sound: {provider: "", model: ""}
  };
  let acctSubtab = "text";
  let acctLoaded = false;
  // The saved global Auto-detect map (lang -> "provider:voice"), cached from account_data. The
  // SOURCE OF TRUTH for generation; the catalog's auto_voice_options only populate the picker.
  let acctAutoVoices = {};
  // Keys subtab: lazily loaded provider credential cards.
  let keysLoaded = false;
  let keysData = [];
  // Each kind sub-tab has its OWN playground (input + last result) — switching tabs must not
  // carry one kind's prompt/result into another. Keyed by sub-tab name (text/image/sound).
  const pgState = {
    text: {input: "", result: null},
    image: {input: "", result: null},
    sound: {input: "", result: null}
  };

  /** Map a generation kind (text/image/tts) to its Account sub-tab name. */
  function kindToSub(kind) {
    return kind === "tts" ? "sound" : kind;
  }

  /**
   * Switch the visible Options tab; lazy-load each tab's data the first time it's shown.
   * @param {string} name "general" | "account" | "tools" | "integrations" | "advanced".
   */
  function showTab(name) {
    Array.prototype.forEach.call(document.querySelectorAll(".sn-tab"), function (t) {
      t.classList.toggle("sn-tab-active", t.dataset.tab === name);
    });
    Array.prototype.forEach.call(document.querySelectorAll(".sn-tabpane"), function (p) {
      p.hidden = p.dataset.pane !== name;
    });
    if (name === "account" && !acctLoaded) {
      acctLoaded = true;
      send("account_data", {}, renderAccount);
      send("account_credit", {}, null);
    }
    if (name === "advanced") {
      loadNativeRuntimes();  // refresh install state each time the Advanced tab opens
    }
    if (name === "tools") {
      loadUserTools();  // re-read user_files/tools each time (the folder is editable by hand)
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll(".sn-tab"), function (tab) {
    tab.addEventListener("click", function () {
      showTab(tab.dataset.tab);
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (sub) {
    sub.addEventListener("click", function () {
      savePlayground();  // stash the OUTGOING kind's prompt before switching
      acctSubtab = sub.dataset.subtab;
      Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (s) {
        s.classList.toggle("sn-subtab-active", s.dataset.subtab === acctSubtab);
      });
      showAccountSubtab();
    });
  });

  /** Stash the current playground prompt into the active kind's state (no-op on Keys). */
  function savePlayground() {
    if (pgState[acctSubtab]) {
      pgState[acctSubtab].input = acctInput.value;
    }
  }

  /** Restore the active kind's playground prompt + last result (clears on Keys). */
  function restorePlayground() {
    const st = pgState[acctSubtab];
    acctInput.value = st ? st.input : "";
    acctMsgEl.textContent = "";
    renderPlaygroundResult(st ? st.result : null);
  }

  /**
   * Show the active Account sub-tab: the kind panes (text/image/sound) share a default-model
   * picker + usage table + playground; the Keys sub-tab swaps in the credential cards.
   */
  function showAccountSubtab() {
    const isKeys = acctSubtab === "keys";
    acctKindEl.hidden = isKeys;
    keysEl.hidden = !isKeys;
    if (isKeys) {
      if (!keysLoaded) {
        keysLoaded = true;
        send("account_keys", {}, renderKeys);
      }
      // Refresh the OpenRouter quota bar (off-thread; best-effort).
      send("account_keys_credit", {}, null);
    } else {
      renderAccountPane();
      restorePlayground();
    }
  }

  /**
   * Receive the account_data response: cache the merged models + central defaults and render
   * the active kind pane.
   * @param {?Object} res {models: {text, image, sound}, defaults: {text, image, sound}}.
   */
  function renderAccount(res) {
    acctModels = (res && res.models) || {text: [], image: [], sound: []};
    if (res && res.defaults) {
      acctDefaults = res.defaults;
    }
    if (res && res.auto_voices) {
      acctAutoVoices = res.auto_voices;
    }
    renderAccountPane();
  }

  /** Render a kind sub-tab: the default-model picker, the Auto-detect editor (sound), the usage table. */
  function renderAccountPane() {
    renderDefaultPicker();
    renderAutoVoices();
    renderUsageTable();
  }

  /**
   * Render the global "Auto-detect voices" editor (sound subtab only): one row per language
   * mapping its detected language to a concrete provider·voice. The map is the source of truth
   * for generation; this editor only writes lang -> "provider:voice" via set_auto_voice. A
   * saved value not in the current options is preserved as a trailing "… (saved)" option so a
   * seed/refresh difference (or a value picked elsewhere) never silently drops the mapping.
   */
  function renderAutoVoices() {
    const isSound = acctSubtab === "sound";
    acctAutoVoicesEl.hidden = !isSound;
    acctAutoVoicesEl.innerHTML = "";
    if (!isSound) {
      return;
    }

    const head = document.createElement("div");
    head.className = "sn-acct-default-title";
    head.textContent =
      "Auto-detect voices — a sound field left on “Auto-detect” speaks in the detected " +
      "language using the voice you map here.";
    acctAutoVoicesEl.appendChild(head);

    // The section stays compact: one button to open the per-language map popup. (Refresh
    // voices lives in the Default-voice section above.)
    const configure = document.createElement("button");
    configure.type = "button";
    configure.className = "sn-btn sn-btn-magic";
    configure.textContent = "Choose voices…";
    configure.addEventListener("click", openAutoVoices);
    acctAutoVoicesEl.appendChild(configure);
  }

  /** Open the per-language Auto-detect voice-map popup and render its rows. */
  function openAutoVoices() {
    renderAutoVoicesList();
    autovoicesModal.hidden = false;
  }

  /** Render one row per language (label + cross-provider voice select) into the popup list. */
  function renderAutoVoicesList() {
    autovoicesListEl.innerHTML = "";
    (CATALOG.languages || []).forEach(function (lang) {
      if (!lang.code) {
        return;
      }
      autovoicesListEl.appendChild(autoVoiceRow(lang));
    });
  }

  /**
   * Build one language's Auto-detect row: the language label + a select of its cross-provider
   * voice options (with a leading "(not set)" and the saved value preserved).
   * @param {!Object} lang {code, label}.
   * @return {!HTMLElement}
   */
  function autoVoiceRow(lang) {
    const opts = (CATALOG.auto_voice_options && CATALOG.auto_voice_options[lang.code]) || [];
    const options = [{value: "", label: "(not set)"}].concat(opts);
    const wrap = labeledCell(lang.label);
    wrap.label.classList.add("sn-acct-autovoice-row");
    fillCellSelect(
      wrap.cell,
      "sn-acct-autovoice-sel",
      options,
      acctAutoVoices[lang.code] || "",
      function (value) {
        acctAutoVoices[lang.code] = value;
        send("set_auto_voice", {lang: lang.code, value: value}, function (res) {
          if (res && res.auto_voices) {
            acctAutoVoices = res.auto_voices;
          }
        });
      }
    );
    return wrap.label;
  }

  /**
   * Receive the refreshed voices (off-thread): merge the Auto-detect options AND the per-provider
   * voices into the catalog, then re-render the editor. NEVER touches the saved map — purely
   * additive to the pickers.
   * @param {?Object} res {auto_voice_options, voices} on success, {error} on failure.
   */
  window.__snVoicesRefreshed = function (res) {
    if (res && res.auto_voice_options) {
      CATALOG.auto_voice_options = res.auto_voice_options;
    }
    // Merge the refreshed per-provider voices so the Default/row voice pickers (voiceEntries →
    // CATALOG.voices) reflect them too, not just the Auto-detect dropdowns.
    if (res && res.voices) {
      CATALOG.voices = Object.assign({}, CATALOG.voices || {}, res.voices);
    }
    if (acctSubtab === "sound") {
      renderDefaultPicker();  // re-enables the Refresh button in the default-voice section
      if (!autovoicesModal.hidden) {
        renderAutoVoicesList();  // refresh the open popup's dropdowns
      }
    }
  };

  /**
   * Render the central default-model picker for the active kind: a provider select + a
   * model/voice select, seeded from the cached defaults. Changing either persists the central
   * [llm]/[tts] default (used for detect-language, Auto-prompt, Improve, and inherited fields).
   */
  function renderDefaultPicker() {
    if (acctSubtab === "keys") {
      return;
    }
    const kind = acctSubtab;
    const def = acctDefaults[kind] || {provider: "", model: ""};
    const isSound = kind === "sound";
    const provOpts = providerNames(isSound ? "tts" : kind).map(function (p) {
      return {value: p, label: p};
    });
    const modelOpts = isSound
      ? voiceEntries(def.provider).map(function (v) {
          return {value: v.voice, label: v.label};
        })
      : modelValues(kind, def.provider).map(function (m) {
          return {value: m, label: m};
        });

    acctDefaultEl.innerHTML = "";
    const title = document.createElement("div");
    title.className = "sn-acct-default-title";
    title.textContent =
      "Default " +
      (isSound ? "voice" : "model") +
      " — used for detect-language, ✨ Auto-prompt, ✦ Improve, and any field left on “(inherit)”.";
    acctDefaultEl.appendChild(title);

    const row = document.createElement("div");
    row.className = "sn-acct-default-row";
    const prov = labeledCell("Provider");
    fillCellSelect(prov.cell, "sn-acct-default-sel", provOpts, def.provider, function (value) {
      applyDefaultModel(kind, value, "");
    });
    const mdl = labeledCell(isSound ? "Voice" : "Model");
    if (isSound && modelOpts.length === 0) {
      // This provider exposes no selectable voice (e.g. google_translate picks by language /
      // TLD, not a named voice). Show a muted note instead of an empty, unusable dropdown.
      const note = document.createElement("span");
      note.className = "sn-acct-default-note";
      note.textContent = "— this provider has no selectable voice —";
      mdl.cell.appendChild(note);
    } else {
      fillCellSelect(mdl.cell, "sn-acct-default-sel", modelOpts, def.model, function (value) {
        applyDefaultModel(kind, def.provider, value);
      });
    }
    row.appendChild(prov.label);
    row.appendChild(mdl.label);
    acctDefaultEl.appendChild(row);

    if (isSound) {
      const refresh = document.createElement("button");
      refresh.type = "button";
      refresh.className = "sn-btn sn-acct-refresh-voices";
      refresh.textContent = "↻ Refresh voices";
      refresh.title =
        "Re-fetch the provider's full voice list (e.g. edge_tts) so more voices are " +
        "available to pick — for this default and the Auto-detect map. Needs internet.";
      refresh.addEventListener("click", function () {
        refresh.disabled = true;
        refresh.textContent = "↻ Refreshing…";
        send("refresh_voices", {}, null);
      });
      acctDefaultEl.appendChild(refresh);
    }
  }

  /**
   * Build a labelled control wrapper: a <label> with a caption span + an inner cell the
   * caller fills (e.g. via fillCellSelect).
   * @param {string} text The caption.
   * @return {{label: !HTMLElement, cell: !HTMLElement}}
   */
  function labeledCell(text) {
    const label = document.createElement("label");
    label.className = "sn-acct-default-field";
    const span = document.createElement("span");
    span.className = "sn-acct-default-label";
    span.textContent = text;
    const cellDiv = document.createElement("div");
    label.appendChild(span);
    label.appendChild(cellDiv);
    return {label: label, cell: cellDiv};
  }

  /**
   * Persist a central default-model change and refresh the picker from the server's response
   * (the server recomputes both text & image since they share one LLM provider).
   * @param {string} kind text | image | sound
   * @param {string} provider The chosen provider.
   * @param {string} model The chosen model/voice ("" = keep the provider's stored model).
   */
  function applyDefaultModel(kind, provider, model) {
    send(
      "set_default_model",
      {kind: kind, provider: provider, model: model},
      function (res) {
        if (res && res.defaults) {
          acctDefaults = res.defaults;
        }
        if (res && res.error) {
          acctMsgEl.className = "sn-msg sn-err";
          acctMsgEl.textContent = res.error;
        }
        renderDefaultPicker();
      }
    );
  }

  /** Render the usage table for the active sub-tab (kind) from the cached models. */
  function renderUsageTable() {
    const rows = acctModels[acctSubtab] || [];
    if (!rows.length) {
      acctUsageEl.innerHTML = '<div class="sn-acct-empty">No models in use for this kind yet.</div>';
      return;
    }
    let html =
      '<table class="sn-acct-table"><thead><tr>' +
      "<th>Provider</th><th>Model</th><th>Calls</th><th>In</th><th>Out</th><th>Last</th>" +
      "</tr></thead><tbody>";
    rows.forEach(function (r) {
      html +=
        "<tr><td>" +
        esc(r.provider) +
        "</td><td>" +
        esc(r.model) +
        '</td><td class="sn-acct-num">' +
        (r.calls || 0) +
        '</td><td class="sn-acct-num">' +
        amount(r.in_tokens, r.in_chars) +
        '</td><td class="sn-acct-num">' +
        amount(r.out_tokens, r.out_chars) +
        "</td><td>" +
        fmtTime(r.last_used_ts) +
        "</td></tr>";
    });
    acctUsageEl.innerHTML = html + "</tbody></table>";
  }

  /**
   * Format a usage amount: exact tokens when the provider reported them, else the rough
   * character count (TTS / google_translate don't return tokens).
   * @param {?number} tokens Exact token count (0/absent → fall back to chars).
   * @param {?number} chars Character count.
   * @return {string}
   */
  function amount(tokens, chars) {
    if (tokens) {
      return tokens + " tok";
    }
    return chars ? "~" + chars + " ch" : "0";
  }

  /**
   * Format a unix timestamp (seconds) for the "Last" column ("—" when never used).
   * @param {?number} ts Epoch seconds, or null.
   * @return {string}
   */
  function fmtTime(ts) {
    if (!ts) {
      return "—";
    }
    return new Date(ts * 1000).toLocaleString();
  }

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

  /**
   * Receive the OpenRouter credit (off-thread). Shows remaining/total or hides on error.
   * @param {?Object} res {remaining, total, used} or {error}.
   */
  window.__snCreditResult = function (res) {
    if (res && typeof res.remaining === "number") {
      acctCreditEl.className = "sn-acct-credit sn-acct-credit-ok";
      acctCreditEl.textContent =
        "OpenRouter credit: " +
        res.remaining.toFixed(2) +
        " remaining of " +
        (res.total || 0).toFixed(2) +
        " (used " +
        (res.used || 0).toFixed(2) +
        ").";
      return;
    }
    // No fetchable balance — show the honest per-provider note (not a blank line).
    acctCreditEl.className = "sn-acct-credit";
    acctCreditEl.textContent = (res && (res.note || res.error)) || "";
  };

  // Playground: run the active kind's provider once with the typed input.
  acctRunBtn.addEventListener("click", function () {
    const input = acctInput.value;
    if (!input.trim()) {
      acctMsgEl.className = "sn-msg sn-err";
      acctMsgEl.textContent = "Type something to test first.";
      return;
    }
    savePlayground();  // keep this kind's prompt
    acctRunBtn.disabled = true;
    acctMsgEl.className = "sn-msg";
    acctMsgEl.innerHTML = '<span class="sn-spin"></span>Running…';
    acctOutEl.className = "sn-acct-out";
    acctOutEl.innerHTML = "";
    // The engine dispatches on the generation kind, where sound is "tts".
    const kind = acctSubtab === "sound" ? "tts" : acctSubtab;
    // Test exactly what the picker shows (its first option may not be a saved default yet),
    // not the stored config: read the live provider + model/voice selects.
    const sels = acctDefaultEl.querySelectorAll(".sn-acct-default-sel");
    const provider = sels[0] ? sels[0].value : "";
    const pick = sels[1] ? sels[1].value : "";
    const isSound = acctSubtab === "sound";
    send(
      "account_test",
      {
        kind: kind,
        input: input,
        provider: provider,
        model: isSound ? "" : pick,
        voice: isSound ? pick : "",
      },
      null
    );
  });

  /**
   * Receive an account-test result (off-thread): render it + remember it for its kind's tab.
   * @param {?Object} res {kind, text|image|message} on success, {kind, error} on failure.
   */
  window.__snAccountTestResult = function (res) {
    acctRunBtn.disabled = false;
    acctMsgEl.textContent = "";
    renderPlaygroundResult(res);
    if (res && res.kind) {
      pgState[kindToSub(res.kind)].result = res;
    }
  };

  /**
   * Render a playground result into the output area: text HTML, the generated image, or a
   * sound line with a "Play again" button. Null clears it.
   * @param {?Object} res The result payload (or null to clear).
   */
  function renderPlaygroundResult(res) {
    if (!res) {
      acctOutEl.className = "sn-acct-out";
      acctOutEl.innerHTML = "";
      return;
    }
    if (res.error) {
      acctOutEl.className = "sn-acct-out sn-err";
      acctOutEl.textContent = res.error;
      return;
    }
    acctOutEl.className = "sn-acct-out";
    acctOutEl.innerHTML = "";
    if (res.kind === "text") {
      acctOutEl.textContent = res.text || "(empty result)"; // model output as TEXT (XSS guard)
    } else if (res.kind === "image") {
      // A generated image can be several MB and would overflow the dialog if rendered inline —
      // show a line + a Preview button that opens the borderless full-screen lightbox.
      acctOutEl.appendChild(imageResultNode(res));
    } else if (res.kind === "tts") {
      const line = document.createElement("div");
      line.textContent = "🔊 " + (res.message || "Audio played.");
      acctOutEl.appendChild(line);
      if (res.can_replay) {
        const replay = document.createElement("button");
        replay.type = "button";
        replay.className = "sn-btn sn-acct-replay";
        replay.textContent = "🔊 Play again";
        replay.addEventListener("click", function () {
          send("replay_audio", {}, null);
        });
        acctOutEl.appendChild(replay);
      }
    }
  }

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
    const name = window.prompt("New field name:");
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
      setMsg("Auto-prompt wrote prompts for " + n + " field(s)." + depsSuffix(colored), false);
    } else {
      setMsg(esc((res && res.error) || "Auto-prompt failed — see logs."), true);
    }
  };
  autoBtn.addEventListener("click", function () {
    autoBtn.disabled = true;
    setMsg('<span class="sn-spin"></span>Auto-prompt is writing prompts…', false);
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
      setMsg("Improved " + n + " prompt(s)." + depsSuffix(colored), false);
    } else {
      setMsg(esc((res && res.error) || "Improve all failed — see logs."), true);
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
      ? " Updated dependency colours for " + colored + " field(s)."
      : "";
  }
  improveAllBtn.addEventListener("click", function () {
    improveAllBtn.disabled = true;
    setMsg('<span class="sn-spin"></span>Improving all unlocked prompts…', false);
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

  document.getElementById("sn-cancel").addEventListener("click", function () {
    send("cancel", {}, null);
  });
