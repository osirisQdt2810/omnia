  /**
   * Settings page — the named settings of one note type or card (ADR-173). A row of the Note
   * types popover (06-note-types) has a List button: the popover then lists every settings that
   * row keeps, each under a name of its own, and marks the one in use. A click on another uses
   * it: from then on the feature reads it on that note type's cards. Each has Edit (uses it and
   * opens its page), Rename and ✕ (never on the one in use); the foot adds a copy of the one in
   * use under a new name. Each feature keeps its own list: using one here changes no other
   * feature. A long name is cut with "…" and said whole on hover. Python answers every action
   * with the list drawn again (`note-type` `named-…`), and every change has Undo in the toast.
   */

  /**
   * The List button of a row was pressed: the popover shows that row's named settings.
   * @param {string} id The feature's id.
   * @param {{id: string, card: string, label: string}} row The note type's or card's row.
   */
  function openNamed(id, row) {
    namedAction(id, row, "named-list", {});
  }

  /**
   * Do one `named-…` action and draw the list as it is then.
   * @param {string} id
   * @param {!Object} row
   * @param {string} action
   * @param {!Object} data The action's own data (`name`, `to`).
   * @param {function()=} then Runs once it is done.
   */
  function namedAction(id, row, action, data, then) {
    // A change of the page being edited that still waits is saved to the settings it was made in.
    flushNoteType();
    send("note-type", Object.assign({id: id, action: action, noteType: row.id, card: row.card},
      data), function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        return;
      }
      if (ntPopover && ntPopover.id === id) {
        drawNamed(id, row, res);
      }
      if (res.done) {
        // The page open on it reads what is in use now.
        if (noteType && noteType.id === id && noteType.noteTypeId === row.id &&
            (!row.card || noteType.card === row.card)) {
          reopenNoteType();
        }
        toast(res.done, function () { undoNoteType(id, row.id, row.card); });
      }
      if (then) { then(); }
    });
  }

  /** Back to the note types: the popover's first list, read again. */
  function backToNoteTypes(id) {
    send("note-type", {id: id, action: "list"}, function (listing) {
      if (listing && !listing.error && ntPopover && ntPopover.id === id) {
        drawNoteTypes(ntPopover.button, id, listing);
      }
    });
  }

  /**
   * Draw a row's named settings in the open popover.
   * @param {string} id
   * @param {!Object} row
   * @param {{label: string, items: !Array<{name: string, inUse: boolean, differs: number}>}}
   *     named What Python sent.
   */
  function drawNamed(id, row, named) {
    const layer = ntPopover.layer;
    layer.element.textContent = "";
    const box = el("div", "omnia-nt-pop omnia-ns-pop");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", t("Settings of {name}", "Cài đặt của {name}",
      {name: named.label}));
    const head = el("div", "omnia-ns-head");
    head.appendChild(omniaRowAction("omnia-ns-back", OMNIA_ROW_ICONS.back, t(
      "Back to the note types", "Về danh sách note type"
    ), function () { backToNoteTypes(id); }));
    head.appendChild(wholeName("omnia-ns-title", named.label));
    box.appendChild(head);
    const list = el("div", "omnia-nt-list");
    list.setAttribute("role", "radiogroup");
    named.items.forEach(function (item) {
      list.appendChild(namedRow(id, row, item, named.items.length));
    });
    box.appendChild(list);
    box.appendChild(namedAdder(id, row));
    layer.element.appendChild(box);
    layer.place(box);
  }

  /**
   * A name on one line, cut with "…" when it is long and said whole on hover.
   * @param {string} kind Its class.
   * @param {string} name
   * @return {!Element}
   */
  function wholeName(kind, name) {
    const node = el("span", "omnia-ns-whole");
    node.appendChild(el("span", kind + " omnia-ns-cut", name));
    const tip = el("span", "omnia-nt-tip omnia-ns-tip", name);
    tip.setAttribute("aria-hidden", "true");
    node.appendChild(tip);
    node.addEventListener("mouseenter", function () {
      const at = node.getBoundingClientRect();
      tip.style.top = Math.round((at.bottom || 0) + 4) + "px";
      tip.style.left = Math.round(at.left || 0) + "px";
      tip.style.right = "auto";
      tip.style.visibility = "";
    });
    return node;
  }

  /**
   * One of the row's settings: its mark, its name, and its Edit, Rename and ✕.
   * @param {string} id
   * @param {!Object} row
   * @param {{name: string, inUse: boolean, differs: number}} item
   * @param {number} count How many there are.
   * @return {!Element}
   */
  function namedRow(id, row, item, count) {
    const node = el("div", "omnia-nt-row omnia-ns-row");
    node.setAttribute("role", "radio");
    node.setAttribute("aria-checked", String(item.inUse));
    node.setAttribute("tabindex", "0");
    node.setAttribute("data-name", item.name);
    node.appendChild(el("span", "omnia-ns-dot"));
    const text = el("div", "omnia-nt-row-text");
    text.appendChild(wholeName("omnia-nt-row-name", item.name));
    const differs = noteTypeRowNote({differs: item.differs, missing: false, card: row.card});
    text.appendChild(el("span", "omnia-nt-row-note",
      item.inUse ? t("In use", "Đang dùng") + " · " + differs : differs));
    node.appendChild(text);
    const use = function () {
      if (!item.inUse) { namedAction(id, row, "named-use", {name: item.name}); }
    };
    node.setAttribute("data-opens", "true");
    node.addEventListener("click", use);
    node.addEventListener("keydown", function (ev) {
      if (ev.target === node && (ev.key === "Enter" || ev.key === " ")) {
        ev.preventDefault();
        use();
      }
    });
    const acts = el("div", "omnia-nt-acts");
    acts.appendChild(omniaRowAction("omnia-nt-edit", OMNIA_ROW_ICONS.edit, item.inUse ? t(
      "Edit", "Sửa") : t("Use and edit", "Dùng và sửa"), function () {
      const edit = function () {
        closeNoteTypes();
        enterNoteType(id, row.id, row.card, true);
      };
      if (item.inUse) {
        edit();
      } else {
        namedAction(id, row, "named-use", {name: item.name}, edit);
      }
    }));
    acts.appendChild(omniaRowAction("omnia-ns-rename", OMNIA_ROW_ICONS.rename,
      t("Rename", "Đổi tên"), function () {
        const field = nameField(item.name, t("Save", "Lưu"), function (to) {
          namedAction(id, row, "named-rename", {name: item.name, to: to});
        });
        node.parentNode.insertBefore(field, node);
        node.parentNode.removeChild(node);
        field.querySelector("input").focus();
      }));
    if (!item.inUse && count > 1) {
      acts.appendChild(omniaRowAction("omnia-nt-remove", OMNIA_ROW_ICONS.remove,
        t("Remove", "Gỡ"), function () {
          namedAction(id, row, "named-remove", {name: item.name});
        }));
    }
    node.appendChild(acts);
    return node;
  }

  /**
   * A name to type and its button; Enter presses it.
   * @param {string} value The name it starts with.
   * @param {string} word The button's word.
   * @param {function(string)} done Handed the name (never empty).
   * @return {!Element}
   */
  function nameField(value, word, done) {
    const node = el("div", "omnia-ns-field");
    const input = document.createElement("input");
    input.type = "text";
    input.className = "omnia-input omnia-ns-input";
    input.maxLength = 200;
    input.value = value;
    input.placeholder = t("Name of the new settings…", "Tên cài đặt mới…");
    input.setAttribute("aria-label", t("Name", "Tên"));
    const press = function () {
      if (input.value.trim()) { done(input.value.trim()); }
    };
    input.addEventListener("keydown", function (ev) {
      if (ev.key === "Enter") {
        ev.preventDefault();
        press();
      }
    });
    const button = el("button", "omnia-nt-btn omnia-nt-btn-primary", word);
    button.type = "button";
    button.addEventListener("click", press);
    node.appendChild(input);
    node.appendChild(button);
    return node;
  }

  /**
   * The foot: a copy of the settings in use, under a new name, used from then on.
   * @param {string} id
   * @param {!Object} row
   * @return {!Element}
   */
  function namedAdder(id, row) {
    const foot = el("div", "omnia-ns-foot");
    foot.appendChild(nameField("", t("Add", "Thêm"), function (name) {
      namedAction(id, row, "named-add", {name: name});
    }));
    foot.appendChild(el("p", "omnia-nt-row-note", t(
      "Starts as a copy of the one in use. Then press Edit to change it.",
      "Bắt đầu là bản sao của cái đang dùng. Sau đó bấm Sửa để chỉnh."
    )));
    return foot;
  }
