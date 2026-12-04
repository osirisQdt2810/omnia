  /**
   * A category's settings window — part 2 of 2 of its own script: each tab's form, kept saved as
   * it changes (the settings form's 05-apply), with Undo, and its section's live preview above it
   * (05-preview); Close and the guides. This fragment CLOSES the IIFE.
   */

  const note = document.getElementById("omnia-window-note");
  // Each tab's form, what keeps it saved (a tab is sent on its own, as it changes), and its
  // preview.
  const tabForms = {};
  const tabSavers = {};
  const tabPreviews = {};

  /**
   * Draw one tab's settings and keep them saved as they change.
   * @param {!Object} tab Its payload: id, name, fields.
   */
  function drawTab(tab) {
    const container = document.querySelector('[data-fields="' + tab.id + '"]');
    if (!container) {
      return;
    }
    // Drawn again in place, after an Undo.
    if (tabSavers[tab.id]) {
      tabSavers[tab.id].stop();
    }
    if (tabPreviews[tab.id]) {
      tabPreviews[tab.id].stop();
    }
    tabForms[tab.id] = buildForm(container, tab.fields || []);
    tabPreviews[tab.id] = attachPreview(tab.id, container, tabForms[tab.id]);
    const names = namesOf(tab.fields || []);
    tabSavers[tab.id] = autoApply(tabForms[tab.id], {
      save: function (values, done) {
        const sections = {};
        sections[tab.id] = values;
        send("save-sections", {sections: sections}, function (res) {
          if (!res) {
            done(t("Not saved — see the Omnia log.", "Chưa lưu — xem log của Omnia."));
            return;
          }
          done((res.errors || {})[tab.id] || "");
        });
      },
      saved: function (before, after) {
        note.textContent = "";
        toast(savedText(before, after, names), undoLastSave);
      },
      refused: function (reason) {
        // Each message names its tab; the tab is put on screen.
        note.textContent = reason;
        showTab(tab.id);
      },
    });
  }

  (window.__OMNIA_TABS || []).forEach(drawTab);

  /** Take the last save back: Python writes back what it replaced; the tabs are redrawn. */
  function undoLastSave() {
    send("undo-sections", {}, function (res) {
      if (!res) {
        return;
      }
      const errors = res.errors || {};
      const failed = Object.keys(errors);
      if (failed.length) {
        note.textContent = failed.map(function (id) { return errors[id]; }).join(" ");
        return;
      }
      (res.tabs || []).forEach(drawTab);
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  // What is still waiting to be saved goes first (05-apply), as when the window is closed any
  // other way.
  document.querySelector(".omnia-window-close").addEventListener("click", function () {
    window.omniaBeforeClose();
  });
  document.querySelectorAll(".omnia-guide").forEach(function (btn) {
    btn.addEventListener("click", function () {
      send("guide", {id: btn.getAttribute("data-id")}, null);
    });
  });
  // Escape closes an open dropdown first, as on the settings page; then the window.
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && closeOpenDropdown()) {
      ev.preventDefault();
    }
  });

  const first = tabs[0];
  if (first) {
    showTab(first.getAttribute("data-tab"));
  }
})();
