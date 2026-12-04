  /**
   * Settings page — part 7 of 7 of the page IIFE: going to a view, and the open pane's form —
   * drawing it from the payload Python sends, saving it, and dropping its edits. This fragment
   * CLOSES the IIFE.
   */

  // The open pane's form: which feature, its pane, the form, and the values it opened with.
  let config = null;

  /**
   * Go to a view: the overview ("") or feature `id`'s pane, whose settings Python sends
   * (`open-pane`, which also titles the window and remembers the pane for next time). Leaving
   * a pane drops its unsaved edits, as its Cancel does.
   * @param {string} id
   * @param {string} key A setting to point at once the pane is drawn, or "".
   */
  function goTo(id, key) {
    if (id && config && config.id === id) {
      show(id);
      flash(key);
      return;
    }
    leaveForm();
    show(id);
    send("open-pane", {id: current}, function (payload) {
      if (!current || current !== id) {
        return;  // another view was opened meanwhile, or this was the overview
      }
      if (payload && payload.fields) {
        openForm(id, payload);
      }
      flash(key);
    });
  }

  /**
   * Draw feature `id`'s settings into its pane.
   * @param {string} id
   * @param {!Object} payload What Python sent: id, name, fields.
   */
  function openForm(id, payload) {
    const pane = paneOf(id);
    const container = pane ? pane.querySelector(".omnia-config-fields") : null;
    if (!container) {
      return;
    }
    dropForms();
    const form = buildForm(container, payload.fields || []);
    if (!(payload.fields || []).length) {
      container.appendChild(el(
        "div", "omnia-config-empty", t("This feature has no options.", "Tính năng này không có tùy chọn nào.")
      ));
    }
    config = {id: id, pane: pane, form: form, opened: JSON.stringify(formValues(form))};
    noteOf(pane).textContent = "";
  }

  /** Forget the open form and empty its pane; its next opening draws what is stored then. */
  function leaveForm() {
    if (!config) {
      return;
    }
    const container = config.pane.querySelector(".omnia-config-fields");
    if (container) {
      container.textContent = "";
    }
    config = null;
    dropForms();
    releaseLanguage();
  }

  /** @return {boolean} Whether the open pane has edits that are not saved. */
  function dirty() {
    return !!config && JSON.stringify(formValues(config.form)) !== config.opened;
  }

  /** @return {!Element} The line beside a pane's Save that says how saving went. */
  function noteOf(pane) {
    return pane.querySelector(".omnia-config-note") || el("div");
  }

  // EN | VI is off while the open pane has unsaved edits: switching re-renders the page.
  document.querySelectorAll(".omnia-config-fields").forEach(function (container) {
    ["input", "change", "click"].forEach(function (type) {
      container.addEventListener(type, function () { lockLanguage(dirty()); });
    });
  });

  /** Read every control of the open form and ask Python to keep it. */
  function saveConfig() {
    if (!config) {
      return;
    }
    const open = config;
    const values = formValues(open.form);
    const note = noteOf(open.pane);
    note.textContent = t("Saving…", "Đang lưu…");
    send("save-config", {id: open.id, values: values}, function (res) {
      // A save that could not be applied is not a save that did not happen: the value is
      // stored, and what failed is re-applying it to a running plugin. Saying so beats
      // pretending all was well.
      if (res && res.error) {
        note.textContent = res.error;
        return;
      }
      open.opened = JSON.stringify(values);
      note.textContent = t("Saved", "Đã lưu");
      if (config === open) {
        releaseLanguage();
      }
    });
  }

  /** Drop the open form's edits: draw it again from what is stored. */
  function cancelConfig() {
    if (!config) {
      return;
    }
    const id = config.id;
    leaveForm();
    goTo(id, "");
  }

  document.querySelectorAll(".omnia-config-save").forEach(function (button) {
    button.addEventListener("click", saveConfig);
  });
  document.querySelectorAll(".omnia-config-cancel").forEach(function (button) {
    button.addEventListener("click", cancelConfig);
  });

  // Open on the view the page was built for: the pane the window was last on, or the one the
  // language was switched on.
  const startPane = document.body.getAttribute("data-pane") || "";
  if (startPane) {
    goTo(startPane, "");
  } else {
    markCurrent();
  }
})();
