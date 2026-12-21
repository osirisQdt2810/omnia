/**
 * @fileoverview Grading Status' Grading order page (gui/grading/settings/grading_status/page.py).
 *
 * Drawn from one payload (`window.__GO`: the rows in the order the grade is decided, the
 * warnings, the note types with their card templates) and asked again for another scope
 * (`order`): every note type, one note type, or one of its card templates, picked in the kit's
 * choice menu (`OmniaChoiceMenu`, before this script). A scope without an order of its own says
 * whose it uses, with a button that gives it its own. A row is moved by
 * dragging it, or with its ↑/↓ buttons; every move is saved at once (`order_set`, the whole
 * order), and the settings window says so in its toast, with Undo (`window.omniaHost`). A rule
 * moved before a grader is allowed: the warning says what it costs.
 *
 * A scope with an order of its own can be copied to another note type or card type ("Copy this
 * order to", `order_copy`); one that has its own already is replaced only after "Replace?".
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
    omniaSend("grading_status", op, data || {}, cb);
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

  let state = window.__GO || {rows: [], warnings: [], noteTypes: [], noteType: "", template: ""};
  const list = document.getElementById("go-list");
  const own = document.getElementById("go-own");
  const inherit = document.getElementById("go-inherit");
  const customise = document.getElementById("go-customise");
  const warning = document.getElementById("go-warning");
  const reset = document.getElementById("go-reset");
  const msg = document.getElementById("go-msg");
  const copyLine = document.getElementById("go-copy");
  const replaceLine = document.getElementById("go-replace");
  const replaceText = document.getElementById("go-replace-text");
  const replaceYes = document.getElementById("go-replace-yes");
  const replaceNo = document.getElementById("go-replace-no");
  // The row being dragged, by its index.
  let dragged = -1;
  // The target a copy waits on "Replace?" for, or null.
  let asking = null;

  /**
   * The key of a scope in the picker.
   * @param {string} noteType
   * @param {string} template
   * @return {string}
   */
  function scopeKey(noteType, template) {
    return JSON.stringify([noteType || "", template || ""]);
  }

  const picker = new OmniaChoiceMenu(t("Order for", "Thứ tự cho"), function (entry) {
    load(entry.noteType, entry.template);
  });
  document.getElementById("go-note-type").appendChild(picker.element);
  const copyTo = new OmniaChoiceMenu(t("Copy this order to", "Sao chép thứ tự này sang"),
    function (entry) { copy(entry, false); });
  document.getElementById("go-copy-to").appendChild(copyTo.element);

  /** Fill the scope picker: every note type, then each note type and, under it, its templates. */
  function drawPicker() {
    const entries = [{key: scopeKey("", ""), label: t("Every note type", "Mọi note type"),
      noteType: "", template: ""}];
    (state.noteTypes || []).forEach(function (noteType) {
      entries.push({key: scopeKey(noteType.id, ""), label: noteType.name,
        noteType: noteType.id, template: ""});
      (noteType.templates || []).forEach(function (template) {
        entries.push({key: scopeKey(noteType.id, template),
          label: noteType.name + " › " + template, indent: true,
          noteType: noteType.id, template: template});
      });
    });
    picker.set(entries, scopeKey(state.noteType, state.template));
    // Where this scope's order can go: every note type and card type but this one.
    copyTo.set(entries.filter(function (entry) {
      return entry.noteType && entry.key !== scopeKey(state.noteType, state.template);
    }), "");
    copyTo.shown.textContent = t("Pick…", "Chọn…");
  }

  /** Put away the "Replace?" question. */
  function stopAsking() {
    asking = null;
    replaceLine.hidden = true;
  }

  /**
   * Copy this scope's own order onto `entry`'s scope; one with its own asks first.
   * @param {{noteType: string, template: string, label: string}} entry
   * @param {boolean} replace The learner said Replace.
   */
  function copy(entry, replace) {
    stopAsking();
    msg.textContent = "";
    send("order_copy", {noteType: state.noteType || "", template: state.template || "",
                        to: {noteType: entry.noteType, template: entry.template},
                        replace: replace}, function (res) {
      const host = window.omniaHost;
      if (!res || res.error) {
        const why = (res && res.error) || t("Not copied — see the Omnia log.",
          "Chưa sao chép — xem log của Omnia.");
        if (host) { host.refused(why); } else { msg.textContent = why; }
        return;
      }
      if (res.exists) {
        asking = entry;
        replaceText.textContent = t(
          "{name} already has an order of its own. Replace it?",
          "{name} đã có thứ tự riêng. Thay thế nó?", {name: res.exists}
        );
        replaceLine.hidden = false;
        return;
      }
      if (host) { host.saved(res.summary || "", ""); } else { msg.textContent = res.summary; }
    });
  }

  /**
   * One row: its name, what it does, its warning, and its ↑/↓.
   * @param {!Object} row
   * @param {number} index
   * @return {!Element}
   */
  function item(row, index) {
    const node = el("li", "go-item");
    node.draggable = true;
    node.setAttribute("data-rule", String(!!row.rule));
    const text = el("div", "go-item-text");
    text.appendChild(el("div", "go-name", row.name));
    text.appendChild(el("div", "go-what", row.rule
      ? t("After grading: folds over the grade so far", "Sau khi chấm: tác động lên điểm đã có")
      : t("Grades {what}", "Chấm {what}", {what: row.measures})));
    node.appendChild(text);
    const up = el("button", "go-button", "↑");
    up.type = "button";
    up.disabled = index === 0;
    up.setAttribute("aria-label", t("Move {name} up", "Đưa {name} lên", {name: row.name}));
    up.addEventListener("click", function () { move(index, index - 1); });
    const down = el("button", "go-button", "↓");
    down.type = "button";
    down.disabled = index === state.rows.length - 1;
    down.setAttribute("aria-label",
      t("Move {name} down", "Đưa {name} xuống", {name: row.name}));
    down.addEventListener("click", function () { move(index, index + 1); });
    node.appendChild(up);
    node.appendChild(down);
    node.addEventListener("dragstart", function () {
      dragged = index;
      node.classList.add("go-dragging");
    });
    node.addEventListener("dragend", function () {
      node.classList.remove("go-dragging");
    });
    node.addEventListener("dragover", function (ev) { ev.preventDefault(); });
    node.addEventListener("drop", function (ev) {
      ev.preventDefault();
      if (dragged >= 0) {
        move(dragged, index);
      }
      dragged = -1;
    });
    return node;
  }

  /** Draw the page from `state`. */
  function draw() {
    drawPicker();
    stopAsking();
    replaceYes.textContent = t("Replace", "Thay thế");
    replaceNo.textContent = t("Cancel", "Hủy");
    list.textContent = "";
    (state.rows || []).forEach(function (row, index) {
      list.appendChild(item(row, index));
    });
    const warnings = state.warnings || [];
    warning.textContent = warnings.join(" ");
    warning.hidden = !warnings.length;
    reset.textContent = t("Reset to defaults", "Đặt lại mặc định");
    if (state.noteType) {
      const card = !!state.template;
      own.textContent = state.own
        ? (card ? t("This card type has an order of its own.", "Loại thẻ này có thứ tự riêng.")
          : t("This note type has an order of its own.", "Note type này có thứ tự riêng."))
        : t("Uses {parent}'s order.", "Dùng thứ tự của {parent}.", {parent: state.parent || ""});
      own.hidden = false;
      customise.textContent = card
        ? t("Customise for this card type", "Tùy chỉnh cho loại thẻ này")
        : t("Customise for this note type", "Tùy chỉnh cho note type này");
      customise.hidden = !!state.own;
      inherit.hidden = false;
      copyLine.hidden = !state.own;
      reset.disabled = !state.own;
    } else {
      inherit.hidden = true;
      copyLine.hidden = true;
      reset.disabled = !(state.rows || []).some(function (row) { return row.moved; });
    }
  }

  /**
   * Move one row and save the whole order.
   * @param {number} from
   * @param {number} to
   */
  function move(from, to) {
    const ids = (state.rows || []).map(function (row) { return row.id; });
    if (to < 0 || to >= ids.length || from === to) {
      return;
    }
    ids.splice(to, 0, ids.splice(from, 1)[0]);
    save(ids);
  }

  /**
   * Save an order (`[]`: the default places back), then draw what is stored.
   * @param {!Array<string>} ids
   */
  function save(ids) {
    msg.textContent = "";
    const scope = {ids: ids, noteType: state.noteType || "", template: state.template || ""};
    send("order_set", scope, function (res) {
      const host = window.omniaHost;
      if (!res || res.error) {
        const why = (res && res.error) || t("Not saved — see the Omnia log.",
          "Chưa lưu — xem log của Omnia.");
        if (host) {
          host.refused(why);
        } else {
          msg.textContent = why;
        }
        return;
      }
      if (host) {
        host.saved(res.summary || "", (res.warnings || []).join(" "));
      }
      load(state.noteType || "", state.template || "");
    });
  }

  /**
   * Ask for the order of a scope and draw it.
   * @param {string} noteType "": every note type.
   * @param {string=} template A card template of `noteType`; "": the note type itself.
   */
  function load(noteType, template) {
    send("order", {noteType: noteType, template: template || ""}, function (payload) {
      if (payload) {
        state = payload;
        draw();
      }
    });
  }

  reset.addEventListener("click", function () { save([]); });
  replaceYes.addEventListener("click", function () {
    if (asking) { copy(asking, true); }
  });
  replaceNo.addEventListener("click", stopAsking);
  // The order the scope uses now becomes its own.
  customise.addEventListener("click", function () {
    save((state.rows || []).map(function (row) { return row.id; }));
  });

  window.gradingOrder = {
    /** Drawn anew from what is registered and stored now. */
    refresh: function () { load(state.noteType || "", state.template || ""); },
  };
  // The window's Undo put back what a save replaced: draw what is stored.
  window.omniaRestored = function () { load(state.noteType || "", state.template || ""); };

  draw();
})();
