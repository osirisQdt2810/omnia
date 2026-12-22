/**
 * @fileoverview Memory Stages' settings page (gui/reviewing/word_mastery/page.py), part 1 of 5.
 *
 * The page is five pieces joined into ONE IIFE, in order (page.SCRIPTS): this one OPENS it and
 * holds the shared widgets and the frame; 02-note-type draws one note type's block; 03-template
 * one card template's panel and its Level 1; 04-level-two its Level 2; 05-saving the settings
 * every note type shares, the explanations and the saving, and CLOSES the IIFE.
 *
 * Drawn from `window.__MS`, what Python baked in (form.MemoryStagesForm.payload): the note
 * types Memory Stages manages and the settings every note type shares, in the learner's units.
 * Each note type is one block, asked for with `note_type` the first time it is shown. Every
 * group of settings is a `Title ›` that folds, its rows indented under it. A setting's name opens
 * its explanation in a panel of the page (`help`); the Terms button and the terms in an
 * explanation open guide pages (`guide-link`).
 *
 * The page reports what the learner DID; whether that changes anything is Python's call.
 */
(function () {
  const P = window.__MS;
  const ui = P.ui;
  const root = document.getElementById("ms-page");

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
   * A setting's name, as a link to its explanation.
   * @param {string} words
   * @param {string} key The setting key.
   * @return {!Element}
   */
  function helpLink(words, key) {
    const link = el("button", "ms-link", words + " ⓘ");  // i18n: keep (a symbol)
    link.type = "button";
    link.setAttribute("data-href", "setting:" + key);
    link.setAttribute("aria-label", words);
    return link;
  }

  /**
   * A control's own words that open a setting's explanation ("Choices from", "and R").
   * @param {string} words
   * @param {string} key The setting key.
   * @param {string} label The setting's name (for a screen reader).
   * @return {!Element}
   */
  function prefixLink(words, key, label) {
    const link = el("button", "ms-link ms-prefix", words);
    link.type = "button";
    link.setAttribute("data-href", "setting:" + key);
    link.setAttribute("aria-label", label);
    return link;
  }

  /**
   * A drop-down of `options` ([{value, label}]) set to `value`; a stored value it lacks is
   * kept as its own entry, so it is never silently replaced.
   */
  function select(options, value, label, onChange) {
    const box = el("select", "ms-select");
    box.setAttribute("aria-label", label);
    const known = options.slice();
    if (value && !known.some(function (o) { return o.value === value; })) {
      known.push({value: value, label: value + ui.stale_suffix});
    }
    known.forEach(function (entry) {
      const option = el("option", null, entry.label);
      option.value = entry.value;
      box.appendChild(option);
    });
    box.value = value || "";
    box.addEventListener("change", function () { onChange(box.value); });
    return box;
  }

  /** A number box in the learner's units, holding the last number typed (clamped). */
  function numberBox(row, onChange) {
    const box = el("input", "ms-number");
    box.type = "number";
    box.min = String(row.min);
    box.max = String(row.max);
    box.step = "1";
    box.value = String(row.value);
    box.setAttribute("aria-label", row.label);
    let held = row.value;
    function read() {
      const value = parseFloat(box.value);
      if (!isNaN(value)) {
        const scale = Math.pow(10, row.decimals);
        held = Math.round(Math.min(row.max, Math.max(row.min, value)) * scale) / scale;
      }
      return held;
    }
    box.addEventListener("input", function () { onChange(read(), false); });
    box.addEventListener("blur", function () {
      box.value = String(read());
      onChange(read(), true);
    });
    return {node: box, read: read};
  }

  /** A tick box saying `words`, its change reported. */
  function tick(checked, words, onChange) {
    const box = el("input", "ms-check");
    box.type = "checkbox";
    box.checked = !!checked;
    box.setAttribute("aria-label", words);
    box.addEventListener("change", function () { onChange(box.checked); });
    return box;
  }

  /** One labelled line: a setting's name, then its control(s). */
  function line(label, controls) {
    const row = el("div", "ms-row");
    row.appendChild(label);
    const box = el("span", "ms-control");
    controls.forEach(function (c) { box.appendChild(c); });
    row.appendChild(box);
    return row;
  }

  // Which groups are folded, by key: kept while the page lives, so a redraw keeps them.
  const folded = {};

  /**
   * A group of settings that folds: its `Title ›` a button, its rows indented under it. With a
   * setting key in `opts.help`, the title carries that setting's ⓘ (`Title ⓘ ›`): the group IS
   * that setting, so no row inside repeats its name.
   * @param {string} key Remembers the group's fold across redraws.
   * @param {string} title
   * @param {{folded: (boolean|undefined), cls: (string|undefined), help: (string|undefined)}=} opts
   * @return {{node: !Element, body: !Element}}
   */
  function group(key, title, opts) {
    const options = opts || {};
    const node = el("section", "ms-group" + (options.cls ? " " + options.cls : ""));
    const head = el("div", "ms-group-head");
    const toggle = el("button", "ms-group-title");
    toggle.type = "button";
    toggle.appendChild(el("span", "ms-group-name", title));
    head.appendChild(toggle);
    if (options.help) {
      const info = el("button", "ms-link ms-group-help", "ⓘ");  // i18n: keep (a symbol)
      info.type = "button";
      info.setAttribute("data-href", "setting:" + options.help);
      info.setAttribute("aria-label", title);
      head.appendChild(info);
    }
    const chevron = el("span", "ms-group-chevron", "›");  // i18n: keep (a symbol)
    chevron.setAttribute("aria-hidden", "true");
    head.appendChild(chevron);
    const body = el("div", "ms-group-body");
    node.appendChild(head);
    node.appendChild(body);
    if (!(key in folded)) { folded[key] = !!options.folded; }
    function draw() {
      toggle.setAttribute("aria-expanded", String(!folded[key]));
      node.classList.toggle("ms-folded", folded[key]);
      body.hidden = folded[key];
    }
    function flip() {
      folded[key] = !folded[key];
      draw();
    }
    toggle.addEventListener("click", flip);
    chevron.addEventListener("click", flip);
    draw();
    return {node: node, body: body};
  }

  /**
   * A segmented control: one choice of two or three, pressed in place.
   * @param {!Array<{value: string, label: string}>} options
   * @param {string} value
   * @param {string} label What the control chooses (for a screen reader).
   * @param {function(string)} onChange
   * @return {!Element}
   */
  function segmented(options, value, label, onChange) {
    const box = el("div", "ms-seg");
    box.setAttribute("role", "group");
    box.setAttribute("aria-label", label);
    const buttons = options.map(function (option) {
      const btn = el("button", "ms-seg-btn", option.label);
      btn.type = "button";
      btn.setAttribute("data-value", option.value);
      btn.addEventListener("click", function () {
        if (btn.getAttribute("aria-pressed") === "true") { return; }
        press(option.value);
        onChange(option.value);
      });
      box.appendChild(btn);
      return btn;
    });
    function press(chosen) {
      buttons.forEach(function (btn) {
        btn.setAttribute("aria-pressed", String(btn.getAttribute("data-value") === chosen));
      });
    }
    press(value);
    return box;
  }

  // --- the page's frame ------------------------------------------------------------------
  const head = el("header", "ms-head");
  const titles = el("div", "ms-titles");
  titles.appendChild(el("h1", "ms-title", ui.heading));
  titles.appendChild(el("p", "ms-intro", ui.intro));
  // How a save went, in a window of its own; in the settings window its toast and callout say it.
  const status = el("p", "ms-status");
  status.setAttribute("role", "status");
  // What the page drawn anew has to say (a copy to the note type now on screen).
  status.textContent = P.notice || "";
  status.hidden = !P.notice;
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
  const editorArea = el("div", "ms-editor-area");
  types.appendChild(editorArea);
  root.appendChild(types);

  // --- the note types --------------------------------------------------------------------
  // Each note type opened so far: its block (built once, kept while the page lives).
  const editors = {};
  // The unlock settings every note type shares (hold back, unlocked first): drawn once, and
  // moved into the Unlocking group of the block on screen.
  const sharedUnlock = el("div", "ms-shared-rows");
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
   * Show `name`'s block (asking Python for it the first time), or say none is selected.
   * @param {?string} name
   */
  function showEditor(name) {
    editorArea.textContent = "";
    if (!name) {
      editorArea.appendChild(el("p", "ms-empty", ui.no_note_type));
      return;
    }
    if (editors[name]) {
      attach(editors[name]);
      return;
    }
    send("note_type", {name: name}, function (data) {
      if (!data || !data.templates || editors[name]) { return; }
      editors[name] = buildEditor(data);
      if (noteTypes.selected() === name) {
        editorArea.textContent = "";
        attach(editors[name]);
      }
    });
  }

  /**
   * Put a note type's block on screen; its selected tab is scrolled into view only then (a
   * block not yet on the page has no layout to scroll or measure).
   * @param {!Object} editor
   */
  function attach(editor) {
    editor.globalSlot.appendChild(sharedUnlock);
    editorArea.appendChild(editor.node);
    editor.shown();
  }

  // Each tab and its panel name each other by id; the count keeps every id on the page unique.
  let tabIds = 0;

  // The card template on screen, per note type, and the level each template shows: kept across
  // redraws and handed back after an Undo or a language switch draws the page anew.
  const chosenTabs = Object.assign({}, P.tabs || {});
  const chosenLevels = {};
