/**
 * @fileoverview Memory Stages' settings page (gui/reviewing/word_mastery/page.py).
 *
 * Drawn from `window.__MS`, what Python baked in (form.MemoryStagesForm.payload): the note
 * types Memory Stages manages, each one's card templates with their roles, the question formats
 * they can show and its answer overlay (asked for with `note_type` the first time it is shown),
 * and the thresholds, in the learner's units. A note type's setup check is asked for as it is
 * changed (`checks`). A setting's name opens its explanation in a panel of the page (`help`).
 * Its terms, the Terms button and the formats row link to guide pages (Memory Stages' terms page,
 * the shared glossary): Python opens them in the guide viewer at the term, with the way back to
 * this page (`guide-link`).
 *
 * It saves as it changes, like every other pane (gui/shell/kit/web/auto-save.js): a pick or a tick
 * at once, a number once the typing pauses. Each save sends the page's whole edit (`save`), so a
 * note type's roles and its overlay, one setup, are judged together: Python checks it, keeps a
 * setup that works (saying in the pane's callout what only looks wrong) and refuses one that
 * cannot work, which stays on screen and goes again with the next change. The settings window's
 * toast says what was saved and offers Undo, which has this page drawn anew from what is stored
 * (`omniaRestored` → `revert`).
 *
 * The page reports what the learner DID; whether that changes anything is Python's call.
 */
