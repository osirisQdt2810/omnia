  /**
   * A category's settings window — part 2 of 2 of its own script: each tab's form, kept saved as
   * it changes (the settings form's 05-apply), with Undo; Close and the guides. This fragment
   * CLOSES the IIFE.
   */

  const note = document.getElementById("omnia-window-note");
  // Each tab's form, and what keeps it saved: a tab is sent on its own, as it changes.
  const tabForms = {};
  const tabSavers = {};

  /**
   * Draw one tab's settings and keep them saved as they change.
   * @param {!Object} tab Its payload: id, name, fields.
   */
  function drawTab(tab) {
    const container = document.querySelector('[data-fields="' + tab.id + '"]');
    if (!container) {
      return;
    }
    if (tabSavers[tab.id]) {
      tabSavers[tab.id].stop();  // drawn again in place, after an Undo
    }
    tabForms[tab.id] = buildForm(container, tab.fields || []);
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

  document.querySelector(".omnia-window-close").addEventListener("click", function () {
    // What is still waiting to be saved goes first.
    let left = Object.keys(tabSavers).length;
    const close = function () {
      left -= 1;
      if (left <= 0) {
        send("close", {}, null);
      }
    };
    if (!left) {
      send("close", {}, null);
      return;
    }
    Object.keys(tabSavers).forEach(function (id) { tabSavers[id].flush(close); });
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
