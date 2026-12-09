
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
   *     allow_empty_fields, ...}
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
  }

  /**
   * Read the option checkboxes back into the flags object sent with `save`.
   * @return {!Object}
   */
  function collectOptions() {
    // The clipper toggles (which clipper's notes are filled, discarding an unfilled clip) are
    // the Clippers page's now: never sent from here, so they keep what is stored.
    const opts = {
      generate_at_review: optGenReview.checked,
      batch_in_background: optBatchBackground.checked,
      overwrite_scope: optOverwriteScope.value,
      regenerate_when_batching: optRegenBatch.checked,
      allow_empty_fields: optAllowEmpty.checked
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
   * @param {string} name "general" | "tools" | "advanced".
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
  // Providers, keys, usage and local models are Omnia's, shared by every AI feature, so
  // they live in the AI settings window. These open it on the subtab the reader came for.
  document.getElementById("sn-open-ai-settings").addEventListener("click", function () {
    send("open_ai_settings", {tab: "keys"}, null);
  });
  document.getElementById("sn-open-ai-runtimes").addEventListener("click", function () {
    send("open_ai_settings", {tab: "runtimes"}, null);
  });
  // The clippers (installing them, what they look up, the notes they add) are a page of their
  // own, on the same level as the AI settings.
  document.getElementById("sn-open-clippers").addEventListener("click", function () {
    send("open_clippers", {}, null);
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
