/**
 * @fileoverview Grading Status' Grading order page (gui/grading/settings/grading_status/page.py).
 *
 * Drawn from one payload (`window.__GO`: the rows in the order the grade is decided, the
 * warnings, the note types) and asked again for another note type (`order`). A row is moved by
 * dragging it, or with its ↑/↓ buttons; every move is saved at once (`order_set`, the whole
 * order), and the settings window says so in its toast, with Undo (`window.omniaHost`). A rule
 * moved before a grader is allowed: the warning says what it costs.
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

  let state = window.__GO || {rows: [], warnings: [], noteTypes: [], noteType: ""};
  const list = document.getElementById("go-list");
  const picker = document.getElementById("go-note-type");
  const own = document.getElementById("go-own");
  const warning = document.getElementById("go-warning");
  const reset = document.getElementById("go-reset");
  const msg = document.getElementById("go-msg");
  // The row being dragged, by its index.
  let dragged = -1;

  /** Fill the note type picker: every note type first, then each note type. */
  function drawPicker() {
    picker.textContent = "";
    const all = el("option", "", t("Every note type", "Mọi note type"));
    all.value = "";
    picker.appendChild(all);
    (state.noteTypes || []).forEach(function (noteType) {
      const option = el("option", "", noteType.name);
      option.value = noteType.id;
      picker.appendChild(option);
    });
    picker.value = state.noteType || "";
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
    list.textContent = "";
    (state.rows || []).forEach(function (row, index) {
      list.appendChild(item(row, index));
    });
    const warnings = state.warnings || [];
    warning.textContent = warnings.join(" ");
    warning.hidden = !warnings.length;
    if (state.noteType) {
      own.textContent = state.own
        ? t("This note type has an order of its own.", "Note type này có thứ tự riêng.")
        : t("Uses the order of every note type; a move gives it its own.",
            "Dùng thứ tự của mọi note type; di chuyển một dòng sẽ tạo thứ tự riêng.");
      own.hidden = false;
      reset.textContent = t("Use the order of every note type", "Dùng thứ tự của mọi note type");
      reset.disabled = !state.own;
    } else {
      own.hidden = true;
      reset.textContent = t("Reset to defaults", "Đặt lại mặc định");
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
    send("order_set", {ids: ids, noteType: state.noteType || ""}, function (res) {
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
      load(state.noteType || "");
    });
  }

  /**
   * Ask for the order of a note type ("": every note type) and draw it.
   * @param {string} noteType
   */
  function load(noteType) {
    send("order", {noteType: noteType}, function (payload) {
      if (payload) {
        state = payload;
        draw();
      }
    });
  }

  picker.addEventListener("change", function () { load(picker.value); });
  reset.addEventListener("click", function () { save([]); });

  window.gradingOrder = {
    /** Drawn anew from what is registered and stored now. */
    refresh: function () { load(state.noteType || ""); },
  };
  // The window's Undo put back what a save replaced: draw what is stored.
  window.omniaRestored = function () { load(state.noteType || ""); };

  draw();
})();
