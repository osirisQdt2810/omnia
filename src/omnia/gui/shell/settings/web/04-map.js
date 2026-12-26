  /**
   * Settings form — a setting kept per note type: the master–detail map (`note_type_map`) and
   * the field pickers its entries draw (`field_picker`, `fields_picker`). Shared like
   * 03-controls; 05-form registers them in `CONTROLS`.
   *
   * WHICH fields a picker offers, and what happens to a field the note type no longer has, is
   * decided in Python (FieldChoices, NoteTypeMap): every entry's form arrives built. This half
   * draws it and reads back an EDIT — the entries it drew and the ones removed — which Python
   * merges onto the stored table, so nothing it did not draw is lost.
   */

  /**
   * One field of the note type the entry is for, picked from a dropdown. The entries come from
   * Python: a blank entry when the option has one, the note type's fields, and a stored field it
   * no longer has, kept and marked.
   * @param {!Object} field The field payload: `options` [{value, label, stale}].
   * @return {{node: !Element, read: function(): *}}
   */
  function fieldPickerControl(field) {
    const options = field.options || [];
    const drop = dropdownControl({
      value: field.value,
      choices: options.map(function (option) { return option.value; }),
      choiceLabels: options.map(function (option) { return option.label; }),
    });
    // Marked while the picked entry is a field the note type no longer has.
    const mark = function () {
      const picked = options.filter(function (option) {
        return option.value === drop.read();
      })[0];
      drop.node.setAttribute("data-state", picked && picked.stale ? "stale" : "");
    };
    drop.node.addEventListener("change", mark);
    mark();
    return drop;
  }

  /**
   * Several fields of the note type, in order: one chip each, and a menu to add another. Read
   * back comma-joined, the way it is stored. A chip is removed by clicking it (or Delete) and
   * moved with Alt+←/→; a field the note type no longer has stays, marked.
   * @param {!Object} field The field payload: `chosen` [{value, label, stale}], `options` (the
   *     note type's fields), `blankLabel` (what none chosen means).
   * @return {{node: !Element, read: function(): *}}
   */
  function fieldsPickerControl(field) {
    const root = el("div", "omnia-fields");
    const chips = el("div", "omnia-fields-chips");
    const drop = el("div", "omnia-drop omnia-fields-add");
    const add = el("button", "omnia-drop-btn omnia-fields-add-btn", t("Add a field", "Thêm field"));
    add.type = "button";
    add.setAttribute("aria-haspopup", "listbox");
    add.setAttribute("aria-expanded", "false");
    const list = el("div", "omnia-drop-list");
    list.setAttribute("role", "listbox");
    list.hidden = true;
    let chosen = (field.chosen || []).slice();

    const draw = function (focusAt) {
      chips.textContent = "";
      if (!chosen.length) {
        chips.appendChild(el("span", "omnia-fields-blank", field.blankLabel || ""));
      }
      chosen.forEach(function (choice, index) {
        const chip = el("button", "omnia-chip");
        chip.type = "button";
        chip.setAttribute("data-state", choice.stale ? "stale" : "");
        chip.setAttribute("aria-label", t("Remove {name}", "Gỡ {name}", {name: choice.value}));
        chip.appendChild(el("span", "omnia-chip-label", choice.label));
        chip.appendChild(el("span", "omnia-chip-x", "✕"));
        chip.addEventListener("click", function () { remove(index); });
        chip.addEventListener("keydown", function (ev) {
          if (ev.key === "Delete" || ev.key === "Backspace") {
            ev.preventDefault();
            remove(index);
          } else if (ev.altKey && (ev.key === "ArrowLeft" || ev.key === "ArrowRight")) {
            ev.preventDefault();
            move(index, ev.key === "ArrowLeft" ? -1 : 1);
          }
        });
        chips.appendChild(chip);
      });
      const offered = (field.options || []).filter(function (name) {
        return !chosen.some(function (choice) { return choice.value === name; });
      });
      list.textContent = "";
      offered.forEach(function (name) {
        const item = el("button", "omnia-drop-item");
        item.type = "button";
        item.setAttribute("role", "option");
        item.appendChild(el("span", null, name));
        item.addEventListener("click", function () {
          chosen.push({value: name, label: name, stale: false});
          closeOpenDropdown();
          draw();
        });
        list.appendChild(item);
      });
      add.hidden = !offered.length;
      if (focusAt !== undefined) {
        const target = chips.querySelectorAll(".omnia-chip")[focusAt];
        (target || add).focus();
      }
    };
    const remove = function (index) {
      chosen.splice(index, 1);
      draw(Math.min(index, chosen.length - 1));
    };
    const move = function (index, by) {
      const to = index + by;
      if (to < 0 || to >= chosen.length) {
        return;
      }
      const choice = chosen.splice(index, 1)[0];
      chosen.splice(to, 0, choice);
      draw(to);
    };

    add.addEventListener("click", function () {
      const isOpen = drop.classList.contains("omnia-open");
      closeOpenDropdown(!isOpen);
      if (isOpen) {
        return;
      }
      showDropList(drop, list);
      add.setAttribute("aria-expanded", "true");
    });
    drop.appendChild(add);
    drop.appendChild(list);
    root.appendChild(chips);
    root.appendChild(drop);
    draw();
    return {
      node: root,
      read: function () {
        return chosen.map(function (choice) { return choice.value; }).join(", ");
      },
    };
  }

  /**
   * A setting kept per note type, master–detail: the note types that have an entry, a way to
   * add another, and the selected one's entry as a form of its own.
   *
   * Reads back an edit, `{entries: {note type: values}, removed: [note type]}`: the entries
   * whose form was opened (every other stored one is left as stored) and the ones taken off the
   * list.
   * @param {!Object} field The field payload: `noteTypes` [{name, stored, inCollection,
   *     fields, leads}], the stored ones first; `fixed`: exactly the note types it is about, so there is
   *     nothing to add and nothing to remove; `lone`: it is about one note type, whose entry is drawn
   *     as rows of the form, with no list and no name; `words`: what it says when it is not about
   *     note types (`none`, `add`, `gone`).
   * @return {{node: !Element, read: function(): *}}
   */
  function noteTypeMapControl(field) {
    const all = field.noteTypes || [];
    const words = field.words || {};
    const root = el("div", "omnia-map");
    const side = el("div", "omnia-map-side");
    const list = el("div", "omnia-map-list");
    list.setAttribute("role", "listbox");
    list.setAttribute("aria-label", field.label || "");
    const empty = el("div", "omnia-map-empty", words.none || t(
      "No note type has its own settings here yet.",
      "Chưa có note type nào có cài đặt riêng ở đây."
    ));
    const detail = el("div", "omnia-map-detail");
    // The note types on the list, in order; the stored ones taken off it; each opened entry.
    let listed = all.filter(function (entry) { return field.fixed || entry.stored; });
    const removed = {};
    const opened = {};
    let selected = listed.length ? listed[0].name : null;

    const entryNamed = function (name) {
      return all.filter(function (entry) { return entry.name === name; })[0];
    };

    // The entry's pane, built the first time it is shown and kept, so an edit survives
    // moving to another note type and back.
    const open = function (entry) {
      if (opened[entry.name]) {
        return opened[entry.name];
      }
      const pane = el("div", "omnia-map-entry");
      const head = el("div", "omnia-map-entry-head");
      head.appendChild(el("h4", "omnia-map-entry-name", entry.name));
      if (!field.fixed) {
        const drop = el("button", "omnia-btn omnia-map-remove", t("Remove", "Gỡ"));
        drop.type = "button";
        drop.addEventListener("click", function () { removeEntry(entry.name); });
        head.appendChild(drop);
      }
      if (!field.lone) {
        pane.appendChild(head);
      }
      if (!entry.inCollection) {
        pane.appendChild(el("div", "omnia-map-entry-note", words.gone || t(
          "Not in this collection: kept as it is.",
          "Không có trong bộ sưu tập: được giữ nguyên."
        )));
      }
      detail.appendChild(pane);
      const rows = el("div", "omnia-map-form");
      pane.appendChild(rows);
      opened[entry.name] = {pane: pane, form: buildForm(rows, entry.fields || [], true)};
      return opened[entry.name];
    };

    // What the feature leans on elsewhere for the note type on screen, under the list and its
    // form at the full width: a row's columns need the room. Only while the feature is on there.
    const foot = el("div", "omnia-map-foot");
    const drawFoot = function () {
      const entry = selected === null ? null : entryNamed(selected);
      const rows = entry && entry.leads || [];
      foot.textContent = "";
      if (rows.length && formValues(opened[selected].form).enabled !== false) {
        foot.appendChild(leadFold(field.lone ? t("Set in other features", "Đặt ở tính năng khác") : t(
          "{name}: set in other features", "{name}: đặt ở tính năng khác", {name: selected}
        ), rows, field.key + ":" + selected));
      }
    };
    detail.addEventListener("change", drawFoot);

    // The values of the entry on screen, for the face at the page's head (04-leads.js).
    root.omniaShown = function () {
      return selected && opened[selected] ? formValues(opened[selected].form) : {};
    };

    const select = function (name, focus) {
      selected = name;
      Object.keys(opened).forEach(function (key) { opened[key].pane.hidden = key !== name; });
      detail.hidden = name === null;
      if (name !== null) {
        open(entryNamed(name)).pane.hidden = false;
      }
      drawFoot();
      drawList(focus);
    };

    const removeEntry = function (name) {
      const at = listed.map(function (entry) { return entry.name; }).indexOf(name);
      listed = listed.filter(function (entry) { return entry.name !== name; });
      // Said for one added since the list was drawn too: it may have been saved meanwhile.
      // Python forgets only what is stored.
      removed[name] = true;
      if (opened[name]) {
        opened[name].pane.parentNode.removeChild(opened[name].pane);
        delete opened[name];
      }
      const next = listed[Math.min(at, listed.length - 1)];
      select(next ? next.name : null, true);
    };

    const addEntry = function (name) {
      const entry = entryNamed(name);
      if (!entry || listed.indexOf(entry) >= 0) {
        return;
      }
      delete removed[name];
      listed.push(entry);
      select(name, true);
    };

    const drawList = function (focus) {
      list.textContent = "";
      listed.forEach(function (entry, index) {
        const item = el("button", "omnia-map-item");
        item.type = "button";
        item.setAttribute("role", "option");
        item.setAttribute("aria-selected", String(entry.name === selected));
        // So a tool (the guide pictures) can pick a note type by its name.
        item.setAttribute("data-name", entry.name);
        item.appendChild(el("span", "omnia-map-name", entry.name));
        if (!entry.inCollection) {
          item.setAttribute("data-state", "missing");
          const flag = el("span", "omnia-map-flag", "⚠");  // i18n: keep (a symbol)
          flag.title = words.gone || t(
            "Not in this collection: kept as it is.",
            "Không có trong bộ sưu tập: được giữ nguyên."
          );
          item.appendChild(flag);
        }
        item.addEventListener("click", function () { select(entry.name, true); });
        item.addEventListener("keydown", function (ev) {
          const by = {ArrowUp: -1, ArrowDown: 1}[ev.key];
          if (by !== undefined && listed[index + by]) {
            ev.preventDefault();
            select(listed[index + by].name, true);
          } else if (ev.key === "Delete" && !field.fixed) {
            ev.preventDefault();
            removeEntry(entry.name);
          }
        });
        list.appendChild(item);
        if (focus && entry.name === selected) { item.focus(); }
      });
      empty.hidden = listed.length > 0;
      adder.refresh();
    };

    const adder = noteTypeAdder(function () {
      return all.filter(function (entry) {
        return entry.inCollection && listed.indexOf(entry) < 0;
      }).map(function (entry) { return entry.name; });
    }, addEntry, words.add);

    side.appendChild(list);
    side.appendChild(empty);
    if (!field.fixed) {
      side.appendChild(adder.node);
    }
    if (field.lone) {
      root.setAttribute("data-fixed", "true");
    } else {
      root.appendChild(side);
    }
    root.appendChild(detail);
    // Every listed entry's form is built now, not when first shown: what the map reads must
    // not change because an entry was looked at, or looking would save it (05-apply).
    listed.forEach(open);
    select(selected, false);
    let node = root;
    if (all.some(function (entry) { return !!(entry.leads || []).length; })) {
      node = el("div", "omnia-map-whole");
      node.appendChild(root);
      node.appendChild(foot);
    }
    return {
      node: node,
      read: function () {
        const entries = {};
        listed.forEach(function (entry) {
          const shown = opened[entry.name];
          if (shown) {
            entries[entry.name] = formValues(shown.form);
          }
        });
        return {entries: entries, removed: Object.keys(removed)};
      },
    };
  }

  /**
   * The same map inside a note type's entry, by its card templates. Every listed card is read
   * back; Python, which reads what is stored at each save, writes only those that changed.
   * @param {!Object} field The field payload: `noteTypes`, one row per card template.
   * @return {{node: !Element, read: function(): *}}
   */
  function cardMapControl(field) {
    return noteTypeMapControl(Object.assign({}, field, {words: {
      none: t("Every card uses what is set above.", "Mọi thẻ dùng cài đặt ở trên."),
      add: t("Add a card…", "Thêm thẻ…"),
      gone: t("No such card in this note type: kept as it is.",
        "Note type này không có thẻ đó: được giữ nguyên."),
    }}));
  }

  /**
   * "Add a note type…": type to narrow the note types not on the list yet, then pick one.
   * @param {function(): !Array<string>} names The note types that can be added now.
   * @param {function(string)} onAdd Called with the one picked.
   * @param {string=} placeholder What the box says; "Add a note type…" when not given.
   * @return {{node: !Element, refresh: function()}}
   */
  function noteTypeAdder(names, onAdd, placeholder) {
    const drop = el("div", "omnia-drop omnia-map-add");
    const input = document.createElement("input");
    input.type = "text";
    input.className = "omnia-input omnia-map-add-input";
    input.setAttribute("role", "combobox");
    input.setAttribute("aria-autocomplete", "list");
    input.setAttribute("aria-expanded", "false");
    input.placeholder = placeholder || t("Add a note type…", "Thêm note type…");
    const list = el("div", "omnia-drop-list");
    list.setAttribute("role", "listbox");
    list.hidden = true;

    const shown = function () {
      const needle = input.value.trim().toLowerCase();
      return names().filter(function (name) {
        return name.toLowerCase().indexOf(needle) >= 0;
      });
    };
    const close = function () {
      if (drop.classList.contains("omnia-open")) {
        closeOpenDropdown(true);
      }
      input.setAttribute("aria-expanded", "false");
    };
    const pick = function (name) {
      input.value = "";
      close();
      onAdd(name);
    };
    const fill = function () {
      list.textContent = "";
      const matches = shown();
      matches.forEach(function (name) {
        const item = el("button", "omnia-drop-item");
        item.type = "button";
        item.setAttribute("role", "option");
        item.appendChild(el("span", null, name));
        item.addEventListener("click", function () { pick(name); });
        list.appendChild(item);
      });
      if (!matches.length) {
        list.appendChild(el("div", "omnia-pick-empty", t("No match.", "Không có mục nào khớp.")));
      }
    };
    // Filled before it is placed: an empty list measures as fitting anywhere.
    const openList = function () {
      fill();
      if (!drop.classList.contains("omnia-open")) {
        closeOpenDropdown(true);
        showDropList(drop, list);
        input.setAttribute("aria-expanded", "true");
      } else {
        placeDropList();
      }
    };

    // The list is drawn on <body> while it is open, so Tab from the box goes on to the rest of
    // the page: ArrowDown enters the list, Up and Down move in it, Up from the first option
    // comes back to the box (Enter on an option picks it, as a button does).
    const arrow = function (ev, at) {
      const step = {ArrowDown: 1, ArrowUp: -1}[ev.key];
      if (!step || list.hidden || (at < 0 && step < 0)) {
        return;
      }
      ev.preventDefault();
      const items = Array.prototype.slice.call(list.querySelectorAll(".omnia-drop-item"));
      const next = Math.min(at + step, items.length - 1);
      if (next < 0) {
        input.focus();
      } else if (items[next]) {
        items[next].focus();
      }
    };
    input.addEventListener("keydown", function (ev) { arrow(ev, -1); });
    list.addEventListener("keydown", function (ev) {
      const items = Array.prototype.slice.call(list.querySelectorAll(".omnia-drop-item"));
      arrow(ev, items.indexOf(ev.target));
    });

    input.addEventListener("focus", openList);
    input.addEventListener("click", openList);
    input.addEventListener("input", openList);
    input.addEventListener("keydown", function (ev) {
      if (ev.key !== "Enter") {
        return;
      }
      ev.preventDefault();
      // Enter adds the one note type the typing narrowed to, or the one named exactly.
      const matches = shown();
      const typed = input.value.trim();
      const exact = matches.filter(function (name) { return name === typed; })[0];
      if (exact || matches.length === 1) {
        pick(exact || matches[0]);
      }
    });
    drop.appendChild(input);
    drop.appendChild(list);
    return {
      node: drop,
      refresh: function () { drop.hidden = !names().length; },
    };
  }
