/**
 * @fileoverview The page under Phrase Check's settings form: "Try a sentence" and the rules on
 * note types (gui/intelligence/phrase_check/page.py).
 *
 * Drawn from one payload (`window.__PC`: the rules, the note types, the model) and pushed again
 * when the pane is shown (`window.phraseCheckPage.update`). A check is started by the `check`
 * op, which answers at once; the answer is pushed when the model replies
 * (`window.phraseCheckPage.checked(token, answer)`), and only the newest run's is drawn.
 */
(function () {
  "use strict";

  /**
   * Send one of this page's ops to Python.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("phrase_check", op, data || {}, cb);
  }

  /**
   * A new element with a class and text.
   * @param {string} tag
   * @param {string=} cls
   * @param {string=} text
   * @return {!HTMLElement}
   */
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) node.className = cls;
    if (text) node.textContent = text;
    return node;
  }

  /**
   * Say something in a message line.
   * @param {!Element} line
   * @param {string} text What to say ("" clears it).
   * @param {boolean=} error Whether it is a failure.
   * @param {boolean=} busy Whether a spinner leads it.
   */
  function say(line, text, error, busy) {
    line.className = "sn-msg" + (error ? " sn-err" : "");
    line.textContent = "";
    if (busy) line.appendChild(el("span", "sn-spin"));
    line.appendChild(el("span", "", text || ""));
  }

  let payload = window.__PC || {};

  // --- Try a sentence ------------------------------------------------------------------

  const input = document.getElementById("pc-input");
  const runBtn = document.getElementById("pc-run");
  const modelEl = document.getElementById("pc-model");
  const msg = document.getElementById("pc-msg");
  const out = document.getElementById("pc-out");
  // The run whose answer is awaited: an answer to an older one is dropped.
  let waiting = 0;

  function showModel(label) {
    modelEl.textContent = label || t("Omnia’s default", "Mặc định của Omnia");
  }

  function run() {
    if (waiting) return;
    out.textContent = "";
    out.className = "pc-out";
    // Set before the op is sent: a remembered answer can be pushed before the op's own reply.
    const token = Date.now();
    waiting = token;
    runBtn.disabled = true;
    say(msg, t("Checking…", "Đang kiểm tra…"), false, true);
    send("check", {text: input.value, token: token}, function (res) {
      if (!res || res.error) {
        waiting = 0;
        runBtn.disabled = false;
        say(msg, (res && res.error) || "", true);
        return;
      }
      showModel(res.model);
    });
  }

  /**
   * One fix, as the clippers' Correction panel draws it: before → after, its kind, and its
   * reason behind Why?.
   * @param {!Object} fix {before, after, why, kind, is_deletion}
   * @return {!HTMLElement}
   */
  function fixCard(fix) {
    const card = el("div", "pc-fix");
    const change = el("div", "pc-change");
    change.appendChild(el("span", "pc-before", fix.before));
    change.appendChild(el("span", "pc-arrow", "→"));
    change.appendChild(fix.is_deletion
      ? el("span", "pc-gone", t("removed", "bỏ đi"))
      : el("span", "pc-after", fix.after));
    if (fix.kind) change.appendChild(el("span", "pc-kind", fix.kind));
    card.appendChild(change);
    if (fix.why) {
      const why = el("div", "pc-why", fix.why);
      why.hidden = true;
      const btn = el("button", "pc-why-btn", t("Why?", "Vì sao?"));
      btn.type = "button";
      btn.setAttribute("aria-expanded", "false");
      btn.addEventListener("click", function () {
        why.hidden = !why.hidden;
        btn.setAttribute("aria-expanded", why.hidden ? "false" : "true");
      });
      card.appendChild(btn);
      card.appendChild(why);
    }
    return card;
  }

  /**
   * Draw a correction: its fixes (the first `shown`, the rest behind a button), then the
   * rewrite with the changed words marked.
   * @param {!Object} result The clippers' payload (wording/payload.py).
   */
  function drawResult(result) {
    out.textContent = "";
    const fixes = result.fixes || [];
    if (result.already_good) {
      out.appendChild(el("div", "pc-good",
        t("Nothing to fix — this reads well.", "Không có gì để sửa — câu này ổn.")));
    }
    const shown = Math.max(1, result.shown || fixes.length || 1);
    fixes.slice(0, shown).forEach(function (fix) { out.appendChild(fixCard(fix)); });
    if (fixes.length > shown) {
      const more = el("button", "sn-btn pc-more",
        t("Show {count} more", "Xem thêm {count}", {count: fixes.length - shown}));
      more.type = "button";
      more.addEventListener("click", function () {
        fixes.slice(shown).forEach(function (fix) { out.insertBefore(fixCard(fix), more); });
        more.remove();
      });
      out.appendChild(more);
    }
    if (!result.already_good) {
      const final = el("div", "pc-final");
      final.appendChild(el("div", "pc-final-label", result.translated
        ? t("Translated", "Đã dịch")
        : t("Corrected", "Đã sửa")));
      const sentence = el("div", "pc-corrected");
      (result.highlight || [[result.rewritten || "", false]]).forEach(function (part) {
        sentence.appendChild(part[1] ? el("mark", "pc-new", part[0])
          : document.createTextNode(part[0]));
      });
      final.appendChild(sentence);
      out.appendChild(final);
    }
  }

  runBtn.addEventListener("click", run);
  input.addEventListener("keydown", function (event) {
    if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) run();
  });
  input.addEventListener("focus", function () {
    send("model", {}, function (res) { if (res) showModel(res.model); });
  });

  // --- Rules on note types -------------------------------------------------------------

  const list = document.getElementById("pc-rule-list");
  const empty = document.getElementById("pc-rule-empty");
  const editor = document.getElementById("pc-editor");
  const addRow = document.getElementById("pc-add-row");
  const noteTypeSel = document.getElementById("pc-note-type");
  const sourceSel = document.getElementById("pc-source");
  const destSel = document.getElementById("pc-dest");
  const writeBox = document.getElementById("pc-write");
  const whenBox = document.getElementById("pc-when");
  const ruleMsg = document.getElementById("pc-rule-msg");
  // The rule being edited: its index in the stored list, or null for a new one.
  let editing = null;

  /**
   * Fill a select with names, choosing `value` (kept as "(saved)" when not offered).
   * @param {!HTMLSelectElement} select
   * @param {!Array<string>} names
   * @param {string} value
   */
  function fill(select, names, value) {
    select.textContent = "";
    const offered = names.slice();
    if (value && offered.indexOf(value) < 0) offered.push(value);
    offered.forEach(function (name) {
      const option = el("option", "", names.indexOf(name) < 0
        ? t("{value} (saved)", "{value} (đã lưu)", {value: name}) : name);
      option.value = name;
      option.selected = name === value;
      select.appendChild(option);
    });
  }

  /**
   * Radio choices into a group.
   * @param {!Element} box
   * @param {string} name
   * @param {!Array<!Object>} choices [{value, label}]
   * @param {string} value
   */
  function radios(box, name, choices, value) {
    box.textContent = "";
    choices.forEach(function (choice, index) {
      const label = el("label", "pc-choice");
      const radio = el("input");
      radio.type = "radio";
      radio.name = name;
      radio.value = choice.value;
      radio.checked = value ? choice.value === value : index === 0;
      label.appendChild(radio);
      label.appendChild(el("span", "", choice.label));
      box.appendChild(label);
    });
  }

  /**
   * The value of a group's chosen radio ("" when none is).
   * @param {!Element} box
   * @return {string}
   */
  function picked(box) {
    const on = Array.prototype.filter.call(box.querySelectorAll("input"), function (radio) {
      return radio.checked;
    })[0];
    return on ? on.value : "";
  }

  /**
   * Put a note type's fields in the two pickers, keeping what they hold where it can.
   * @param {string} source
   * @param {string} dest
   */
  function loadFields(source, dest) {
    send("fields", {note_type: noteTypeSel.value}, function (res) {
      const fields = (res && res.fields) || [];
      fill(sourceSel, fields, source || fields[0] || "");
      fill(destSel, fields, dest || fields[1] || fields[0] || "");
    });
  }

  /**
   * Open the editor on a rule (null: a new one).
   * @param {?Object} rule
   */
  function edit(rule) {
    editing = rule ? rule.index : null;
    const types = payload.noteTypes || [];
    fill(noteTypeSel, types, rule ? rule.note_type : types[0] || "");
    radios(writeBox, "pc-write", payload.writes || [], rule ? rule.write : "");
    radios(whenBox, "pc-when", payload.whenFilled || [], rule ? rule.when_filled : "");
    loadFields(rule ? rule.source_field : "", rule ? rule.dest_field : "");
    say(ruleMsg, "");
    editor.hidden = false;
    addRow.hidden = true;
    noteTypeSel.focus();
  }

  function closeEditor() {
    editor.hidden = true;
    addRow.hidden = false;
    editing = null;
  }

  function drawRules() {
    list.textContent = "";
    const rules = payload.rules || [];
    empty.hidden = rules.length > 0;
    rules.forEach(function (rule) {
      const row = el("li", "pc-rule");
      const text = el("div", "pc-rule-text");
      text.appendChild(el("div", "pc-rule-name", t(
        "{note_type} · {source} → {dest}", "{note_type} · {source} → {dest}",
        {note_type: rule.note_type, source: rule.source_field, dest: rule.dest_field})));
      text.appendChild(el("div", "pc-rule-how", t(
        "{write} · when it has content: {when}", "{write} · khi đã có nội dung: {when}",
        {write: rule.writeLabel, when: rule.whenLabel})));
      if (rule.problem) text.appendChild(el("div", "pc-rule-problem", rule.problem));
      row.appendChild(text);
      const editBtn = el("button", "sn-btn", t("Edit", "Sửa"));
      editBtn.type = "button";
      editBtn.addEventListener("click", function () { edit(rule); });
      const deleteBtn = el("button", "sn-btn", t("Delete", "Xóa"));
      deleteBtn.type = "button";
      deleteBtn.addEventListener("click", function () {
        send("delete_rule", {index: rule.index}, saved);
      });
      row.appendChild(editBtn);
      row.appendChild(deleteBtn);
      list.appendChild(row);
    });
  }

  /**
   * A save or a delete came back: redraw, and have the window say so (with its Undo).
   * @param {?Object} res {saved, payload} or {error}
   */
  function saved(res) {
    if (!res || res.error) {
      say(ruleMsg, (res && res.error) || "", true);
      return;
    }
    payload = Object.assign({}, payload, res.payload);
    closeEditor();
    drawRules();
    if (window.omniaHost) window.omniaHost.saved(t("Rules saved", "Đã lưu quy tắc"), "");
  }

  document.getElementById("pc-add").addEventListener("click", function () { edit(null); });
  document.getElementById("pc-cancel").addEventListener("click", closeEditor);
  noteTypeSel.addEventListener("change", function () { loadFields("", ""); });
  document.getElementById("pc-save").addEventListener("click", function () {
    send("save_rule", {
      index: editing,
      note_type: noteTypeSel.value,
      source_field: sourceSel.value,
      dest_field: destSel.value,
      write: picked(writeBox),
      when_filled: picked(whenBox),
    }, saved);
  });

  window.phraseCheckPage = {
    /**
     * The answer to a check: drawn when it answers the newest run.
     * @param {*} token The run it answers.
     * @param {!Object} answer {result} or {error}
     */
    checked: function (token, answer) {
      if (token !== waiting) return;
      waiting = 0;
      runBtn.disabled = false;
      if (answer.error) {
        say(msg, answer.error, true);
        return;
      }
      say(msg, "");
      drawResult(answer.result || {});
    },
    /**
     * The page's payload anew (the pane was shown again).
     * @param {!Object} fresh
     */
    update: function (fresh) {
      payload = fresh || {};
      showModel(payload.model);
      if (editor.hidden) drawRules();
    },
  };

  // The window's Undo took back a rules save: read the list again.
  window.omniaRestored = function () {
    send("rules", {}, function (res) {
      if (res) {
        payload = Object.assign({}, payload, res);
        closeEditor();
        drawRules();
      }
    });
  };

  showModel(payload.model);
  drawRules();
})();
