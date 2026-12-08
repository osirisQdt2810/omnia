/**
 * @fileoverview Smart Notes config page — part 1 of 6 of the page IIFE.
 * This fragment OPENS the IIFE; load order matters (01-bridge, 02-catalog, 03-render,
 * 04-modal, 05-handlers, 06-init are concatenated with "\n" by gui/intelligence/smart_notes/document.py). It
 * declares the shared element handles, the baked catalog, and the bridge/select helpers used
 * by the later parts.
 */

(function () {
  const noteTypeSel = document.getElementById("sn-note-type");
  const baseSel = document.getElementById("sn-base-field");
  const tbody = document.getElementById("sn-rows");
  const emptyEl = document.getElementById("sn-empty");
  const msgEl = document.getElementById("sn-msg");
  // The row ▶ Preview result: its own full-width footer row under the toolbar (see page.css).
  const previewEl = document.getElementById("sn-preview");
  const autoBtn = document.getElementById("sn-auto");
  const improveAllBtn = document.getElementById("sn-improve-all");
  const saveBtn = document.getElementById("sn-save");
  const sortBtn = document.getElementById("sn-sort-field");

  // Field-name sort direction for the table: 0 none, 1 ascending, -1 descending.
  let sortDir = 0;

  // Per-column memory for the header "toggle all" (Generate / Lock / Overwrite): the set of
  // field names that were ACTIVE (enabled / unlocked / overwrite-on) at the last turn-off, so
  // re-activating restores THAT selection instead of blindly activating every field. Reset on
  // every renderRows (a new note type). Keyed by column → {fieldNameLower: true}.
  let toggleMemory = {};

  // Decks picker handles (a note-type-level scope: which decks this config applies to). The
  // button opens a modal with a search box + a multi-column grid of deck checkboxes.
  const decksBtn = document.getElementById("sn-decks-btn");
  const decksModal = document.getElementById("sn-decks-modal");
  const decksClose = document.getElementById("sn-decks-close");
  const decksDone = document.getElementById("sn-decks-done");
  const decksSearch = document.getElementById("sn-decks-search");
  const decksAll = document.getElementById("sn-decks-all");
  const decksList = document.getElementById("sn-decks-list");
  const decksEmpty = document.getElementById("sn-decks-empty");

  // The full deck list ([{id, name}, ...]) + the selected subset (deck ids), seeded from the
  // load response and read back into the save/auto/improve/preview payloads.
  let allDecks = [];
  let selectedDecks = [];
  // deckAllMode true = apply to ALL decks (persisted as []); false = only `selectedDecks`.
  let deckAllMode = true;
  // The deck hierarchy built from the "::" paths + which nodes are expanded (subdecks are
  // hidden by default so a big, deeply-nested tree stays scannable).
  let deckTree = null;
  const deckExpanded = {};

  // Options modal handles + the global Smart Notes flags (apply to every note type).
  const optionsBtn = document.getElementById("sn-options");
  const optionsModal = document.getElementById("sn-options-modal");
  const optionsClose = document.getElementById("sn-options-close");
  const optionsDone = document.getElementById("sn-options-done");
  const optGenReview = document.getElementById("sn-opt-gen-review");
  const optRefreshEdit = document.getElementById("sn-opt-refresh-edit");
  const optBatchBackground = document.getElementById("sn-opt-batch-background");
  const optOverwriteScope = document.getElementById("sn-opt-overwrite-scope");
  const optRegenBatch = document.getElementById("sn-opt-regen-batch");
  const optAllowEmpty = document.getElementById("sn-opt-allow-empty");
  const optRegenClippers = document.getElementById("sn-opt-regen-clippers");
  const optDiscardUnfilled = document.getElementById("sn-opt-discard-unfilled");
  const optGenStatusField = document.getElementById("sn-opt-gen-status-field");
  // Advanced tab: how many fields/notes generate at once (bounded 1..16 on both sides).
  const optConcurrency = document.getElementById("sn-opt-concurrency");
  // Advanced tab: how many notes share ONE request for the same field (1 = off, bounded 1..20).
  const optBatchNotes = document.getElementById("sn-opt-batch-notes");
  // Integrations tab: the per-integration auto-generate toggle + its "Detected N cards" line.
  const integrationsList = document.getElementById("sn-integrations-list");

  // Full-screen image lightbox: a generated image is never rendered inline (it can be huge and
  // overflow the dialog) — the result shows a line + a Preview button that opens this borderless
  // overlay over the whole UI.
  const lightbox = document.getElementById("sn-lightbox");
  const lightboxImg = document.getElementById("sn-lightbox-img");

  // Prompt-editor popup handles.
  const modal = document.getElementById("sn-modal");
  const modalTitle = document.getElementById("sn-modal-title");
  const modalPrompt = document.getElementById("sn-modal-prompt");
  const modalFields = document.getElementById("sn-modal-fields");
  const modalWarn = document.getElementById("sn-modal-warn");
  const modalMsg = document.getElementById("sn-modal-msg");
  const modalResult = document.getElementById("sn-modal-result");
  const modalImprove = document.getElementById("sn-modal-improve");
  const modalPreview = document.getElementById("sn-modal-preview");
  const modalSave = document.getElementById("sn-modal-save");
  const modalCancel = document.getElementById("sn-modal-cancel");
  const modalClose = document.getElementById("sn-modal-close");

  // Provider / model / voice catalog baked into the page (see core/intelligence/providers/hub/views/catalog.py).
  const CATALOG = window.__SN_CATALOG || {};

  // Display labels for the Type dropdown ("tts" reads as "sound" in the UI; the stored value
  // stays "tts" so the config model / engine are unchanged).
  const TYPE_LABELS = {
    text: t("text", "văn bản"),
    image: t("image", "hình ảnh"),
    tts: t("sound", "âm thanh"),
  };

  /**
   * Post an Omnia envelope to Python via the WebDialog bridge (`omniaSend`, gui/shell/kit/web/bridge.js,
   * which waits for the bridge rather than throwing on a send made while the page loads).
   * @param {string} op The op name.
   * @param {!Object} data The op payload.
   * @param {?function(*)} cb Callback resolved with the handler's return value.
   */
  function send(op, data, cb) {
    omniaSend("smart_notes", op, data, cb);
  }

  // The shared model picker asks one of the learner's endpoints for its models through this
  // (gui/shell/kit/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("endpoint_models", request, null);
  };

  /**
   * Set the footer status message line. A new message also clears the row ▶ Preview result
   * under the toolbar: the footer reports one thing at a time.
   * @param {string} text HTML message to show (empty clears it).
   * @param {boolean} isErr Whether to render it as an error.
   */
  function setMsg(text, isErr) {
    msgEl.className = "sn-msg" + (isErr ? " sn-err" : "");
    msgEl.innerHTML = text || "";
    previewEl.hidden = true;
    previewEl.textContent = "";
  }

  /**
   * Find the table row for a field name (defensive iteration; no selector escaping needed).
   * @param {string} field The field name.
   * @return {?HTMLTableRowElement}
   */
  function rowByField(field) {
    let found = null;
    Array.prototype.forEach.call(tbody.querySelectorAll("tr"), function (tr) {
      if (tr.dataset.field === field) {
        found = tr;
      }
    });
    return found;
  }

  /**
   * Build an <option> element.
   * @param {string} value The option value.
   * @param {string} label The option label.
   * @param {boolean} selected Whether the option starts selected.
   * @return {!HTMLOptionElement}
   */
  function opt(value, label, selected) {
    const o = document.createElement("option");
    o.value = value;
    o.textContent = label;
    if (selected) {
      o.selected = true;
    }
    return o;
  }

  /**
   * Replace a <select>'s options with `values`, selecting `current`.
   * @param {!HTMLSelectElement} select The select to fill.
   * @param {!Array<string>} values The option values/labels.
   * @param {string} current The value to mark selected.
   */
  function fill(select, values, current) {
    select.innerHTML = "";
    values.forEach(function (v) {
      select.appendChild(opt(v, v, v === current));
    });
  }

  /**
   * Build a checkbox input.
   * @param {string} cls Extra class name.
   * @param {boolean} checked Initial checked state.
   * @return {!HTMLInputElement}
   */
  function makeCheckbox(cls, checked) {
    const c = document.createElement("input");
    c.type = "checkbox";
    c.className = "sn-check " + cls;
    c.checked = !!checked;
    return c;
  }

  /**
   * Build an on/off toggle switch (a checkbox styled as a sliding pill).
   * @param {string} cls Extra class name.
   * @param {boolean} checked Initial checked state.
   * @return {!HTMLInputElement}
   */
  function makeToggle(cls, checked) {
    const c = document.createElement("input");
    c.type = "checkbox";
    c.className = "sn-toggle " + cls;
    c.checked = !!checked;
    return c;
  }

  /**
   * Build a <select> from values; an empty value renders as "(inherit)".
   * @param {string} cls The select's class name.
   * @param {!Array<string>} values The option values.
   * @param {string} current The value to mark selected.
   * @return {!HTMLSelectElement}
   */
  function makeSelect(cls, values, current) {
    const s = document.createElement("select");
    s.className = cls;
    values.forEach(function (v) {
      s.appendChild(opt(v, v === "" ? t("(inherit)", "(kế thừa)") : v, v === current));
    });
    return s;
  }

  /**
   * Build an empty table cell.
   * @param {string=} cls Optional class name.
   * @return {!HTMLTableCellElement}
   */
  function cell(cls) {
    const td = document.createElement("td");
    if (cls) {
      td.className = cls;
    }
    return td;
  }
