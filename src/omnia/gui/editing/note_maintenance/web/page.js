/**
 * @fileoverview Note Maintenance's settings page (gui/editing/note_maintenance/page.py).
 *
 * Drawn from `window.__NM`, what Python baked in: the note types a maintenance run covers (the
 * shared note type list, gui/shell/kit/web/note-type-list.js). The selected one's tasks are asked for the
 * first time it is shown (`note_type`): its tasks in run order, each with its tick, ▲/▼ to move
 * the selected one, and its options — every control decided by Python (the settings page's
 * own rules), a field option a dropdown of THAT note type's fields, a field map two columns of
 * them.
 *
 * It saves as it changes, like every other pane (gui/shell/kit/web/auto-save.js): a pick, a tick
 * or a move at once, a number or a word once the typing pauses. A note type's tasks, their order
 * and their options are one setup, so each save sends the page's whole edit (`save`) and Python
 * merges it onto what is stored. The settings window's toast says what was saved and offers
 * Undo, which has this page drawn anew from what is stored (`omniaRestored` → `revert`).
 * Whether anything changed is Python's call.
 */
(function () {
  const P = window.__NM;
  const root = document.getElementById("nm-page");

  /**
   * Post an op to Python through the shared sender (`omniaSend`, gui/shell/kit/web/bridge.js), which
   * waits for Anki's bridge.
   * @param {string} op
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("note_maintenance", op, data, cb);
  }

  function el(tag, cls, text) {
    const node = document.createElement(tag);
    if (cls) { node.className = cls; }
    if (text !== undefined && text !== null) { node.textContent = String(text); }
    return node;
  }

  // --- the page's frame ------------------------------------------------------------------
  root.appendChild(el("p", "nm-intro", t(
    "Add every note type a maintenance run should cover — each keeps its own tasks and its own fields, and one run maintains them all. Select a note type to configure it.",
    "Thêm mọi note type mà một lần dọn dẹp cần xử lý — mỗi note type giữ tác vụ và field riêng, và một lần chạy dọn hết. Chọn một note type để thiết lập nó."
  )));
  // How a save went, in a window of its own; in the settings window its toast and callout say it.
  const status = el("p", "nm-status");
  status.setAttribute("role", "status");
  status.hidden = true;
  root.appendChild(status);
  const columns = el("section", "nm-columns");
  const listCard = el("div", "nm-card");
  const editorCard = el("div", "nm-card nm-editor-card");
  columns.appendChild(listCard);
  columns.appendChild(editorCard);
  root.appendChild(columns);
  root.appendChild(el("p", "nm-hint", t(
    "Run it from the Browser: select the notes, right-click → 🧹 Omnia · Maintain Notes… — you review every change before anything is written.",
    "Chạy từ Browser: chọn các note, chuột phải → 🧹 Omnia · Dọn dẹp note… — bạn xem lại mọi thay đổi trước khi có gì được ghi."
  )));

  // --- the note types --------------------------------------------------------------------
  // Each note type opened so far: its editor (built once, kept while the page lives).
  const editors = {};
  const noteTypes = noteTypeList({
    collection: P.noteTypes.collection,
    chosen: P.noteTypes.chosen,
    missing: P.noteTypes.missing,
    texts: {
      title: t("Note types", "Note type"),
      search: t("Search note types…", "Tìm note type…"),
      add: t("Add", "Thêm"),
      empty: t("Search for a note type above to add it.",
        "Tìm một note type ở ô phía trên để thêm vào."),
      remove: t("Remove from the list", "Gỡ khỏi danh sách"),
      missingSuffix: t(" — not in this collection", " — không có trong bộ sưu tập này"),
      missingTip: t(
        "This note type is not in this collection (renamed, deleted, or another device's). Its settings are kept.",
        "Note type này không có trong bộ sưu tập này (đã đổi tên, đã xóa, hoặc của thiết bị khác). Cài đặt của nó vẫn được giữ."
      ),
      hint: t(
        "Removed note types are left alone — their settings are kept, not deleted.",
        "Note type đã gỡ được để nguyên — cài đặt của chúng được giữ, không bị xóa."
      ),
    },
    onSelect: showEditor,
    // In a moment rather than at once: an added note type's tasks are on their way, and go with
    // it (listing one with no settings of its own carries over the tasks it is shown with).
    onChange: function () { saver.later(); },
  });
  listCard.appendChild(noteTypes.node);

  /**
   * Show `name`'s tasks (asking Python for them the first time), or say none is selected.
   * @param {?string} name
   */
  function showEditor(name) {
    editorCard.textContent = "";
    if (!name) {
      editorCard.appendChild(el("p", "nm-empty", t(
        "Add a note type on the left to configure it.",
        "Thêm một note type ở bên trái để thiết lập nó."
      )));
      return;
    }
    if (editors[name]) {
      editorCard.appendChild(editors[name].node);
      return;
    }
    send("note_type", {name: name}, function (data) {
      if (!data || !data.tasks || editors[name]) { return; }
      editors[name] = buildEditor(data);
      if (noteTypes.selected() === name) {
        editorCard.textContent = "";
        editorCard.appendChild(editors[name].node);
      }
    });
  }

  // --- one note type's tasks -------------------------------------------------------------
  /**
   * One note type's tasks: the list (each with its tick, the selected one movable) and the
   * selected task's options.
   * @param {!Object} data What Python sent (form.NoteMaintenanceForm.note_type).
   * @return {{node: !Element, read: function(): !Object, initial: string}}
   */
  function buildEditor(data) {
    const node = el("div", "nm-editor");
    const tasksColumn = el("div", "nm-tasks");
    tasksColumn.appendChild(el("h2", "nm-title", t("Tasks", "Tác vụ")));
    const list = el("div", "nm-task-list");
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", t("Tasks", "Tác vụ"));
    tasksColumn.appendChild(list);
    const moves = el("div", "nm-moves");
    const up = el("button", "nm-btn nm-move", "▲");  // i18n: keep (an arrow)
    up.type = "button";
    up.setAttribute("aria-label", t("Run earlier", "Chạy trước"));
    const down = el("button", "nm-btn nm-move", "▼");  // i18n: keep (an arrow)
    down.type = "button";
    down.setAttribute("aria-label", t("Run later", "Chạy sau"));
    moves.appendChild(up);
    moves.appendChild(down);
    tasksColumn.appendChild(moves);
    tasksColumn.appendChild(el("p", "nm-hint", t(
      "Tasks run top-down; two touching the same field layer in this order. Unticked tasks are skipped for this note type.",
      "Tác vụ chạy từ trên xuống; hai tác vụ cùng sửa một field sẽ chồng lên nhau theo thứ tự này. Tác vụ không được chọn sẽ bị bỏ qua với note type này."
    )));
    const optionsColumn = el("div", "nm-options");
    node.appendChild(tasksColumn);
    node.appendChild(optionsColumn);

    // The tasks in the order the list shows: each one's tick, its options form and its reader.
    const tasks = data.tasks.map(function (task) {
      const tick = el("input", "nm-check");
      tick.type = "checkbox";
      tick.checked = task.enabled;
      tick.setAttribute("aria-label", task.name);
      tick.addEventListener("change", function () { saver.now(); });
      return {task: task, tick: tick, form: optionsForm(task)};
    });
    let selected = 0;

    function draw() {
      list.textContent = "";
      tasks.forEach(function (entry, index) {
        const row = el("div", "nm-task");
        row.setAttribute("aria-selected", String(index === selected));
        const name = el("button", "nm-task-name", entry.task.name);
        name.type = "button";
        name.setAttribute("role", "option");
        name.addEventListener("click", function () { selected = index; draw(); });
        row.appendChild(entry.tick);
        row.appendChild(name);
        list.appendChild(row);
      });
      up.disabled = selected <= 0;
      down.disabled = selected >= tasks.length - 1;
      optionsColumn.textContent = "";
      if (tasks[selected]) { optionsColumn.appendChild(tasks[selected].form.node); }
    }

    /** @param {number} by Move the selected task this many rows (its run order with it). */
    function move(by) {
      const target = selected + by;
      if (target < 0 || target >= tasks.length) { return; }
      const moved = tasks.splice(selected, 1)[0];
      tasks.splice(target, 0, moved);
      selected = target;
      draw();
      saver.now();
    }
    up.addEventListener("click", function () { move(-1); });
    down.addEventListener("click", function () { move(1); });
    draw();

    function read() {
      return {tasks: tasks.map(function (entry) {
        return {id: entry.task.id, enabled: entry.tick.checked, options: entry.form.read()};
      })};
    }
    return {node: node, read: read, initial: JSON.stringify(read())};
  }

  /**
   * One task's options: its name and line, then a row per option.
   * @param {!Object} task
   * @return {{node: !Element, read: function(): !Object}}
   */
  function optionsForm(task) {
    const node = el("div", "nm-form");
    node.appendChild(el("h2", "nm-title", task.name));
    if (task.description) { node.appendChild(el("p", "nm-hint", task.description)); }
    const readers = {};
    task.options.forEach(function (option) {
      const row = el("div", option.control === "field_map" ? "nm-row nm-row-wide" : "nm-row");
      row.setAttribute("data-key", option.key);
      const label = el("label", "nm-label");
      label.appendChild(el("span", "nm-label-name", option.label));
      // What the option means, when its help says more than the line under it.
      if (option.info) { label.appendChild(omniaInfoMarker(option.label, option.info)); }
      row.appendChild(label);
      const control = optionControl(option);
      readers[option.key] = control.read;
      row.appendChild(control.node);
      node.appendChild(row);
      if (option.help) { node.appendChild(el("p", "nm-help", option.help)); }
    });
    if (!task.options.length) {
      node.appendChild(el("p", "nm-empty", t("This task has no options.",
        "Tác vụ này không có tùy chọn nào.")));
    }
    return {node: node, read: function () {
      const values = {};
      Object.keys(readers).forEach(function (key) { values[key] = readers[key](); });
      return values;
    }};
  }

  /**
   * The control Python chose for one option, and how to read it.
   * @param {!Object} option The option's payload (form.field_payload, or a field map).
   * @return {{node: !Element, read: function(): *}}
   */
  function optionControl(option) {
    if (option.control === "field_map") { return fieldMapControl(option); }
    if (option.control === "switch") {
      const box = el("input", "nm-check");
      box.type = "checkbox";
      box.checked = !!option.value;
      box.setAttribute("aria-label", option.label);
      box.addEventListener("change", function () { saver.now(); });
      return {node: box, read: function () { return box.checked; }};
    }
    if (option.control === "segmented" || option.control === "dropdown") {
      const pick = select(option.choices.map(function (value, i) {
        return {value: value, label: option.choiceLabels[i] || value};
      }), option.value, option.label);
      return {node: pick, read: function () { return pick.value; }};
    }
    if (option.control === "field_picker") {
      const pick = select(option.options, option.value, option.label);
      return {node: pick, read: function () { return pick.value; }};
    }
    if (option.control === "slider" || option.control === "number") {
      const wrap = el("span", "nm-number-wrap");
      const box = el("input", "nm-number");
      box.type = "number";
      if (option.min !== null && option.min !== undefined) { box.min = String(option.min); }
      if (option.max !== null && option.max !== undefined) { box.max = String(option.max); }
      box.step = String(option.step || 1);
      box.value = String(option.value);
      box.setAttribute("aria-label", option.label);
      // Read as it is typed, so the box holds the last number in it (see below).
      box.addEventListener("input", function () {
        read();
        saver.later();
      });
      wrap.appendChild(box);
      if (option.unit) { wrap.appendChild(el("span", "nm-unit", option.unit)); }
      // What the box stands for: the last number typed in it, kept to its range. An emptied
      // box still holds it, and shows it again once editing ends — as the settings window's
      // number boxes do — and an out-of-range one shows the end it was kept to.
      const bounded = function (value) {
        if (option.min !== null && option.min !== undefined) { value = Math.max(option.min, value); }
        if (option.max !== null && option.max !== undefined) { value = Math.min(option.max, value); }
        return value;
      };
      let held = option.value;
      const read = function () {
        const value = parseFloat(box.value);
        if (!isNaN(value)) { held = bounded(value); }
        return held === undefined ? null : held;
      };
      // Leaving the box saves at once what was typed in it.
      box.addEventListener("blur", function () {
        const value = read();
        box.value = value === null ? "" : String(value);
        saver.flush();
      });
      return {node: wrap, read: read};
    }
    const text = el("input", "nm-text");
    text.type = "text";
    text.value = option.value === null || option.value === undefined ? "" : String(option.value);
    text.setAttribute("aria-label", option.label);
    text.addEventListener("input", function () { saver.later(); });
    text.addEventListener("blur", function () { saver.flush(); });
    return {node: text, read: function () { return text.value; }};
  }

  /**
   * A dropdown of `entries` showing `value`.
   * @param {!Array<{value: string, label: string}>} entries
   * @param {string} value
   * @param {string} label
   * @return {!Element}
   */
  function select(entries, value, label) {
    const pick = el("select", "nm-select");
    pick.setAttribute("aria-label", label);
    entries.forEach(function (entry) {
      const option = el("option", null, entry.label);
      option.value = entry.value;
      pick.appendChild(option);
    });
    pick.value = value;
    pick.addEventListener("change", function () { saver.now(); });
    return pick;
  }

  /**
   * A `{source field: target field}` map: a row of two field pickers per pair, a row added
   * empty, a row removed by its ×. A row with no source reads nothing.
   * @param {!Object} option rows, sources, targets, stale (a stale value's entry, by value).
   * @return {{node: !Element, read: function(): !Object}}
   */
  function fieldMapControl(option) {
    const node = el("div", "nm-map");
    const head = el("div", "nm-map-row nm-map-head");
    head.appendChild(el("span", null, t("Read field", "Đọc field")));
    head.appendChild(el("span", null, t("Write to (empty = in place)", "Ghi vào (trống = tại chỗ)")));
    node.appendChild(head);
    const rows = el("div", "nm-map-rows");
    node.appendChild(rows);
    const pairs = [];

    function entries(base, value) {
      const stale = option.stale[value];
      return stale ? base.concat([stale]) : base;
    }

    function addRow(source, target) {
      const row = el("div", "nm-map-row");
      const from = select(entries(option.sources, source), source, t("Read field", "Đọc field"));
      const to = select(entries(option.targets, target), target,
        t("Write to (empty = in place)", "Ghi vào (trống = tại chỗ)"));
      const drop = el("button", "nm-btn nm-map-remove", "×");  // i18n: keep (a symbol)
      drop.type = "button";
      drop.setAttribute("aria-label", t("Remove", "Gỡ"));
      const pair = {from: from, to: to};
      drop.addEventListener("click", function () {
        pairs.splice(pairs.indexOf(pair), 1);
        rows.removeChild(row);
        saver.now();
      });
      row.appendChild(from);
      row.appendChild(to);
      row.appendChild(drop);
      rows.appendChild(row);
      pairs.push(pair);
    }
    option.rows.forEach(function (pair) { addRow(pair.source, pair.target); });
    const add = el("button", "nm-btn", t("Add field", "Thêm field"));
    add.type = "button";
    add.addEventListener("click", function () { addRow("", ""); saver.now(); });
    node.appendChild(add);
    return {node: node, read: function () {
      const map = {};
      pairs.forEach(function (pair) {
        if (pair.from.value) { map[pair.from.value] = pair.to.value; }
      });
      return map;
    }};
  }

  // --- saving ----------------------------------------------------------------------------
  /** @return {!Object} What the learner did, as each save sends it. */
  function edit() {
    const opened = {};
    Object.keys(editors).forEach(function (name) { opened[name] = editors[name].read(); });
    return {chosen: noteTypes.ordered(), noteTypes: opened};
  }

  /**
   * What the toast says a save changed: the note type's name when it was one, else "Saved".
   * @param {!Object} before The edit as it was last kept.
   * @param {!Object} after The edit saved.
   * @return {string}
   */
  function summary(before, after) {
    const names = [];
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
    read: edit,
    send: function (data, done) { send("save", {edit: data}, done); },
    summary: summary,
    status: status,
  });

  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key).toLowerCase() === "s") {
      ev.preventDefault();
      saver.flush();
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