(function () {
  const P = window.__MS;
  const ui = P.ui;
  const root = document.getElementById("ms-page");
  const roleDefault = {};
  P.roles.forEach(function (role) { roleDefault[role.key] = role.overlay; });

  /**
   * Post an op to Python through the shared sender (`omniaSend`, gui/shell/kit/web/bridge.js), which
   * waits for Anki's bridge.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("word_mastery", op, data, cb);
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  /**
   * A setting's (or a term's) name, as a link to its explanation.
   * @param {string} words
   * @param {string} href `setting:<key>`, or a term's link (`terms.md#stage`).
   * @return {!Element}
   */
  function helpLink(words, href) {
    const link = el("button", "ms-link", words + " ⓘ");  // i18n: keep (a symbol)
    link.type = "button";
    link.setAttribute("data-href", href);
    link.setAttribute("aria-label", words);
    return link;
  }

  // --- the page's frame ------------------------------------------------------------------
  const head = el("header", "ms-head");
  const titles = el("div", "ms-titles");
  titles.appendChild(el("h1", "ms-title", ui.heading));
  titles.appendChild(el("p", "ms-intro", ui.intro));
  // How a save went, in a window of its own; in the settings window its toast and callout say it.
  const status = el("p", "ms-status");
  status.setAttribute("role", "status");
  status.hidden = true;
  titles.appendChild(status);
  head.appendChild(titles);
  const termsButton = el("button", "ms-btn", ui.terms_button);
  termsButton.type = "button";
  termsButton.addEventListener("click", function () { openTerm(P.terms.page); });
  head.appendChild(termsButton);
  root.appendChild(head);

  const types = el("section", "ms-types");
  const listCard = el("div", "ms-card ms-list-card");
  types.appendChild(listCard);

  const editorCard = el("div", "ms-card ms-editor-card");
  editorCard.appendChild(el("h2", "ms-card-title", ui.templates));
  const editorRow = el("div", "ms-editor-row");
  const editorArea = el("div", "ms-editor-area");
  const rolesAside = el("aside", "ms-roles-aside");
  rolesAside.appendChild(el("h3", "ms-aside-title", ui.roles_title));
  const rolesText = el("div", "ms-md");
  // Python drew it from the explanation's Markdown, every word escaped (guides/markdown.py).
  rolesText.innerHTML = P.rolesHtml;
  rolesAside.appendChild(rolesText);
  editorRow.appendChild(editorArea);
  editorRow.appendChild(rolesAside);
  editorCard.appendChild(editorRow);
  types.appendChild(editorCard);
  root.appendChild(types);

  const thresholds = el("section", "ms-thresholds");
  root.appendChild(thresholds);

  // --- the note types --------------------------------------------------------------------
  // Each note type opened so far: its editor (built once, kept while the page lives).
  const editors = {};
  const noteTypes = noteTypeList({
    collection: P.noteTypes.collection,
    chosen: P.noteTypes.chosen,
    missing: P.noteTypes.missing,
    texts: {
      title: ui.note_types, search: ui.note_types_search, add: ui.note_types_add,
      empty: ui.note_types_empty, remove: ui.note_types_remove,
      missingSuffix: ui.missing_suffix, missingTip: ui.note_types_missing_tip,
      hint: ui.note_types_hint,
    },
    onSelect: showEditor,
    onChange: function () { saver.now(); },
  });
  listCard.appendChild(noteTypes.node);

  /**
   * Show `name`'s editor (asking Python for it the first time), or say none is selected.
   * @param {?string} name
   */
  function showEditor(name) {
    editorArea.textContent = "";
    if (!name) {
      editorArea.appendChild(el("p", "ms-empty", ui.no_note_type));
      return;
    }
    if (editors[name]) {
      editorArea.appendChild(editors[name].node);
      return;
    }
    send("note_type", {name: name}, function (data) {
      if (!data || !data.templates || editors[name]) { return; }
      editors[name] = buildEditor(data);
      if (noteTypes.selected() === name) {
        editorArea.textContent = "";
        editorArea.appendChild(editors[name].node);
      }
    });
  }

  // --- one note type's editor ------------------------------------------------------------
  /**
   * The editor of one note type: its templates' roles and overlay switches, its formats, its
   * answer overlay and its setup check.
   * @param {!Object} data What Python sent (form.MemoryStagesForm.note_type).
   * @return {!Object} {node, state, initial, drawChecks}
   */
  function buildEditor(data) {
    const state = {roles: {}, overlayTemplates: {}, clicked: [], formats: data.formats.slice(),
      overlay: {switch: data.overlay.switch, mode: data.overlay.mode}};
    // A card type with a stored switch keeps it; the others follow their role until clicked.
    const own = {};
    const node = el("div", "ms-editor");

    const table = el("div", "ms-roles");
    const top = el("div", "ms-roles-row ms-roles-head");
    top.appendChild(el("span"));
    top.appendChild(el("span"));
    top.appendChild(helpLink(ui.overlay_column, "setting:overlay_templates"));
    table.appendChild(top);
    const boxes = {};
    data.templates.forEach(function (template) {
      state.roles[template.name] = template.role;
      state.overlayTemplates[template.name] = template.overlay;
      own[template.name] = template.own;
      const row = el("div", "ms-roles-row");
      row.appendChild(el("span", "ms-template",
        template.stale ? template.name + ui.stale_suffix : template.name));
      const role = el("select", "ms-select");
      role.setAttribute("aria-label", template.name);
      P.roles.forEach(function (each) {
        const option = el("option", null, each.label);
        option.value = each.key;
        role.appendChild(option);
      });
      role.value = template.role;
      const box = el("input", "ms-check");
      box.type = "checkbox";
      box.checked = template.overlay;
      box.setAttribute("aria-label", ui.overlay_column + " · " + template.name);
      boxes[template.name] = box;
      role.addEventListener("change", function () {
        state.roles[template.name] = role.value;
        if (!own[template.name] && state.clicked.indexOf(template.name) < 0) {
          box.checked = !!roleDefault[role.value];
          state.overlayTemplates[template.name] = box.checked;
        }
        edited();
      });
      box.addEventListener("change", function () {
        if (state.clicked.indexOf(template.name) < 0) { state.clicked.push(template.name); }
        state.overlayTemplates[template.name] = box.checked;
        edited();
      });
      row.appendChild(role);
      row.appendChild(box);
      table.appendChild(row);
    });
    node.appendChild(table);
    if (!data.templates.length) {
      node.appendChild(el("p", "ms-empty", ui.no_templates));
    }

    const formats = el("div", "ms-formats");
    formats.appendChild(helpLink(ui.formats_label, P.terms.formats));
    const formatBoxes = [];
    P.formats.forEach(function (value) {
      const label = el("label", "ms-format");
      const box = el("input", "ms-check");
      box.type = "checkbox";
      box.checked = data.formats.indexOf(value) >= 0;
      box.addEventListener("change", function () {
        // A note type's cards must be askable somehow: the last format cannot go.
        if (!formatBoxes.some(function (b) { return b.checked; })) {
          box.checked = true;
          return;
        }
        state.formats = P.formats.filter(function (v, i) { return formatBoxes[i].checked; });
        edited();
      });
      formatBoxes.push(box);
      label.appendChild(box);
      label.appendChild(el("span", null, value));
      formats.appendChild(label);
    });
    node.appendChild(formats);

    const overlay = el("div", "ms-overlay");
    overlay.appendChild(el("h3", "ms-sub-title", ui.overlay_box));
    overlay.appendChild(el("p", "ms-hint", ui.overlay_hint));
    const grid = el("div", "ms-overlay-grid");
    const followers = [];
    const switchBox = el("input", "ms-check");
    switchBox.type = "checkbox";
    switchBox.checked = data.overlay.switch;
    switchBox.setAttribute("aria-label", P.overlayLabels.overlay);
    switchBox.addEventListener("change", function () {
      state.overlay.switch = switchBox.checked;
      edited();
    });
    overlayRow(grid, helpLink(P.overlayLabels.overlay, "setting:overlay"), switchBox);
    const pickers = {};
    data.overlay.pickers.forEach(function (picker, index) {
      state.overlay[picker.key] = picker.value;
      const select = el("select", "ms-select");
      select.setAttribute("aria-label", picker.label);
      picker.options.forEach(function (entry) {
        const option = el("option", null, entry.label);
        option.value = entry.value;
        select.appendChild(option);
      });
      select.value = picker.value;
      select.addEventListener("change", function () {
        state.overlay[picker.key] = select.value;
        greyOut();
        edited();
      });
      pickers[picker.key] = select;
      const label = helpLink(picker.label, "setting:" + picker.key);
      overlayRow(grid, label, select);
      if (index > 0) { followers.push([label, select]); }
      if (index === 0) {
        // Right under the answer field: how that answer is given.
        const mode = el("select", "ms-select");
        mode.setAttribute("aria-label", P.overlayLabels.answer_mode);
        P.modes.forEach(function (each) {
          const option = el("option", null, each.label);
          option.value = each.value;
          mode.appendChild(option);
        });
        mode.value = data.overlay.mode;
        mode.addEventListener("change", function () {
          state.overlay.mode = mode.value;
          edited();
        });
        const modeLabel = helpLink(P.overlayLabels.answer_mode, "setting:answer_mode");
        overlayRow(grid, modeLabel, mode);
        followers.push([modeLabel, mode]);
      }
    });
    overlay.appendChild(grid);
    const checksTitle = el("h4", "ms-checks-title", ui.checks_title);
    const checks = el("ul", "ms-checks");
    overlay.appendChild(checksTitle);
    overlay.appendChild(checks);
    node.appendChild(overlay);

    /** Without an answer field there is no overlay: every other setting means nothing. */
    function greyOut() {
      const hasAnswer = !!state.overlay.answer_field;
      followers.forEach(function (pair) {
        pair[0].disabled = !hasAnswer;
        pair[1].disabled = !hasAnswer;
      });
    }
    greyOut();

    /** @param {!Array<string>} warnings */
    function drawChecks(warnings) {
      checks.textContent = "";
      (warnings.length ? warnings : [ui.checks_none]).forEach(function (line) {
        checks.appendChild(el("li", warnings.length ? "ms-warn" : "ms-ok", line));
      });
    }
    drawChecks(data.checks || []);

    const editor = {node: node, state: state, initial: JSON.stringify(state),
      drawChecks: drawChecks, timer: null, saved: false};
    // Every control here is a pick or a tick: saved at once, with the note type's whole setup.
    function edited() {
      saver.now();
      window.clearTimeout(editor.timer);
      editor.timer = window.setTimeout(function () {
        send("checks", {name: data.name, state: state}, function (warnings) {
          if (Array.isArray(warnings)) { drawChecks(warnings); }
        });
      }, 250);
    }
    return editor;
  }

  function overlayRow(grid, label, control) {
    const row = el("div", "ms-overlay-row");
    row.appendChild(label);
    row.appendChild(control);
    grid.appendChild(row);
  }

  // --- the thresholds --------------------------------------------------------------------
  // Each threshold's control, by key: what it reads now.
  const readers = {};
  const sections = {};
  P.sections.forEach(function (section) { sections[section.id] = section; });
  P.columns.forEach(function (ids) {
    const column = el("div", "ms-column");
    ids.forEach(function (id) { column.appendChild(sectionCard(sections[id])); });
    thresholds.appendChild(column);
  });

  /**
   * One titled section: its line, then a row per threshold.
   * @param {!Object} section
   * @return {!Element}
   */
  function sectionCard(section) {
    const card = el("div", "ms-card ms-section");
    card.appendChild(el("h2", "ms-card-title", section.title));
    card.appendChild(el("p", "ms-hint", section.blurb));
    section.rows.forEach(function (row) {
      const line = el("div", "ms-row");
      line.setAttribute("data-key", row.key);
      line.appendChild(helpLink(row.label, "setting:" + row.key));
      const control = el("span", "ms-control");
      if (row.unit === "switch") {
        const box = el("input", "ms-check");
        box.type = "checkbox";
        box.checked = !!row.value;
        box.setAttribute("aria-label", row.label);
        box.addEventListener("change", function () { saver.now(); });
        readers[row.key] = function () { return box.checked; };
        control.appendChild(box);
      } else {
        const box = el("input", "ms-number");
        box.type = "number";
        box.min = String(row.min);
        box.max = String(row.max);
        box.step = "1";
        box.value = String(row.value);
        box.setAttribute("aria-label", row.label);
        // Read as it is typed, so the box holds the last number in it (see below).
        box.addEventListener("input", function () {
          readers[row.key]();
          saver.later();
        });
        // What the box stands for: the last number typed in it, clamped to its range. An
        // emptied box still holds it, and shows it again once editing ends — as the settings
        // window's number boxes do — so a blank is never saved as something it does not say.
        let held = row.value;
        readers[row.key] = function () {
          const value = parseFloat(box.value);
          if (!isNaN(value)) {
            const scale = Math.pow(10, row.decimals);
            held = Math.round(Math.min(row.max, Math.max(row.min, value)) * scale) / scale;
          }
          return held;
        };
        // Leaving the box saves at once what was typed in it.
        box.addEventListener("blur", function () {
          box.value = String(readers[row.key]());
          saver.flush();
        });
        control.appendChild(box);
        control.appendChild(el("span", "ms-suffix", row.suffix.trim()));
      }
      line.appendChild(control);
      card.appendChild(line);
    });
    return card;
  }

  function readThresholds() {
    const values = {};
    Object.keys(readers).forEach(function (key) { values[key] = readers[key](); });
    return values;
  }

  // --- the explanations ------------------------------------------------------------------
  const help = el("aside", "ms-help");
  help.hidden = true;
  help.setAttribute("aria-label", ui.help_window);
  const helpBar = el("div", "ms-help-bar");
  const helpBack = el("button", "ms-btn", "← " + ui.back);  // i18n: keep (an arrow)
  helpBack.type = "button";
  const helpClose = el("button", "ms-btn ms-help-close", "×");  // i18n: keep (a symbol)
  helpClose.type = "button";
  helpClose.setAttribute("aria-label", t("Close", "Đóng"));
  helpBar.appendChild(helpBack);
  helpBar.appendChild(helpClose);
  const helpBody = el("div", "ms-md ms-help-body");
  help.appendChild(helpBar);
  help.appendChild(helpBody);
  root.appendChild(help);
  const history = [];

  /**
   * Show a setting's explanation in the panel.
   * @param {string} kind `setting`.
   * @param {string} target The setting key.
   */
  function openHelp(kind, target) {
    const last = history[history.length - 1];
    if (!last || last.kind !== kind || last.target !== target) {
      history.push({kind: kind, target: target});
    }
    drawHelp();
  }

  function drawHelp() {
    const page = history[history.length - 1];
    const reader = readers[page.target];
    send("help", {kind: page.kind, target: page.target, shown: reader ? reader() : null},
      function (res) {
        if (!res || !res.html) { return; }
        // Python drew it from the explanation's Markdown, every word escaped.
        helpBody.innerHTML = res.html;
        helpBack.disabled = history.length < 2;
        help.hidden = false;
        helpBody.scrollTop = 0;
      });
  }

  helpBack.addEventListener("click", function () {
    if (history.length > 1) {
      history.pop();
      drawHelp();
    }
  });
  helpClose.addEventListener("click", function () { help.hidden = true; });

  /**
   * Open the guide page `href` points at (a term, or Memory Stages' terms page): Python opens
   * it in the guide viewer, with the way back to this page.
   * @param {string} href A link, as Memory Stages' guide writes it.
   */
  function openTerm(href) {
    send("guide-link", {href: href}, null);
  }

  // A link to an explanation, wherever it is: a setting's name, a term in a text.
  document.addEventListener("click", function (ev) {
    const target = ev.target && ev.target.closest ? ev.target : null;
    const link = target ? target.closest(".ms-link") || target.closest(".omnia-guide-link") : null;
    if (!link || link.disabled) { return; }
    ev.preventDefault();
    const href = link.getAttribute("data-href") || "";
    if (href.indexOf("setting:") === 0) {
      openHelp("setting", href.slice("setting:".length));
    } else if (href) {
      openTerm(href);
    }
  });

  // --- saving ----------------------------------------------------------------------------
  /**
   * What the learner did, as each save sends it. A note type's editor goes with it while it
   * differs from what it opened on, and for good once a save kept it: looked at only, it is as
   * stored, which Python reads from no editor at all; changed back after a save, it must say so.
   * @return {!Object}
   */
  function edit() {
    const opened = {};
    Object.keys(editors).forEach(function (name) {
      const editor = editors[name];
      if (editor.saved || JSON.stringify(editor.state) !== editor.initial) {
        opened[name] = editor.state;
      }
    });
    return {chosen: noteTypes.ordered(), thresholds: readThresholds(), noteTypes: opened};
  }

  // Each threshold's name, for the toast.
  const labels = {};
  P.sections.forEach(function (section) {
    section.rows.forEach(function (row) { labels[row.key] = row.label; });
  });

  /**
   * What the toast says a save changed: the threshold's or the note type's name when it was one
   * of them, else "Saved".
   * @param {!Object} before The edit as it was last kept.
   * @param {!Object} after The edit saved.
   * @return {string}
   */
  function summary(before, after) {
    const names = [];
    Object.keys(after.thresholds).forEach(function (key) {
      if (before.thresholds[key] !== after.thresholds[key]) { names.push(labels[key]); }
    });
    after.chosen.concat(before.chosen).forEach(function (name) {
      const moved = (before.chosen.indexOf(name) < 0) !== (after.chosen.indexOf(name) < 0);
      if (moved && names.indexOf(name) < 0) { names.push(name); }
    });
    Object.keys(after.noteTypes).forEach(function (name) {
      const was = name in before.noteTypes ?
        JSON.stringify(before.noteTypes[name]) : editors[name].initial;
      if (was !== JSON.stringify(after.noteTypes[name]) && names.indexOf(name) < 0) {
        names.push(name);
      }
    });
    return names.length === 1 ?
      t("{setting} — saved", "{setting} — đã lưu", {setting: names[0]}) :
      t("Saved", "Đã lưu");
  }

  const saver = omniaAutoSave({
    read: function () { return JSON.parse(JSON.stringify(edit())); },
    send: function (data, done) {
      send("save", {edit: data}, function (answer) {
        if (answer && answer.saved) {
          Object.keys(data.noteTypes).forEach(function (name) { editors[name].saved = true; });
        }
        done(answer);
      });
    },
    summary: summary,
    status: status,
  });

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key).toLowerCase() === "s") {
      ev.preventDefault();
      saver.flush();
    } else if (ev.key === "Escape" && !help.hidden) {
      help.hidden = true;
    }
  });

  // Drawn anew after an Undo: on the note type that was on screen (P.shown), the first one only
  // when it is no longer in the list.
  const listed = noteTypes.ordered();
  noteTypes.select(listed.indexOf(P.shown) >= 0 ? P.shown : (listed.length ? listed[0] : null));
  // Asked by the settings window before it closes or switches the language: what still waits
  // to be saved is saved, then `then` runs.
  window.omniaFlush = saver.flush;
  // The settings window's Undo put back what a save of this page replaced: drawn anew from what
  // is stored, on the note type on screen.
  window.omniaRestored = function () {
    send("revert", {note_type: noteTypes.selected() || ""}, null);
  };
})();
