/**
 * @fileoverview Memory Stages' settings page (gui/word_mastery/page.py).
 *
 * Drawn from `window.__MS`, what Python baked in (form.MemoryStagesForm.payload): the note
 * types Memory Stages manages, each one's card templates with their roles, the question formats
 * they can show and its answer overlay (asked for with `note_type` the first time it is shown),
 * and the thresholds, in the learner's units. A note type's setup check is asked for as it is
 * changed (`checks`). A setting's name opens its explanation in a panel of the page (`help`),
 * whose terms link on to the glossary.
 *
 * Its values change together — a note type's roles and its overlay are one setup, and Save checks
 * it — so it keeps a Save bar: Save sends what the learner did (`save`); Python checks it, asks
 * first when a note type added or changed here looks wrong ("Save anyway" / "Go back"), writes
 * it and draws the page anew. Revert draws it anew from what is stored.
 *
 * The page reports what the learner DID; whether that changes anything is Python's call.
 */
(function () {
  const P = window.__MS;
  const ui = P.ui;
  const root = document.getElementById("ms-page");
  const collection = P.noteTypes.collection;
  const missing = new Set(P.noteTypes.missing);
  const roleDefault = {};
  P.roles.forEach(function (role) { roleDefault[role.key] = role.overlay; });

  /**
   * Post an op to Python. Anki defines `pycmd` only once its channel connects, after this
   * script has run: a send made before is retried shortly, for a bounded time.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)} cb
   * @param {number=} tries
   */
  function send(op, data, cb, tries) {
    if (typeof pycmd !== "function") {
      if ((tries || 0) < 200) {
        window.setTimeout(function () { send(op, data, cb, (tries || 0) + 1); }, 50);
      }
      return;
    }
    pycmd("omnia:" + JSON.stringify({plugin: "word_mastery", op: op, data: data}), cb);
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
   * @param {string} href `setting:<key>` or `term:<id>`.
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
  head.appendChild(titles);
  const glossaryButton = el("button", "ms-btn", ui.glossary_button);
  glossaryButton.type = "button";
  glossaryButton.addEventListener("click", function () { openHelp("glossary", ""); });
  head.appendChild(glossaryButton);
  root.appendChild(head);

  const types = el("section", "ms-types");
  const listCard = el("div", "ms-card ms-list-card");
  listCard.appendChild(el("h2", "ms-card-title", ui.note_types));
  const list = el("div", "ms-list");
  list.setAttribute("role", "listbox");
  list.setAttribute("aria-label", ui.note_types);
  listCard.appendChild(list);
  const empty = el("p", "ms-empty", ui.note_types_empty);
  listCard.appendChild(empty);
  const adder = el("div", "ms-add");
  const addInput = el("input", "ms-add-input");
  addInput.type = "text";
  addInput.placeholder = ui.note_types_search;
  addInput.setAttribute("aria-label", ui.note_types_search);
  addInput.setAttribute("list", "ms-addable");
  const addable = el("datalist");
  addable.id = "ms-addable";
  const addButton = el("button", "ms-btn", ui.note_types_add);
  addButton.type = "button";
  adder.appendChild(addInput);
  adder.appendChild(addable);
  adder.appendChild(addButton);
  listCard.appendChild(adder);
  listCard.appendChild(el("p", "ms-hint", ui.note_types_hint));
  // What a note type marked "not in this collection" is, said once under the list.
  const missingHint = el("p", "ms-hint", ui.note_types_missing_tip);
  listCard.appendChild(missingHint);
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

  const confirmBox = el("div", "ms-confirm");
  confirmBox.setAttribute("role", "alertdialog");
  confirmBox.hidden = true;
  const bar = el("footer", "ms-bar");
  const status = el("span", "ms-status");
  status.setAttribute("role", "status");
  const revert = el("button", "ms-btn", t("Revert", "Hoàn lại"));
  revert.type = "button";
  const save = el("button", "ms-btn ms-btn-primary", t("Save", "Lưu"));
  save.type = "button";
  bar.appendChild(status);
  bar.appendChild(revert);
  bar.appendChild(save);
  root.appendChild(confirmBox);
  root.appendChild(bar);

  // --- the note types --------------------------------------------------------------------
  let chosen = P.noteTypes.chosen.slice();
  const initialChosen = JSON.stringify(ordered());
  let selected = chosen.length ? ordered()[0] : null;
  // Each note type opened so far: its editor (built once, kept while the page lives).
  const editors = {};

  /** @return {!Array<string>} The chosen note types: the collection's in its order, then the rest. */
  function ordered() {
    const present = collection.filter(function (name) { return chosen.indexOf(name) >= 0; });
    return present.concat(chosen.filter(function (name) { return collection.indexOf(name) < 0; }));
  }

  /** @return {!Array<string>} The collection's note types not chosen yet. */
  function offered() {
    return collection.filter(function (name) { return chosen.indexOf(name) < 0; });
  }

  function drawList() {
    list.textContent = "";
    ordered().forEach(function (name) {
      const item = el("div", "ms-item");
      item.setAttribute("aria-selected", String(name === selected));
      const pick = el("button", "ms-item-name",
        missing.has(name) ? name + ui.missing_suffix : name);
      pick.type = "button";
      pick.setAttribute("role", "option");
      if (missing.has(name)) {
        item.setAttribute("data-state", "missing");
      }
      pick.addEventListener("click", function () { select(name); });
      const drop = el("button", "ms-item-remove", "×");  // i18n: keep (a symbol)
      drop.type = "button";
      drop.setAttribute("aria-label", ui.note_types_remove);
      drop.addEventListener("click", function () { removeType(name); });
      item.appendChild(pick);
      item.appendChild(drop);
      list.appendChild(item);
    });
    empty.hidden = chosen.length > 0;
    missingHint.hidden = !chosen.some(function (name) { return missing.has(name); });
    addable.textContent = "";
    offered().forEach(function (name) {
      const option = el("option");
      option.value = name;
      addable.appendChild(option);
    });
  }

  /**
   * The note type `text` names among those offered: an exact name (any case), else the one
   * name that contains it.
   * @param {string} text
   * @return {?string}
   */
  function resolve(text) {
    const needle = text.trim().toLowerCase();
    if (!needle) { return null; }
    const matches = offered().filter(function (name) {
      return name.toLowerCase().indexOf(needle) >= 0;
    });
    const exact = matches.filter(function (name) { return name.toLowerCase() === needle; });
    if (exact.length) { return exact[0]; }
    return matches.length === 1 ? matches[0] : null;
  }

  function addType() {
    const name = resolve(addInput.value);
    if (!name) { return; }
    chosen.push(name);
    addInput.value = "";
    select(name);
    changed();
  }

  function removeType(name) {
    const at = ordered().indexOf(name);
    chosen = chosen.filter(function (each) { return each !== name; });
    if (selected === name) {
      const next = ordered();
      select(next.length ? next[Math.min(at, next.length - 1)] : null);
    } else {
      drawList();
    }
    changed();
  }

  addButton.addEventListener("click", addType);
  addInput.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter") {
      ev.preventDefault();
      addType();
    }
  });

  /**
   * Show `name`'s editor (asking Python for it the first time), or say none is selected.
   * @param {?string} name
   */
  function select(name) {
    selected = name;
    drawList();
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
      if (selected === name) {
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
    formats.appendChild(helpLink(ui.formats_label, "term:supported_formats"));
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
      drawChecks: drawChecks, timer: null};
    function edited() {
      changed();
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
        box.addEventListener("change", changed);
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
        box.addEventListener("input", changed);
        readers[row.key] = function () {
          const value = parseFloat(box.value);
          if (isNaN(value)) { return null; }
          const scale = Math.pow(10, row.decimals);
          return Math.round(Math.min(row.max, Math.max(row.min, value)) * scale) / scale;
        };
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
  const initialThresholds = JSON.stringify(readThresholds());

  // --- the explanations ------------------------------------------------------------------
  const help = el("aside", "ms-help");
  help.hidden = true;
  help.setAttribute("aria-label", ui.help_window);
  const helpBar = el("div", "ms-help-bar");
  const helpBack = el("button", "ms-btn", "← " + ui.back);  // i18n: keep (an arrow)
  helpBack.type = "button";
  const helpGlossary = el("button", "ms-btn", ui.glossary_button);
  helpGlossary.type = "button";
  const helpClose = el("button", "ms-btn ms-help-close", "×");  // i18n: keep (a symbol)
  helpClose.type = "button";
  helpClose.setAttribute("aria-label", t("Close", "Đóng"));
  helpBar.appendChild(helpBack);
  helpBar.appendChild(helpGlossary);
  helpBar.appendChild(helpClose);
  const helpBody = el("div", "ms-md ms-help-body");
  help.appendChild(helpBar);
  help.appendChild(helpBody);
  root.appendChild(help);
  const history = [];

  /**
   * Show an explanation in the panel: a setting's, a term's, or the glossary.
   * @param {string} kind `setting`, `term` or `glossary`.
   * @param {string} target The setting key or term id.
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
  helpGlossary.addEventListener("click", function () { openHelp("glossary", ""); });
  helpClose.addEventListener("click", function () { help.hidden = true; });

  // A link to an explanation, wherever it is: a setting's name, a term in a text.
  document.addEventListener("click", function (ev) {
    const target = ev.target && ev.target.closest ? ev.target : null;
    const link = target ? target.closest(".ms-link") || target.closest(".omnia-guide-link") : null;
    if (!link || link.disabled) { return; }
    ev.preventDefault();
    const href = link.getAttribute("data-href") || "";
    const at = href.indexOf(":");
    const kind = href.slice(0, at);
    if (kind === "setting" || kind === "term") {
      openHelp(kind, href.slice(at + 1));
    }
  });

  // --- saving ----------------------------------------------------------------------------
  /** @return {!Object} What the learner did, as Save sends it. */
  function edit() {
    const noteTypes = {};
    Object.keys(editors).forEach(function (name) { noteTypes[name] = editors[name].state; });
    return {chosen: ordered(), thresholds: readThresholds(), noteTypes: noteTypes};
  }

  /** @return {boolean} Whether anything differs from what the page opened on. */
  function isDirty() {
    if (JSON.stringify(ordered()) !== initialChosen) { return true; }
    if (JSON.stringify(readThresholds()) !== initialThresholds) { return true; }
    return Object.keys(editors).some(function (name) {
      return JSON.stringify(editors[name].state) !== editors[name].initial;
    });
  }

  function changed() {
    const dirty = isDirty();
    root.setAttribute("data-dirty", String(dirty));
    status.textContent = dirty ? t("Unsaved changes", "Có thay đổi chưa lưu") : "";
    status.className = "ms-status";
    save.disabled = !dirty;
    revert.disabled = !dirty;
  }

  /** @param {boolean} force Save even though the check found something. */
  function doSave(force) {
    save.disabled = true;
    send("save", {edit: edit(), force: force}, function (res) {
      if (res && res.confirm) {
        ask(res.confirm);
      } else if (res && res.error) {
        status.textContent = res.error;
        status.className = "ms-status ms-status-error";
      } else if (res && res.saved) {
        status.textContent = t("Saved", "Đã lưu");
      }
      save.disabled = !isDirty();
    });
  }

  /**
   * Ask before saving a setup that looks wrong.
   * @param {!Object} confirm What Python found: title, intro, lines, othersTitle, others, and
   *     the words of the two buttons.
   */
  function ask(confirm) {
    confirmBox.textContent = "";
    confirmBox.appendChild(el("h3", "ms-confirm-title", confirm.title));
    confirmBox.appendChild(el("p", null, confirm.intro));
    const lines = el("ul", "ms-checks");
    confirm.lines.forEach(function (line) { lines.appendChild(el("li", "ms-warn", line)); });
    confirmBox.appendChild(lines);
    if (confirm.others && confirm.others.length) {
      confirmBox.appendChild(el("p", "ms-hint", confirm.othersTitle));
      const others = el("ul", "ms-checks");
      confirm.others.forEach(function (line) { others.appendChild(el("li", null, line)); });
      confirmBox.appendChild(others);
    }
    const row = el("div", "ms-confirm-actions");
    const back = el("button", "ms-btn ms-btn-primary", confirm.goBack);
    back.type = "button";
    back.addEventListener("click", function () { confirmBox.hidden = true; });
    const anyway = el("button", "ms-btn", confirm.saveAnyway);
    anyway.type = "button";
    anyway.addEventListener("click", function () {
      confirmBox.hidden = true;
      doSave(true);
    });
    row.appendChild(anyway);
    row.appendChild(back);
    confirmBox.appendChild(row);
    confirmBox.hidden = false;
    back.focus();
  }

  save.addEventListener("click", function () { doSave(false); });
  revert.addEventListener("click", function () { send("revert", {}, null); });
  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key).toLowerCase() === "s") {
      ev.preventDefault();
      if (isDirty()) { doSave(false); }
    } else if (ev.key === "Escape" && !help.hidden) {
      help.hidden = true;
    }
  });

  drawList();
  select(selected);
  changed();
})();
