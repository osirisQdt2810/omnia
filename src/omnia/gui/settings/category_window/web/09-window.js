  /**
   * A category's settings window — part 2 of 2 of its own script: each tab's form, Save, Close
   * and the guides. This fragment CLOSES the IIFE.
   */

  const note = document.getElementById("omnia-window-note");
  // Each tab's form, and the values it opened with: only a tab that changed is sent.
  const tabForms = {};
  const opened = {};
  (window.__OMNIA_TABS || []).forEach(function (tab) {
    const container = document.querySelector('[data-fields="' + tab.id + '"]');
    if (!container) {
      return;
    }
    tabForms[tab.id] = buildForm(container, tab.fields || []);
    opened[tab.id] = JSON.stringify(formValues(tabForms[tab.id]));
  });

  /** Ask Python to keep every tab that changed: all of them, or none if one is refused. */
  function save() {
    const sections = {};
    Object.keys(tabForms).forEach(function (id) {
      const values = formValues(tabForms[id]);
      if (JSON.stringify(values) !== opened[id]) {
        sections[id] = values;
      }
    });
    if (!Object.keys(sections).length) {
      note.textContent = t("Nothing has changed.", "Chưa có gì thay đổi.");
      return;
    }
    note.textContent = t("Saving…", "Đang lưu…");
    send("save-sections", {sections: sections}, function (res) {
      if (!res) {
        note.textContent = t(
          "Not saved — see the Omnia log.", "Chưa lưu — xem log của Omnia."
        );
        return;
      }
      const errors = res.errors || {};
      const failed = Object.keys(errors);
      if (failed.length) {
        // Each message names its tab; the first one is put on screen.
        note.textContent = failed.map(function (id) { return errors[id]; }).join(" ");
        showTab(failed[0]);
        return;
      }
      Object.keys(sections).forEach(function (id) {
        opened[id] = JSON.stringify(sections[id]);
      });
      note.textContent = t("Saved", "Đã lưu");
    });
  }

  document.querySelector(".omnia-window-save").addEventListener("click", save);
  document.querySelector(".omnia-window-close").addEventListener("click", function () {
    send("close", {}, null);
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
