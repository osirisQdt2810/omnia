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
   * (`omnia-embed-fit`). Neither mode ever writes the feature's own settings, with two exceptions,
   * which take input in both modes and save as they change (`savedOutside`): a row that belongs
   * to this computer (`perMachine`, the microphone), "This computer, every note type", and a
   * model picker every note type shares, "Every note type": a model just downloaded is picked
   * where it is missed.
   *
   * Each row of the popover has icon buttons, named by Omnia's own tooltip on hover or focus
   * (the kit's `omniaRowAction`, gui/shell/kit/web/row-action.js): Edit, On/Off, Copy to and ✕
   * (remove). On/Off switches the scope (`note-type` `enable`): one switched off keeps its
   * settings but the feature does not run on its cards; its row is greyer, and its page's banner
   * says so. Copy to opens the kit's popover (`OmniaCopyPicker`, copy-picker.js) of every other
   * note type and card (`note-type` `targets`); picking one copies the row's stored settings onto
   * it (`copy`), with Undo in the toast. One that has settings of its own already asks first
   * ("Replace …?") and is replaced only on Replace. A switch at the popover's foot, "Run on other note types"
   * (`note-type` `unlisted`), says whether the feature runs on the note types it lists nothing
   * for: off, it runs only on the ones listed (and their cards), with Undo in the toast.
   *
   * While it is edited, each change is saved as the feature's own form saves (05-apply's
   * `autoApply`): half a second after the last one (Ctrl+S / ⌘S at once), a full copy of the
   * values on screen, with Undo in the toast and a refusal said under the pane's header. There
   * is no Save button: a scope not stored yet is stored by its first change, and Reset to
   * default is a change like any other. Back to default leaves the mode; leaving it, the pane
   * or the language first saves what was still waiting (`noteTypeHeld`). A feature that keeps a
   * page of its own for its note types (Memory Stages) has no button: that page lists them.
   */

  // The note type open in a pane: the feature's id, its pane, the note type, the payload the
  // form was drawn from, the form, its preview, whether it is being edited (else viewed), the
  // values last saved (or opened with), and while edited what saves it as it changes.
  let noteType = null;
  // The open popover of a Note types button: the button, the feature's id, its popup layer.
  let ntPopover = null;
  // The open Copy to… popover (the kit's OmniaCopyPicker).
  let ntCopy = null;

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
   * The Note types button was pressed: the popover (toggled).
   * @param {!Element} button
   */
  function pressNoteTypes(button) {
    const id = button.getAttribute("data-id");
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
    const info = omniaRowAction("omnia-nt-info", OMNIA_ROW_ICONS.info, t(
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
      acts.appendChild(omniaRowAction("omnia-nt-edit", OMNIA_ROW_ICONS.edit, t("Edit", "Sửa"),
        function () {
          closeNoteTypes();
          enterNoteType(id, row.id, row.card, true);
        }));
      const power = omniaRowAction("omnia-nt-switch", OMNIA_ROW_ICONS.power, on ? t(
        "On here: turn off", "Đang bật ở đây: tắt"
      ) : t("Off here: turn on", "Đang tắt ở đây: bật"), function () {
        switchNoteType(id, row);
      });
      // A toggle's name stays put; aria-pressed says its state (the tip says both).
      power.setAttribute("aria-label", t("On here", "Bật ở đây"));
      power.setAttribute("aria-pressed", String(on));
      acts.appendChild(power);
      const copy = omniaRowAction("omnia-nt-copy", OMNIA_ROW_ICONS.copy, t(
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
    acts.appendChild(omniaRowAction("omnia-nt-remove", OMNIA_ROW_ICONS.remove,
      t("Remove", "Gỡ"), function () { removeNoteType(id, row.id, row.card); }));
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
    flushNoteType();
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
   * The settings of a row that is not the note type's own and still takes input here: this
   * computer's (`perMachine`), or a model picker every note type shares.
   * @param {!Object} field The field payload.
   * @return {!Array<string>} Its settings' keys (none: an ordinary row).
   */
  function savedOutside(field) {
    if (field.perMachine) {
      return [field.key];
    }
    if (field.control !== "model_source" || field.overridable) {
      return [];
    }
    return [field.key, field.providerKey, field.modeKey].filter(Boolean);
  }

  /**
   * The values on screen a note type keeps: every setting but those saved outside it
   * (`savedOutside`), which its page saves for the computer or for every note type.
   * @param {!Object} open The note type open in a pane.
   * @return {!Object<string, *>}
   */
  function scopeValues(open) {
    const values = formValues(open.form);
    open.machine.forEach(function (key) { delete values[key]; });
    return values;
  }

  /**
   * Save the settings kept outside the note type (`savedOutside`) that changed on its page, at
   * once: there is nothing for the note type's Save to keep.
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
      toast(Object.keys(changed).every(function (key) { return open.computers.indexOf(key) >= 0; })
        ? t("Saved for this computer", "Đã lưu cho máy tính này")
        : t("Saved for every note type", "Đã lưu cho mọi note type"));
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
    } else if (noteType) {
      stopSaving(noteType);  // drawn again, with the form; what it saves from is new
      if (noteType.preview) {
        noteType.preview.stop();
      }
    }
    const fields = payload.fields || [];
    // Drawn again on the same pane: this computer's settings it already saved still count.
    const written = !!noteType && noteType.pane === pane && noteType.machineWritten;
    // A form of its own, not one of the page's (nested): nothing saves it as it changes.
    const form = buildForm(container, fields, true);
    const machine = [].concat.apply([], fields.map(savedOutside));
    const shown = formValues(form);
    noteType = {
      id: id, pane: pane, container: container, banner: banner, form: form, payload: payload,
      noteTypeId: payload.noteType.id, card: payload.noteType.card || "",
      name: payload.noteType.label || payload.noteType.name,
      preview: attachPreview(id, container, form), editing: editing,
      machine: machine, machineWritten: written,
      computers: fields.filter(function (field) { return field.perMachine; })
        .map(function (field) { return field.key; }),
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
      if (savedOutside(field).length) {
        // This computer's, or every note type's model: input in either mode, saved as it changes.
        label.appendChild(el("span", "omnia-nt-same omnia-nt-machine",
          field.perMachine ? thisComputer() : t("Every note type", "Mọi note type")));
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
    showOffNote(banner, payload);
    banner.querySelector(".omnia-nt-start-edit").hidden = editing;
    refuse(pane, "");
    if (editing) {
      noteType.apply = saveAsItChanges(noteType);
    }
    followNoteType();
  }

  /**
   * Keep the note type or card being edited saved as it changes (05-apply's `autoApply`):
   * its values on screen, this computer's rows aside, from what it was last saved with.
   * @param {!Object} open The note type open in a pane, in edit mode.
   * @return {!Object} The applier.
   */
  function saveAsItChanges(open) {
    return autoApply(open.form, {
      values: function () { return scopeValues(open); },
      since: open.loaded,
      save: function (values, done) {
        send("note-type", {id: open.id, action: "save", noteType: open.noteTypeId,
                           card: open.card, values: values}, function (res) {
          if (!res || res.error) {
            done((res && res.error) || t("Not saved.", "Chưa lưu."));
            return;
          }
          setNoteTypeCount(open.id, res.count);
          open.payload.stored = true;
          open.savedAs = res.saved;
          done("");
        });
      },
      saved: function (before, after) {
        open.loaded = JSON.stringify(after);
        refuse(open.pane, "");
        toast(t("Saved for {name}", "Đã lưu cho {name}", {name: open.savedAs || open.name}),
          function () { undoNoteType(open.id, open.noteTypeId, open.card); });
      },
      refused: function (reason) {
        refuse(open.pane, reason);
      },
    });
  }

  /**
   * Stop saving `open` as it changes (it is drawn again, or left).
   * @param {!Object} open
   */
  function stopSaving(open) {
    if (open.apply) {
      open.apply.stop();
      open.apply = null;
    }
  }

  /** Save now what the note type being edited still waits to save (none: nothing). */
  function flushNoteType() {
    if (noteType && noteType.apply) {
      noteType.apply.flush();
    }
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

  /** Mark each row that differs from the default, and save this computer's rows. */
  function followNoteType() {
    if (!noteType) {
      return;
    }
    const values = formValues(noteType.form);
    const owned = noteType.payload.owned || {};
    const defaults = noteType.payload.defaults || {};
    // One scan of the form for every owned row, not one scan per row (this fires on every
    // input/change/click/keyup/mouseup — a form with many rows was doing one querySelectorAll
    // per owned key per event).
    const byKey = Object.create(null);
    noteType.container.querySelectorAll(".omnia-field").forEach(function (row) {
      byKey[row.getAttribute("data-key")] = row;
    });
    Object.keys(owned).forEach(function (key) {
      const row = byKey[key];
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
  }

  /**
   * Put one row back to the feature's value: the form is drawn again from what is on screen,
   * without that row's settings, and saved as any change is.
   * @param {string} key The row's setting.
   */
  function resetNoteTypeRow(key) {
    const open = noteType;
    if (!open) {
      return;
    }
    const working = scopeValues(open);
    (open.payload.owned[key] || [key]).forEach(function (each) { delete working[each]; });
    // Drawn again on the view it was reset from ("On the answer"); its sub-tab is remembered.
    const shown = shownViews(open.form);
    send("note-type", {id: open.id, action: "render", noteType: open.noteTypeId,
                       card: open.card, values: working}, function (payload) {
      if (payload && !payload.error && noteType === open) {
        drawNoteType(open.id, payload, open.loaded, true);
        showViews(noteType.form, shown);
        noteType.apply.poke();  // the reset row differs from what was saved
      }
    });
  }

  /**
   * Draw the note type's page again from what is stored (after an Undo, a switch viewed).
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
   * again (a change may still wait to be saved), only its switch is read and shown.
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
    if (ntCopy) {
      ntCopy.close();
    }
  }

  /**
   * Copy to… was pressed on a row: the kit's popover of where that scope's settings can go,
   * under `button` (toggled).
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
      closeCopy();
      const picker = new OmniaCopyPicker(button, {
        title: t("Copy {name}'s settings to…", "Sao chép cài đặt của {name} sang…",
          {name: source.name}),
        targets: res.targets || [],
        words: {
          dialog: t("Copy to", "Sao chép sang"),
          search: t("Search…", "Tìm kiếm…"),
          searchLabel: t("Search", "Tìm kiếm"),
          empty: t("No other note type or card to copy to.",
            "Không có note type hoặc thẻ nào khác."),
          stored: t("Has its own settings: a copy replaces them",
            "Đã có cài đặt riêng: sao chép sẽ thay thế"),
          fresh: t("Uses the default now", "Đang dùng mặc định"),
          ask: function (label) {
            return t("{name} already has its own settings. Replace them?",
              "{name} đã có cài đặt riêng. Thay thế chúng?", {name: label});
          },
          replace: t("Replace", "Thay thế"),
          cancel: t("Cancel", "Hủy"),
        },
        copy: function (target, replace, shown) { copyNoteType(source, target, replace, shown); },
        onClose: function () {
          if (ntCopy === picker) { ntCopy = null; }
        },
      });
      ntCopy = picker;
    });
  }

  /**
   * Copy the source scope's stored settings onto `target`.
   * @param {!Object} open The source (`pressCopy`).
   * @param {{id: string, card: string, label: string}} target
   * @param {boolean} replace Replace the target's own settings (the learner said so).
   * @param {!OmniaCopyPicker} shown The picker, asked on when the target turns out to have its
   *     own.
   */
  function copyNoteType(open, target, replace, shown) {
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
          shown.ask(target);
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

  /**
   * A link from a shared row (not a note type's own) to the same row on the feature's own form,
   * where it is changed for every note type: note-type mode is left (what still waits to be
   * saved is saved first) and the row is scrolled to and marked for a moment.
   * @param {!Element} pane
   * @param {string} key
   * @return {!Element}
   */
  function changeShared(pane, key) {
    const link = el("button", "omnia-nt-change-shared",
      t("Change it for every note type \u203a", "Đổi cho mọi note type \u203a"));
    link.type = "button";
    link.addEventListener("click", function () {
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
    if (open.apply) {
      open.apply.flush();  // what still waited is saved; its answer still comes back
    }
    stopSaving(open);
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
   * Whether going to view `id` must wait: never, as a note type's form saves as it changes;
   * what still waits to be saved is saved now.
   * @param {string} id
   * @return {boolean}
   */
  function noteTypeHeld(id) {
    flushNoteType();
    return false;
  }

  document.querySelectorAll(".omnia-nt-button").forEach(function (button) {
    button.addEventListener("click", function () { pressNoteTypes(button); });
  });
  document.querySelectorAll(".omnia-nt-banner").forEach(function (banner) {
    banner.querySelector(".omnia-nt-start-edit").addEventListener("click", function () {
      if (noteType && !noteType.editing) {
        drawNoteType(noteType.id, noteType.payload, null, true);
      }
    });
    banner.querySelector(".omnia-nt-back").addEventListener("click", leaveNoteType);
  });
  // Document-wide, like the feature form's own poke (05-apply.js): a model row's cascading
  // menu (OmniaModelMenu) draws its open levels in a popup layer on document.body, never
  // inside this container, so a pick there would otherwise bubble past it and leave its mark
  // unshown until some other row's event caught the form up. `followNoteType` itself does
  // nothing while no note type is open.
  ["input", "change", "click", "keyup", "mouseup"].forEach(function (type) {
    document.addEventListener(type, followNoteType);
  });
  // Before the page's own keys: Escape closes the popover (not the pane), and Ctrl+S / ⌘S
  // saves the note type being edited at once.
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
      flushNoteType();
    }
  }, true);
