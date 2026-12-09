  /**
   * Settings page — a feature's settings for one note type (ADR-090). The pane header's Note
   * types button opens a popover: the note types that have settings of their own (Edit, ✕), a
   * search over them, and "Add a note type…" (`note-type` `list`). Editing one puts the pane in
   * note-type mode: the feature's own form is hidden (it is untouched, and stays saved), a banner
   * says which note type is being edited, and the form drawn under it holds only the settings a
   * note type may have its own of, each starting from the note type's value or the feature's.
   * A row whose value differs from the feature's is marked ●, with "Reset to default".
   *
   * Nothing here saves as it changes: Save for this note type (or Ctrl+S / ⌘S) keeps the values
   * that differ, with Undo in the toast; Discard draws the stored ones again; Back to default
   * leaves the mode. Unsaved changes hold the pane (`noteTypeHeld`), as a framed page's do. A
   * feature that keeps a page of its own for its note types (`data-own`, Memory Stages) has its
   * button run `window.omniaOpenNoteTypes()` in that page instead.
   */

  // The note type being edited in a pane: the feature's id, its pane, the note type, the payload
  // the form was drawn from, the form, and the values it opened with (Save follows a change).
  let noteType = null;
  // The open popover of a Note types button: the button, the feature's id, its popup layer.
  let ntPopover = null;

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
    box.setAttribute("aria-label", t("Note types", "Note type"));
    box.appendChild(el("div", "omnia-nt-pop-title", t(
      "Note types with their own settings", "Note type có cài đặt riêng"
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
    const byName = {};
    (listing.addable || []).forEach(function (item) { byName[item.name] = item.id; });
    const adder = noteTypeAdder(function () { return Object.keys(byName); }, function (name) {
      closeNoteTypes();
      enterNoteType(id, byName[name]);
    });
    box.appendChild(adder.node);
    layer.element.appendChild(box);
    layer.place(box);
  }

  /**
   * One note type in the popover: its name, how many settings are its own, Edit and ✕.
   * @param {string} id The feature's id.
   * @param {{id: string, name: string, missing: boolean, differs: number}} row
   * @return {!Element}
   */
  function noteTypeRow(id, row) {
    const node = el("div", "omnia-nt-row");
    node.setAttribute("data-name", row.name);
    node.setAttribute("data-nt", row.id);
    if (row.missing) { node.setAttribute("data-missing", "true"); }
    const text = el("div", "omnia-nt-row-text");
    text.appendChild(el("span", "omnia-nt-row-name", row.name));
    text.appendChild(el("span", "omnia-nt-row-note", row.missing ? t(
      "Not in this collection", "Không có trong bộ sưu tập này"
    ) : row.differs === 1 ? t("1 setting of its own", "1 cài đặt riêng") : t(
      "{count} settings of its own", "{count} cài đặt riêng", {count: row.differs}
    )));
    node.appendChild(text);
    if (!row.missing) {
      const edit = el("button", "omnia-btn omnia-nt-edit", t("Edit", "Sửa"));
      edit.type = "button";
      edit.addEventListener("click", function () {
        closeNoteTypes();
        enterNoteType(id, row.id);
      });
      node.appendChild(edit);
    }
    const remove = el("button", "omnia-nt-remove", "✕");  // i18n: keep (a symbol)
    remove.type = "button";
    remove.setAttribute("aria-label", t("Remove", "Gỡ"));
    remove.addEventListener("click", function () { removeNoteType(id, row.id); });
    node.appendChild(remove);
    return node;
  }

  /**
   * Edit feature `id`'s settings for one note type: its form is saved first (the defaults the
   * note type's form starts from are what is stored), then the note type's form is drawn.
   * @param {string} id
   * @param {string} noteTypeId
   */
  function enterNoteType(id, noteTypeId) {
    if (noteType && noteTypeDirty()) {
      holdNoteType();
      return;
    }
    const open = function () {
      send("note-type", {id: id, action: "open", noteType: noteTypeId}, function (payload) {
        if (!payload || payload.error) {
          if (payload && payload.error) { toast(payload.error); }
          return;
        }
        drawNoteType(id, payload, null);
      });
    };
    if (config && config.id === id) {
      config.apply.flush(open);
    } else {
      open();
    }
  }

  /**
   * Draw the note type's form in feature `id`'s pane, and put the pane in note-type mode.
   * @param {string} id
   * @param {!Object} payload What Python sent: the form's fields, `defaults`, `owned`,
   *     `noteType`, `stored` and `changed`.
   * @param {?string} loaded The values the form opened with (a reset row keeps them), or null
   *     to take them from this form.
   */
  function drawNoteType(id, payload, loaded) {
    const pane = paneOf(id);
    const container = pane ? pane.querySelector(".omnia-nt-fields") : null;
    const banner = pane ? pane.querySelector(".omnia-nt-banner") : null;
    if (!container || !banner) {
      return;
    }
    closeGuide(pane);
    const form = buildForm(container, payload.fields || [], true);
    noteType = {
      id: id, pane: pane, container: container, banner: banner, form: form, payload: payload,
      noteTypeId: payload.noteType.id, name: payload.noteType.name,
      loaded: loaded === null ? JSON.stringify(formValues(form)) : loaded,
    };
    Object.keys(payload.owned || {}).forEach(function (key) {
      const row = rowOf(container, key);
      const label = row ? row.querySelector(".omnia-field-label") : null;
      if (!label) {
        return;
      }
      const reset = el("button", "omnia-nt-reset", t("Reset to default", "Đặt lại mặc định"));
      reset.type = "button";
      reset.addEventListener("click", function () { resetNoteTypeRow(key); });
      label.appendChild(reset);
    });
    pane.setAttribute("data-nt", "edit");
    container.hidden = false;
    banner.hidden = false;
    banner.querySelector(".omnia-nt-editing").textContent = t(
      "Editing for {name}", "Đang chỉnh cho {name}", {name: noteType.name}
    );
    refuse(pane, "");
    followNoteType();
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
    return !!noteType && JSON.stringify(formValues(noteType.form)) !== noteType.loaded;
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
    const dirty = noteTypeDirty();
    noteType.banner.querySelector(".omnia-nt-save").disabled = !dirty;
    noteType.banner.querySelector(".omnia-nt-discard").disabled = !dirty;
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
    const working = formValues(open.form);
    (open.payload.owned[key] || [key]).forEach(function (each) { delete working[each]; });
    send("note-type", {id: open.id, action: "render", noteType: open.noteTypeId,
                       values: working}, function (payload) {
      if (payload && !payload.error && noteType === open) {
        drawNoteType(open.id, payload, open.loaded);
      }
    });
  }

  /** Keep the values that differ from the default for the note type being edited. */
  function saveNoteType() {
    const open = noteType;
    if (!open || !noteTypeDirty()) {
      return;
    }
    send("note-type", {id: open.id, action: "save", noteType: open.noteTypeId,
                       values: formValues(open.form)}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        refuse(open.pane, res.error);
        return;
      }
      setNoteTypeCount(open.id, res.count);
      toast(res.stored ? t(
        "Saved for {name}", "Đã lưu cho {name}", {name: res.saved}
      ) : t(
        "Same as the default — nothing saved for {name}",
        "Giống mặc định — không lưu gì cho {name}",
        {name: res.saved}
      ), function () { undoNoteType(open.id, open.noteTypeId); });
      if (noteType === open) {
        reopenNoteType();
      }
    });
  }

  /** Draw the note type's form again from what is stored (Discard, and after a save). */
  function reopenNoteType() {
    const open = noteType;
    if (!open) {
      return;
    }
    send("note-type", {id: open.id, action: "open", noteType: open.noteTypeId},
      function (payload) {
        if (payload && !payload.error && noteType === open) {
          drawNoteType(open.id, payload, null);
        }
      });
  }

  /**
   * Take the last note-type save (or removal) back, and draw what is stored now.
   * @param {string} id
   * @param {string} noteTypeId
   */
  function undoNoteType(id, noteTypeId) {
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
        }
      });
      if (noteType && noteType.id === id && noteType.noteTypeId === noteTypeId) {
        reopenNoteType();
      }
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /**
   * Drop a note type's own settings (✕ in the popover); it reads the default again.
   * @param {string} id
   * @param {string} noteTypeId
   */
  function removeNoteType(id, noteTypeId) {
    send("note-type", {id: id, action: "remove", noteType: noteTypeId}, function (res) {
      if (!res || res.error) {
        if (res && res.error) { toast(res.error); }
        return;
      }
      setNoteTypeCount(id, res.count);
      if (noteType && noteType.id === id && noteType.noteTypeId === noteTypeId) {
        leaveNoteType();
      }
      if (ntPopover && ntPopover.id === id) {
        drawNoteTypes(ntPopover.button, id, res);
      }
      toast(t(
        "{name}'s own settings removed", "Đã gỡ cài đặt riêng của {name}", {name: res.removed}
      ), function () { undoNoteType(id, noteTypeId); });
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

  /** Leave note-type mode, whatever it holds: the feature's own form is back on screen. */
  function leaveNoteType() {
    closeNoteTypes();
    if (!noteType) {
      return;
    }
    const open = noteType;
    noteType = null;
    open.pane.removeAttribute("data-nt");
    open.container.textContent = "";
    open.container.hidden = true;
    open.banner.hidden = true;
    refuse(open.pane, "");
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
    banner.querySelector(".omnia-nt-discard").addEventListener("click", reopenNoteType);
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
    if (ev.key === "Escape" && ntPopover) {
      if (!closeOpenDropdown()) {
        closeNoteTypes();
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
