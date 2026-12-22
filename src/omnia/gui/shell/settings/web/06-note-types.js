  /**
   * Settings page — a feature's settings for one note type, or one card of it (ADR-090,
   * ADR-098). The pane header's Note types button opens a popover: the note types that have
   * settings of their own, each with its cards indented under it (a note type with only cards
   * stored is a heading that opens nothing), a search over them, and "Add a note type or card…"
   * (`note-type` `list`). Opening one puts the pane in note-type mode: the feature's own form is
   * hidden (it is untouched, and stays saved), a banner names the note type or "note type ›
   * card", and the same page is drawn under it, with its preview: every row of the form, in its
   * place, showing what it reads. A row a note type may have its own of (`overridable`) is
   * marked ● while its value differs from the feature's default.
   *
   * Two modes (`data-nt` on the pane). VIEW, from a click on a row: the whole page is read-only
   * (each control inert: no typing, dragging or toggling, and it looks as it always does), with
   * Edit and Back to default. EDIT, from a row's Edit, "Add a note type…" or the banner's Edit:
   * the overridable rows take input, each with "Reset to default"; every other row stays
   * read-only, "Same for every note type", as does the page of the feature's own under the form
   * (`omnia-embed-fit`). Neither mode ever writes the feature's own settings, with one exception:
   * a row that belongs to this computer (`perMachine`, the microphone) takes input in both
   * modes, says "This computer, every note type", and saves this computer's value as it changes.
   *
   * Each row of the popover has icon buttons, named by Omnia's own tooltip on hover or focus:
   * Edit, On/Off, Copy to and ✕ (remove). On/Off switches the scope (`note-type` `enable`): one
   * switched off keeps its settings but the feature does not run on its cards; its row is
   * greyer, and its page's banner says so. Copy to opens a popover of every other note type and
   * card (`note-type` `targets`); picking one copies the row's stored settings onto it (`copy`),
   * with Undo in the toast. One that has settings of its own already asks first ("Replace …?")
   * and is replaced only on Replace. A switch at the popover's foot, "Run on other note types"
   * (`note-type` `unlisted`), says whether the feature runs on the note types it lists nothing
   * for: off, it runs only on the ones listed (and their cards), with Undo in the toast.
   *
   * Nothing here saves as it changes: Save for this note type / card (or Ctrl+S / ⌘S) keeps a
   * full copy of the values on screen, with Undo in the toast (enabled at once for one not saved
   * yet, so a Save pins the defaults); Discard draws the stored ones again, in view mode; Back
   * to default leaves the mode. Unsaved changes hold the pane (`noteTypeHeld`), as a framed
   * page's do. A
   * feature that keeps a page of its own for its note types (`data-own`, Memory Stages) has its
   * button run `window.omniaOpenNoteTypes()` in that page instead.
   */

  // The note type open in a pane: the feature's id, its pane, the note type, the payload the
  // form was drawn from, the form, its preview, whether it is being edited (else viewed), and
  // the values it opened with (Save follows a change).
  let noteType = null;
  // The open popover of a Note types button: the button, the feature's id, its popup layer.
  let ntPopover = null;
  // The open Copy to… popover: its button and popup layer.
  let ntCopy = null;

  // The row buttons' icons: TRUSTED path data in a 24x24 box (`glyph`, 05-preview.js).
  const NT_ICONS = {
    edit: "M12 20h9 M16.5 3.5a2.12 2.12 0 0 1 3 3L7 19l-4 1 1-4z",
    power: "M12 2v10 M18.36 6.64a9 9 0 1 1-12.73 0",
    copy: "M9 9h11v11H9z M5 15H4a1 1 0 0 1-1-1V4a1 1 0 0 1 1-1h10a1 1 0 0 1 1 1v1",
    remove: "M18 6 6 18 M6 6l12 12",
    info: "M12 3a9 9 0 1 0 0 18a9 9 0 1 0 0-18z M12 16v-5 M12 8h.01",
  };

  /**
   * @param {string} id A feature's id.
   * @return {?Element} The Note types button in its pane's header.
   */
  function noteTypeButton(id) {
    const pane = paneOf(id);
    return pane ? pane.querySelector(".omnia-nt-button") : null;
  }

  /**
   * Show how many note types of feature `id` have settings of their own (hidden at 0).
   * @param {string} id
   * @param {number} count
   */
  function setNoteTypeCount(id, count) {
    const button = noteTypeButton(id);
    const badge = button ? button.querySelector(".omnia-nt-badge") : null;
    if (badge) {
      badge.textContent = String(count || 0);
      badge.hidden = !count;
    }
  }

  /** Close the popover, if one is open. */
  function closeNoteTypes() {
    if (!ntPopover) {
      return;
    }
    const open = ntPopover;
    ntPopover = null;
    open.layer.hide();
    open.button.setAttribute("aria-expanded", "false");
  }

  /**
   * The Note types button was pressed: its feature's own page, or the popover (toggled).
   * @param {!Element} button
   */
  function pressNoteTypes(button) {
    const id = button.getAttribute("data-id");
    if (button.getAttribute("data-own") === "true") {
      const frame = frameOf(id);
      if (frame) {
        // The hook of a page that keeps its note types itself: a script, not words.
        const hook = "window.omniaOpenNoteTypes && window.omniaOpenNoteTypes();";  // i18n: keep
        runInFrame(frame, hook);
      }
      return;
    }
    if (ntPopover && ntPopover.button === button) {
      closeNoteTypes();
      return;
    }
    send("note-type", {id: id, action: "list"}, function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        return;
      }
      setNoteTypeCount(id, res.count);
      drawNoteTypes(button, id, res);
    });
  }

  /**
   * Draw the popover under `button` (or again, in place, after a removal).
   * @param {!Element} button
   * @param {string} id The feature's id.
   * @param {{rows: !Array<!Object>, addable: !Array<!Object>}} listing What Python sent.
   */
  function drawNoteTypes(button, id, listing) {
    if (!ntPopover || ntPopover.button !== button) {
      closeNoteTypes();
      const layer = new OmniaPopupLayer("omnia-nt-layer", button, button, closeNoteTypes);
      ntPopover = {button: button, id: id, layer: layer};
      layer.show(closeNoteTypes);
      button.setAttribute("aria-expanded", "true");
    }
    const layer = ntPopover.layer;
    layer.element.textContent = "";
    const box = el("div", "omnia-nt-pop");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", t("Note types / cards", "Note type / thẻ"));
    box.appendChild(el("div", "omnia-nt-pop-title", t(
      "Note types and cards with their own settings", "Note type và thẻ có cài đặt riêng"
    )));
    const rows = listing.rows || [];
    const list = el("div", "omnia-nt-list");
    if (rows.length > 4) {
      const search = document.createElement("input");
      search.type = "search";
      search.className = "omnia-input omnia-nt-search";
      search.placeholder = t("Search…", "Tìm kiếm…");
      search.setAttribute("aria-label", t("Search", "Tìm kiếm"));
      search.addEventListener("input", function () {
        const needle = search.value.trim().toLowerCase();
        Array.prototype.forEach.call(list.children, function (row) {
          row.hidden = !!needle &&
            String(row.getAttribute("data-name") || "").toLowerCase().indexOf(needle) < 0;
        });
      });
      box.appendChild(search);
    }
    rows.forEach(function (row) { list.appendChild(noteTypeRow(id, row)); });
    // A tip is placed once, where its button was: a scroll under a still pointer leaves it
    // there, so it goes until a button is pointed at or focused again (`rowAction`).
    list.addEventListener("scroll", function () {
      Array.prototype.forEach.call(list.querySelectorAll(".omnia-nt-tip"), function (tip) {
        tip.style.visibility = "hidden";
      });
    });
    if (!rows.length) {
      list.appendChild(el("p", "omnia-nt-empty", t(
        "None yet: every note type uses the default.",
        "Chưa có: mọi note type đều dùng mặc định."
      )));
    }
    box.appendChild(list);
    const byLabel = {};
    (listing.addable || []).forEach(function (item) { byLabel[item.label] = item; });
    const adder = noteTypeAdder(function () { return Object.keys(byLabel); }, function (label) {
      closeNoteTypes();
      // Added to give it settings: edited at once.
      enterNoteType(id, byLabel[label].id, byLabel[label].card, true);
    }, t("Add a note type or card…", "Thêm note type hoặc thẻ…"));
    box.appendChild(adder.node);
    box.appendChild(unlistedRow(id, listing));
    layer.element.appendChild(box);
    layer.place(box);
  }

  /**
   * The popover's foot: a switch saying whether the feature runs on the note types it lists
   * nothing for (`runUnlisted`), with an (i) naming what off means.
   * @param {string} id The feature's id.
   * @param {{runUnlisted: boolean}} listing What Python sent.
   * @return {!Element}
   */
  function unlistedRow(id, listing) {
    const row = el("div", "omnia-nt-unlisted");
    row.appendChild(el("span", "omnia-nt-unlisted-text", t(
      "Run on other note types", "Chạy trên các note type khác"
    )));
    const info = rowAction("omnia-nt-info", NT_ICONS.info, t(
      "Off: only the note types and cards listed above",
      "Tắt: chỉ các note type và thẻ trong danh sách trên"
    ), function () {});
    row.appendChild(info);
    const toggle = el("label", "omnia-switch");
    const input = document.createElement("input");
    input.type = "checkbox";
    input.className = "omnia-nt-unlisted-box";
    input.checked = listing.runUnlisted !== false;
    input.setAttribute("aria-label", t(
      "Run on note types not listed", "Chạy trên note type chưa có trong danh sách"
    ));
    input.addEventListener("change", function () { switchUnlisted(id, input.checked); });
    toggle.appendChild(input);
    toggle.appendChild(el("span", "omnia-slider"));
    row.appendChild(toggle);
    return row;
  }

  /**
   * Run feature `id` on the note types it lists nothing for, or not (the popover's foot). The
   * popover is drawn again from the answer (as stored: a refusal draws it as it was).
   * @param {string} id
   * @param {boolean} on
   */
  function switchUnlisted(id, on) {
    send("note-type", {id: id, action: "unlisted", on: on}, function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        send("note-type", {id: id, action: "list"}, function (listing) {
          if (listing && !listing.error && ntPopover && ntPopover.id === id) {
            drawNoteTypes(ntPopover.button, id, listing);
          }
        });
        return;
      }
      if (ntPopover && ntPopover.id === id) {
        drawNoteTypes(ntPopover.button, id, res);
      }
      if (noteType && noteType.id === id) {
        if (noteType.editing) {
          followSwitch();
        } else {
          reopenNoteType();
        }
      }
      // Already as asked: nothing was done, so there is nothing to say or take back.
      if (res.switched) {
        toast(res.switched, function () { undoNoteType(id, null, "", true); });
      }
    });
  }

  /**
   * What a row says under its name: how many of its values differ from the default now.
   * @param {{card: string, missing: boolean, differs: number}} row
   * @return {string}
   */
  function noteTypeRowNote(row) {
    if (row.missing) {
      return row.card ? t("Not in this note type", "Không có trong note type này") : t(
        "Not in this collection", "Không có trong bộ sưu tập này"
      );
    }
    if (!row.differs) {
      return t("Same as the default", "Giống mặc định");
    }
    return row.differs === 1 ? t(
      "1 value differs from the default", "1 giá trị khác mặc định"
    ) : t("{count} values differ from the default", "{count} giá trị khác mặc định",
      {count: row.differs});
  }

  /**
   * One icon button of a popover row, its name said by Omnia's own tooltip (a browser `title=`
   * is banned): drawn over the page where the pointer or focus is, so the list's scrolling box
   * cannot clip it.
   * @param {string} kind Its class: `omnia-nt-edit`, `-switch`, `-copy` or `-remove`.
   * @param {string} path Its icon (`NT_ICONS`).
   * @param {string} name What it does: its tooltip, and its aria-label unless the caller
   *     names it otherwise.
   * @param {function(!Element)} act What a press does, handed the button.
   * @return {!Element}
   */
  function rowAction(kind, path, name, act) {
    const button = el("button", "omnia-nt-act " + kind);
    button.type = "button";
    button.setAttribute("aria-label", name);
    button.appendChild(glyph(path));
    const tip = el("span", "omnia-nt-tip", name);
    tip.setAttribute("aria-hidden", "true");
    button.appendChild(tip);
    const place = function () {
      const box = button.getBoundingClientRect();
      tip.style.top = Math.round((box.top || 0) + (box.height || 0) + 6) + "px";
      tip.style.right = Math.max(8, Math.round(window.innerWidth - (box.right || 0))) + "px";
      tip.style.visibility = "";
    };
    button.addEventListener("mouseenter", place);
    button.addEventListener("focus", place);
    button.addEventListener("click", function (ev) {
      ev.stopPropagation();  // a button's own, not the row's view
      act(button);
    });
    return button;
  }

  /**
   * One note type or card in the popover: its name, how many values differ from the default,
   * and its icon buttons: Edit, On/Off, Copy to and ✕. A click on the row views it; one the
   * collection lacks can only be removed. A switched-off one (`enabled` false) is greyer. A note
   * type that is not stored itself (only cards of it are) is a heading, with no buttons.
   * @param {string} id The feature's id.
   * @param {{id: string, card: string, name: string, label: string, missing: boolean,
   *     differs: number, stored: boolean, enabled: boolean}} row
   * @return {!Element}
   */
  function noteTypeRow(id, row) {
    if (!row.stored) {
      const heading = el("div", "omnia-nt-group", row.name);
      heading.setAttribute("data-name", row.label);
      return heading;
    }
    const node = el("div", row.card ? "omnia-nt-row omnia-nt-row--card" : "omnia-nt-row");
    node.setAttribute("data-name", row.label);
    node.setAttribute("data-nt", row.id);
    if (row.missing) { node.setAttribute("data-missing", "true"); }
    const on = row.enabled !== false;
    if (!on) { node.setAttribute("data-off", "true"); }
    const text = el("div", "omnia-nt-row-text");
    text.appendChild(el("span", "omnia-nt-row-name", row.card || row.name));
    text.appendChild(el("span", "omnia-nt-row-note", noteTypeRowNote(row)));
    node.appendChild(text);
    const acts = el("div", "omnia-nt-acts");
    if (!row.missing) {
      acts.appendChild(rowAction("omnia-nt-edit", NT_ICONS.edit, t("Edit", "Sửa"), function () {
        closeNoteTypes();
        enterNoteType(id, row.id, row.card, true);
      }));
      const power = rowAction("omnia-nt-switch", NT_ICONS.power, on ? t(
        "On here: turn off", "Đang bật ở đây: tắt"
      ) : t("Off here: turn on", "Đang tắt ở đây: bật"), function () {
        switchNoteType(id, row);
      });
      // A toggle's name stays put; aria-pressed says its state (the tip says both).
      power.setAttribute("aria-label", t("On here", "Bật ở đây"));
      power.setAttribute("aria-pressed", String(on));
      acts.appendChild(power);
      const copy = rowAction("omnia-nt-copy", NT_ICONS.copy, t(
        "Copy to…", "Sao chép sang…"
      ), function () {
        // Drawn under the Note types button: the popover it sits in closes for it.
        const anchor = ntPopover ? ntPopover.button : noteTypeButton(id);
        closeNoteTypes();
        pressCopy(anchor, {id: id, noteTypeId: row.id, card: row.card, name: row.label});
      });
      copy.setAttribute("aria-haspopup", "dialog");
      acts.appendChild(copy);
      node.setAttribute("data-opens", "true");
      node.addEventListener("click", function () {
        closeNoteTypes();
        enterNoteType(id, row.id, row.card, false);
      });
    }
    acts.appendChild(rowAction("omnia-nt-remove", NT_ICONS.remove, t("Remove", "Gỡ"),
      function () { removeNoteType(id, row.id, row.card); }));
    node.appendChild(acts);
    return node;
  }

  /**
   * View or edit feature `id`'s settings for one note type: its form is saved first (the
   * defaults the note type's form starts from are what is stored), then the note type's page is
   * drawn.
   * @param {string} id
   * @param {string} noteTypeId
   * @param {string} card A card template's name, or "" for the note type itself.
   * @param {boolean} editing Edit mode, else view mode.
   */
  function enterNoteType(id, noteTypeId, card, editing) {
    if (noteType && noteTypeDirty()) {
      holdNoteType();
      return;
    }
    const open = function () {
      send("note-type", {id: id, action: "open", noteType: noteTypeId, card: card},
        function (payload) {
          if (!payload || payload.error) {
            if (payload && payload.error) { toast(payload.error); }
            return;
          }
          drawNoteType(id, payload, null, editing);
        });
    };
    if (config && config.id === id) {
      config.apply.flush(open);
    } else {
      open();
    }
  }

  /**
   * What a scope with nothing of its own reads: its note type's settings (a card under a note
   * type that has its own), else the default ones.
   * @param {!Object} scope The payload's `noteType` (`name`, `label`, `card`, `parent`).
   * @return {string}
   */
  function inherited(scope) {
    const name = scope.label || scope.name;
    return scope.card && scope.parent ? t(
      "{name} uses {parent}'s settings", "{name} dùng cài đặt của {parent}",
      {name: name, parent: scope.name}
    ) : t("{name} uses the default settings", "{name} dùng cài đặt mặc định", {name: name});
  }

  /** @return {string} What a read-only row (or page) says in edit mode: not a note type's own. */
  function sameForEvery() {
    return t("Same for every note type", "Giống nhau cho mọi note type");
  }

  /** @return {string} What a row of this computer's (`perMachine`) says in note-type mode. */
  function thisComputer() {
    return t("This computer, every note type", "Máy tính này, mọi note type");
  }

  /**
   * The values on screen a note type keeps: every setting but this computer's (`perMachine`),
   * which its page saves for the computer instead.
   * @param {!Object} open The note type open in a pane.
   * @return {!Object<string, *>}
   */
  function scopeValues(open) {
    const values = formValues(open.form);
    open.machine.forEach(function (key) { delete values[key]; });
    return values;
  }

  /**
   * Save this computer's settings (`perMachine`) changed on a note type's page, at once: they
   * are the computer's, so there is nothing for the note type's Save to keep.
   */
  function saveMachineRows() {
    const open = noteType;
    if (!open || !open.machine.length) {
      return;
    }
    const values = formValues(open.form);
    const changed = {};
    open.machine.forEach(function (key) {
      if (!sameValue(values[key], open.machineValues[key])) {
        changed[key] = values[key];
      }
    });
    if (!Object.keys(changed).length) {
      return;
    }
    Object.assign(open.machineValues, changed);
    send("save-config", {id: open.id, values: changed}, function (res) {
      if (res && res.error) {
        refuse(open.pane, res.error);
        return;
      }
      open.machineWritten = true;
      toast(t("Saved for this computer", "Đã lưu cho máy tính này"));
    });
  }

  /**
   * Make a row read-only, whatever its control: the control's root (`omnia-ctl`, which every
   * control of the kit has) is inert, so it takes no click, drag, key or focus, and it looks as
   * it always does. A switch that frees its dependent rows cannot free this one: that sets its
   * row's holder, this the control itself.
   * @param {!Element} row
   */
  function readOnly(row) {
    // Every control of the row: a second number on it (`inline_with`) is a control of its own.
    row.querySelectorAll(".omnia-ctl").forEach(function (control) {
      control.inert = true;
    });
  }

  /**
   * Make the page of the feature's own under its form (if it has one) read-only, or not: it
   * keeps the feature's settings, saved as they change, so it is the same for every note type.
   * @param {!Element} pane
   * @param {boolean} locked
   * @param {boolean} noted Say so above it (edit mode).
   */
  function lockPage(pane, locked, noted) {
    const frame = pane.querySelector(".omnia-embed-fit");
    if (!frame || !frame.parentNode) {
      return;
    }
    frame.inert = locked;
    const note = pane.querySelector(".omnia-nt-page-note");
    if (note) {
      note.parentNode.removeChild(note);
    }
    if (locked && noted) {
      frame.parentNode.insertBefore(
        el("p", "omnia-nt-same omnia-nt-page-note", sameForEvery()), frame
      );
    }
  }

  /**
   * Draw the note type's page in feature `id`'s pane, and put the pane in note-type mode.
   * @param {string} id
   * @param {!Object} payload What Python sent: the form's fields (each `overridable` or not),
   *     `defaults`, `owned`, `noteType`, `stored` and `changed`.
   * @param {?string} loaded The values the form opened with (a reset row keeps them), or null
   *     to take them from this form.
   * @param {boolean} editing Edit mode (the overridable rows take input), else view mode.
   */
  function drawNoteType(id, payload, loaded, editing) {
    const pane = paneOf(id);
    const container = pane ? pane.querySelector(".omnia-nt-fields") : null;
    const banner = pane ? pane.querySelector(".omnia-nt-banner") : null;
    if (!container || !banner) {
      return;
    }
    closeGuide(pane);
    closeCopy();
    if (noteType && noteType.pane !== pane) {
      leaveNoteType();
    } else if (noteType && noteType.preview) {
      noteType.preview.stop();  // drawn again, with the form
    }
    const fields = payload.fields || [];
    // Drawn again on the same pane: this computer's settings it already saved still count.
    const written = !!noteType && noteType.pane === pane && noteType.machineWritten;
    // A form of its own, not one of the page's (nested): nothing saves it as it changes.
    const form = buildForm(container, fields, true);
    const machine = fields.filter(function (field) { return field.perMachine; })
      .map(function (field) { return field.key; });
    const shown = formValues(form);
    noteType = {
      id: id, pane: pane, container: container, banner: banner, form: form, payload: payload,
      noteTypeId: payload.noteType.id, card: payload.noteType.card || "",
      name: payload.noteType.label || payload.noteType.name,
      preview: attachPreview(id, container, form), editing: editing,
      machine: machine, machineWritten: written,
      machineValues: machine.reduce(function (kept, key) {
        kept[key] = shown[key];
        return kept;
      }, {}),
    };
    noteType.loaded = loaded === null ? JSON.stringify(scopeValues(noteType)) : loaded;
    // The preview just drawn above this form is the note type's: it stays on screen while the
    // feature's own steps aside (note-types.css).
    const hero = container.previousElementSibling;
    if (noteType.preview && hero && hero.classList.contains("omnia-hero")) {
      hero.setAttribute("data-nt-preview", "true");
    }
    fields.forEach(function (field) {
      const row = rowOf(container, field.key);
      const label = row ? row.querySelector(".omnia-field-label") : null;
      if (!label) {
        return;
      }
      if (field.perMachine) {
        // This computer's: it takes input in either mode and saves as it changes.
        label.appendChild(el("span", "omnia-nt-same omnia-nt-machine", thisComputer()));
        return;
      }
      if (!editing || !field.overridable) {
        readOnly(row);
      }
      if (!field.overridable) {
        // Shared by every note type: read-only here, with a way to where it is changed.
        if (editing) {
          label.appendChild(el("span", "omnia-nt-same", sameForEvery()));
        }
        label.appendChild(changeShared(pane, field.key));
        return;
      }
      if (!editing) {
        return;
      }
      const reset = el("button", "omnia-nt-reset", t("Reset to default", "Đặt lại mặc định"));
      reset.type = "button";
      reset.addEventListener("click", function () { resetNoteTypeRow(field.key); });
      label.appendChild(reset);
    });
    lockPage(pane, true, editing);
    pane.setAttribute("data-nt", editing ? "edit" : "view");
    container.hidden = false;
    banner.hidden = false;
    banner.querySelector(".omnia-nt-editing").textContent = editing ? t(
      "Editing for {name}", "Đang chỉnh cho {name}", {name: noteType.name}
    ) : payload.stored ? t("Viewing {name}", "Đang xem {name}", {name: noteType.name})
      : inherited(payload.noteType);
    // A scope with nothing of its own yet is customised; one stored is edited.
    banner.querySelector(".omnia-nt-start-edit").textContent = payload.stored
      ? t("Edit", "Sửa") : t("Customise", "Tùy chỉnh");
    const save = banner.querySelector(".omnia-nt-save");
    save.textContent = noteType.card ? t("Save for this card", "Lưu cho thẻ này") : t(
      "Save for this note type", "Lưu cho note type này"
    );
    save.hidden = !editing;
    banner.querySelector(".omnia-nt-discard").hidden = !editing;
    showOffNote(banner, payload);
    banner.querySelector(".omnia-nt-start-edit").hidden = editing;
    refuse(pane, "");
    followNoteType();
  }

  /**
   * Say on the banner whether the page's scope is switched off. One off keeps its settings
   * (they are edited as ever); the feature skips its cards.
   * @param {!Element} banner
   * @param {{noteType: {enabled: boolean}}} payload
   */
  function showOffNote(banner, payload) {
    const off = banner.querySelector(".omnia-nt-off");
    if (off) {
      off.hidden = payload.noteType.enabled !== false;
    }
  }

  /**
   * @param {!Element} container
   * @param {string} key
   * @return {?Element} The row of setting `key` in a form.
   */
  function rowOf(container, key) {
    return Array.prototype.filter.call(
      container.querySelectorAll(".omnia-field"),
      function (row) { return row.getAttribute("data-key") === key; }
    )[0] || null;
  }

  /**
   * Whether two settings' values are the same, numbers within a rounding error.
   * @param {*} left
   * @param {*} right
   * @return {boolean}
   */
  function sameValue(left, right) {
    if (typeof left === "number" && typeof right === "number") {
      return Math.abs(left - right) < 1e-9;
    }
    return JSON.stringify(left) === JSON.stringify(right);
  }

  /** @return {boolean} Whether the note type's form holds a change not saved yet. */
  function noteTypeDirty() {
    return !!noteType && JSON.stringify(scopeValues(noteType)) !== noteType.loaded;
  }

  /** Mark each row that differs from the default, and offer Save and Discard on a change. */
  function followNoteType() {
    if (!noteType) {
      return;
    }
    const values = formValues(noteType.form);
    const owned = noteType.payload.owned || {};
    const defaults = noteType.payload.defaults || {};
    Object.keys(owned).forEach(function (key) {
      const row = rowOf(noteType.container, key);
      if (!row) {
        return;
      }
      const differs = owned[key].some(function (each) {
        return !sameValue(values[each], defaults[each]);
      });
      if (differs) {
        row.setAttribute("data-overridden", "true");
      } else {
        row.removeAttribute("data-overridden");
      }
    });
    saveMachineRows();
    const dirty = noteTypeDirty();
    // One not saved yet can be saved as it is: that pins the defaults it shows.
    noteType.banner.querySelector(".omnia-nt-save").disabled = !savable(dirty);
    noteType.banner.querySelector(".omnia-nt-discard").disabled = !dirty;
  }

  /**
   * @param {boolean} dirty Whether the form holds a change not saved yet.
   * @return {boolean} Whether Save has something to keep: a change, or a scope not stored yet.
   */
  function savable(dirty) {
    return !!noteType && noteType.editing && (dirty || !noteType.payload.stored);
  }

  /**
   * Put one row back to the feature's value: the form is drawn again from what is on screen,
   * without that row's settings. Nothing is saved until Save.
   * @param {string} key The row's setting.
   */
  function resetNoteTypeRow(key) {
    const open = noteType;
    if (!open) {
      return;
    }
    const working = scopeValues(open);
    (open.payload.owned[key] || [key]).forEach(function (each) { delete working[each]; });
    send("note-type", {id: open.id, action: "render", noteType: open.noteTypeId,
                       card: open.card, values: working}, function (payload) {
      if (payload && !payload.error && noteType === open) {
        drawNoteType(open.id, payload, open.loaded, true);
      }
    });
  }

  /** Keep a full copy of the values on screen for the note type or card being edited. */
  function saveNoteType() {
    const open = noteType;
    if (!open || !savable(noteTypeDirty())) {
      return;
    }
    send("note-type", {id: open.id, action: "save", noteType: open.noteTypeId,
                       card: open.card, values: scopeValues(open)}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        refuse(open.pane, res.error);
        return;
      }
      setNoteTypeCount(open.id, res.count);
      toast(t("Saved for {name}", "Đã lưu cho {name}", {name: res.saved}), function () {
        undoNoteType(open.id, open.noteTypeId, open.card);
      });
      if (noteType === open) {
        reopenNoteType(true);
      }
    });
  }

  /**
   * Draw the note type's page again from what is stored (Discard, after a save, after an Undo).
   * @param {boolean=} editing In edit mode, else view mode; the mode it is in when not given.
   */
  function reopenNoteType(editing) {
    const open = noteType;
    if (!open) {
      return;
    }
    const mode = editing === undefined ? open.editing : editing;
    send("note-type", {id: open.id, action: "open", noteType: open.noteTypeId, card: open.card},
      function (payload) {
        if (payload && !payload.error && noteType === open) {
          drawNoteType(open.id, payload, null, mode);
        }
      });
  }

  /**
   * Take the last note-type save (or removal) back, and draw what is stored now. The back of a
   * switch keeps a page being edited, as the switch did: only its banner follows.
   * @param {string} id
   * @param {?string} noteTypeId The scope it changed; null: every page of the feature (the
   *     foot's "Run on other note types").
   * @param {string} card
   * @param {boolean=} switched It took a switch back.
   */
  function undoNoteType(id, noteTypeId, card, switched) {
    send("undo-config", {}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        toast(res.error);
        return;
      }
      send("note-type", {id: id, action: "list"}, function (listing) {
        if (listing && !listing.error) {
          setNoteTypeCount(id, listing.count);
          if (ntPopover && ntPopover.id === id) {
            drawNoteTypes(ntPopover.button, id, listing);
          }
        }
      });
      if (noteType && noteType.id === id && (noteTypeId === null ||
          (noteType.noteTypeId === noteTypeId && (!card || noteType.card === card)))) {
        if (switched && noteType.editing) {
          followSwitch();
        } else {
          reopenNoteType();
        }
      }
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /**
   * Drop a note type's or a card's own settings (✕ in the popover); it reads the default
   * again. A note type's go with its cards'.
   * @param {string} id
   * @param {string} noteTypeId
   * @param {string} card
   */
  function removeNoteType(id, noteTypeId, card) {
    send("note-type", {id: id, action: "remove", noteType: noteTypeId, card: card},
      function (res) {
        if (!res || res.error) {
          if (res && res.error) { toast(res.error); }
          return;
        }
        setNoteTypeCount(id, res.count);
        if (noteType && noteType.id === id && noteType.noteTypeId === noteTypeId &&
            (!card || noteType.card === card)) {
          leaveNoteType();
        }
        if (ntPopover && ntPopover.id === id) {
          drawNoteTypes(ntPopover.button, id, res);
        }
        toast(t(
          "{name}'s own settings removed", "Đã gỡ cài đặt riêng của {name}", {name: res.removed}
        ), function () { undoNoteType(id, noteTypeId, card); });
      });
  }

  /**
   * Switch a note type's or a card's settings on or off (On/Off in the popover): off, they are
   * kept but the feature does not run on its cards. The popover and an open page of it viewed
   * are drawn again; a page being edited keeps its form, and only its banner follows.
   * @param {string} id
   * @param {{id: string, card: string, enabled: boolean}} row
   */
  function switchNoteType(id, row) {
    send("note-type", {id: id, action: "enable", noteType: row.id, card: row.card,
                       on: row.enabled === false}, function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        return;
      }
      setNoteTypeCount(id, res.count);
      if (ntPopover && ntPopover.id === id) {
        drawNoteTypes(ntPopover.button, id, res);
      }
      if (noteType && noteType.id === id && noteType.noteTypeId === row.id &&
          (!row.card || noteType.card === row.card)) {
        if (noteType.editing) {
          followSwitch();
        } else {
          reopenNoteType();
        }
      }
      toast(res.switched, function () { undoNoteType(id, row.id, row.card, true); });
    });
  }

  /**
   * The open page is being edited and one of its scopes was switched: its form is not drawn
   * again (the edits on screen are not saved yet), only its switch is read and shown.
   */
  function followSwitch() {
    const open = noteType;
    send("note-type", {id: open.id, action: "open", noteType: open.noteTypeId, card: open.card},
      function (payload) {
        if (payload && !payload.error && noteType === open) {
          open.payload.noteType.enabled = payload.noteType.enabled;
          showOffNote(open.banner, open.payload);
        }
      });
  }

  /** Close the Copy to… popover, if one is open. */
  function closeCopy() {
    if (!ntCopy) {
      return;
    }
    const open = ntCopy;
    ntCopy = null;
    open.layer.hide();
    open.button.setAttribute("aria-expanded", "false");
  }

  /**
   * Copy to… was pressed on a row: the popover of where that scope's settings can go, under
   * `button` (toggled).
   * @param {!Element} button What the popover opens under.
   * @param {{id: string, noteTypeId: string, card: string, name: string}} source The row's
   *     feature, note type, card and label.
   */
  function pressCopy(button, source) {
    if (ntCopy) {
      closeCopy();
      return;
    }
    send("note-type", {id: source.id, action: "targets", noteType: source.noteTypeId,
                       card: source.card}, function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        return;
      }
      drawCopy(button, source, res.targets || []);
    });
  }

  /**
   * Draw the Copy to… popover under `button`.
   * @param {!Element} button
   * @param {!Object} open The source (`pressCopy`).
   * @param {!Array<{id: string, card: string, label: string, stored: boolean}>} targets
   */
  function drawCopy(button, open, targets) {
    closeCopy();
    const layer = new OmniaPopupLayer("omnia-nt-layer", button, button, closeCopy);
    ntCopy = {button: button, layer: layer};
    layer.show(closeCopy);
    button.setAttribute("aria-expanded", "true");
    const box = el("div", "omnia-nt-pop omnia-nt-copy-pop");
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", t("Copy to", "Sao chép sang"));
    box.appendChild(el("div", "omnia-nt-pop-title", t(
      "Copy {name}'s settings to…", "Sao chép cài đặt của {name} sang…", {name: open.name}
    )));
    const list = el("div", "omnia-nt-list");
    if (targets.length > 6) {
      const search = document.createElement("input");
      search.type = "search";
      search.className = "omnia-input omnia-nt-search";
      search.placeholder = t("Search…", "Tìm kiếm…");
      search.setAttribute("aria-label", t("Search", "Tìm kiếm"));
      search.addEventListener("input", function () {
        const needle = search.value.trim().toLowerCase();
        Array.prototype.forEach.call(list.children, function (row) {
          row.hidden = !!needle &&
            String(row.getAttribute("data-name") || "").toLowerCase().indexOf(needle) < 0;
        });
      });
      box.appendChild(search);
    }
    targets.forEach(function (target) { list.appendChild(copyRow(open, target)); });
    if (!targets.length) {
      list.appendChild(el("p", "omnia-nt-empty", t(
        "No other note type or card to copy to.", "Không có note type hoặc thẻ nào khác."
      )));
    }
    box.appendChild(list);
    layer.element.appendChild(box);
    layer.place(box);
  }

  /**
   * One place to copy to: its name, and whether it has settings of its own (a copy replaces
   * them, so a click asks first).
   * @param {!Object} open The source.
   * @param {{id: string, card: string, label: string, stored: boolean}} target
   * @return {!Element}
   */
  function copyRow(open, target) {
    const node = el("div", target.card ? "omnia-nt-row omnia-nt-row--card" : "omnia-nt-row");
    node.setAttribute("data-name", target.label);
    node.setAttribute("data-opens", "true");
    const text = el("div", "omnia-nt-row-text");
    text.appendChild(el("span", "omnia-nt-row-name", target.label));
    text.appendChild(el("span", "omnia-nt-row-note", target.stored ? t(
      "Has its own settings: a copy replaces them", "Đã có cài đặt riêng: sao chép sẽ thay thế"
    ) : t("Uses the default now", "Đang dùng mặc định")));
    node.appendChild(text);
    // A button to the keyboard too: reached with Tab, picked with Enter or Space.
    node.setAttribute("role", "button");
    node.setAttribute("tabindex", "0");
    const pick = function () {
      if (node.getAttribute("data-asking") === "true") {
        return;
      }
      if (target.stored) {
        askReplace(node, open, target);
      } else {
        copyNoteType(open, target, false, node);
      }
    };
    node.addEventListener("click", pick);
    node.addEventListener("keydown", function (ev) {
      // Only the row's own key: Enter on its Replace or Cancel is theirs.
      if (ev.target === node && (ev.key === "Enter" || ev.key === " ")) {
        ev.preventDefault();
        pick();
      }
    });
    return node;
  }

  /**
   * Turn a row into the question "Replace …'s own settings?", with Replace and Cancel.
   * @param {!Element} node
   * @param {!Object} open
   * @param {{id: string, card: string, label: string}} target
   */
  function askReplace(node, open, target) {
    node.setAttribute("data-asking", "true");
    const kept = Array.prototype.slice.call(node.children);
    node.textContent = "";
    const text = el("div", "omnia-nt-row-text");
    text.appendChild(el("span", "omnia-nt-row-name omnia-nt-replace-question", t(
      "{name} already has its own settings. Replace them?",
      "{name} đã có cài đặt riêng. Thay thế chúng?", {name: target.label}
    )));
    node.appendChild(text);
    const yes = el("button", "omnia-btn omnia-btn-primary omnia-nt-replace", t(
      "Replace", "Thay thế"
    ));
    yes.type = "button";
    yes.addEventListener("click", function (ev) {
      ev.stopPropagation();
      copyNoteType(open, target, true, node);
    });
    const no = el("button", "omnia-btn omnia-nt-replace-cancel", t("Cancel", "Hủy"));
    no.type = "button";
    no.addEventListener("click", function (ev) {
      ev.stopPropagation();
      node.textContent = "";
      kept.forEach(function (child) { node.appendChild(child); });
      node.removeAttribute("data-asking");
    });
    node.appendChild(yes);
    node.appendChild(no);
    yes.focus();
  }

  /**
   * Copy the source scope's stored settings onto `target`.
   * @param {!Object} open
   * @param {{id: string, card: string, label: string}} target
   * @param {boolean} replace Replace the target's own settings (the learner said so).
   * @param {!Element} node The target's row, asked on when it turns out to have its own.
   */
  function copyNoteType(open, target, replace, node) {
    send("note-type", {id: open.id, action: "copy", noteType: open.noteTypeId, card: open.card,
                       to: {noteType: target.id, card: target.card}, replace: replace},
      function (res) {
        if (!res) {
          return;
        }
        if (res.error) {
          toast(res.error);
          return;
        }
        if (res.exists) {
          askReplace(node, open, target);
          return;
        }
        closeCopy();
        setNoteTypeCount(open.id, res.count);
        const missing = res.missingFields || [];
        const said = missing.length ? t(
          "Copied to {name}. Pick {fields} there: it has no such field.",
          "Đã sao chép sang {name}. Hãy chọn lại {fields} ở đó: nó không có trường này.",
          {name: res.copied, fields: missing.join(", ")}
        ) : t("Copied to {name}", "Đã sao chép sang {name}", {name: res.copied});
        toast(said, function () { undoNoteType(open.id, target.id, target.card); });
      });
  }

  /** Say that the note type's changes must be saved or discarded first. */
  function holdNoteType() {
    toast(t(
      "Save or discard your changes for {name} first.",
      "Hãy lưu hoặc bỏ thay đổi cho {name} trước.",
      {name: noteType ? noteType.name : ""}
    ));
  }

  /**
   * A link from a shared row (not a note type's own) to the same row on the feature's own form,
   * where it is changed for every note type: note-type mode is left (unless it holds changes
   * not saved yet) and the row is scrolled to and marked for a moment.
   * @param {!Element} pane
   * @param {string} key
   * @return {!Element}
   */
  function changeShared(pane, key) {
    const link = el("button", "omnia-nt-change-shared",
      t("Change it for every note type \u203a", "Đổi cho mọi note type \u203a"));
    link.type = "button";
    link.addEventListener("click", function () {
      if (noteTypeDirty()) {
        holdNoteType();
        return;
      }
      leaveNoteType();
      // The note type's form is emptied on leaving, so the one row left is the feature's own.
      const row = pane.querySelector(".omnia-field[data-key='" + key + "']");
      if (row) {
        row.scrollIntoView({block: "center"});
        row.classList.add("omnia-nt-found");
        setTimeout(function () { row.classList.remove("omnia-nt-found"); }, 1600);
      }
    });
    return link;
  }

  /** Leave note-type mode, whatever it holds: the feature's own form is back on screen. */
  function leaveNoteType() {
    closeNoteTypes();
    closeCopy();
    if (!noteType) {
      return;
    }
    const open = noteType;
    noteType = null;
    if (open.preview) {
      open.preview.stop();
    }
    lockPage(open.pane, false, false);
    open.pane.removeAttribute("data-nt");
    open.container.textContent = "";
    open.container.hidden = true;
    open.banner.hidden = true;
    refuse(open.pane, "");
    if (open.machineWritten) {
      // The feature's own form still shows what this computer had: drawn again as stored.
      send("open-pane", {id: open.id}, function (payload) {
        if (payload && payload.fields && config && config.id === open.id) {
          openForm(open.id, payload);
        }
      });
    }
  }

  /**
   * Whether going to view `id` must wait: the note type's form holds changes not saved yet.
   * It says so, and the pane stays.
   * @param {string} id
   * @return {boolean}
   */
  function noteTypeHeld(id) {
    if (!noteTypeDirty()) {
      return false;
    }
    holdNoteType();
    return true;
  }

  document.querySelectorAll(".omnia-nt-button").forEach(function (button) {
    button.addEventListener("click", function () { pressNoteTypes(button); });
  });
  document.querySelectorAll(".omnia-nt-banner").forEach(function (banner) {
    banner.querySelector(".omnia-nt-save").addEventListener("click", saveNoteType);
    banner.querySelector(".omnia-nt-discard").addEventListener("click", function () {
      reopenNoteType(false);
    });
    banner.querySelector(".omnia-nt-start-edit").addEventListener("click", function () {
      if (noteType && !noteType.editing) {
        drawNoteType(noteType.id, noteType.payload, null, true);
      }
    });
    banner.querySelector(".omnia-nt-back").addEventListener("click", function () {
      if (noteTypeDirty()) {
        holdNoteType();
        return;
      }
      leaveNoteType();
    });
  });
  document.querySelectorAll(".omnia-nt-fields").forEach(function (container) {
    ["input", "change", "click", "keyup", "mouseup"].forEach(function (type) {
      container.addEventListener(type, followNoteType);
    });
  });
  // Before the page's own keys: Escape closes the popover (not the pane), and Ctrl+S / ⌘S
  // saves the note type being edited.
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && (ntPopover || ntCopy)) {
      if (!closeOpenDropdown()) {
        closeNoteTypes();
        closeCopy();
      }
      ev.preventDefault();
      ev.stopPropagation();
      return;
    }
    const save = (ev.ctrlKey || ev.metaKey) && !ev.altKey &&
      String(ev.key || "").toLowerCase() === "s";
    if (save && noteType) {
      ev.preventDefault();
      saveNoteType();
    }
  }, true);
