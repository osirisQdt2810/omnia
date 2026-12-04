  /**
   * Settings page — part 6 of 6 of the page IIFE: the config panel, one plugin's settings
   * drawn in place of a second window — opening, leaving and saving it. This fragment CLOSES
   * the IIFE.
   */

  const configView = document.getElementById("omnia-config");
  const configFields = document.getElementById("omnia-config-fields");
  const configName = document.getElementById("omnia-config-name");
  const configNote = document.getElementById("omnia-config-note");

  // The open panel: which plugin, which category to go back to, and its form.
  let config = null;
  // The Configure button that opened it, so Back/Escape hands focus to where the eye was.
  let configButton = null;

  /**
   * Show one plugin's settings.
   * @param {!Object} payload What Python sent: id, name, category, accent, fields.
   * @param {?Element} button The Configure button that opened it.
   */
  function openConfig(payload, button) {
    configButton = button || null;
    dropForms();
    const form = buildForm(configFields, payload.fields || []);
    if (!(payload.fields || []).length) {
      configFields.appendChild(el(
        "div", "omnia-config-empty", t("This feature has no options.", "Tính năng này không có tùy chọn nào.")
      ));
    }
    config = {id: payload.id, category: payload.category || "", form: form};

    configName.textContent = payload.name || "";
    configNote.textContent = "";
    // The category's own gradient, so the panel is visibly the same colour as the tile that
    // opened it rather than a generic form that could belong to anything.
    const accent = payload.accent || [];
    if (accent.length === 2) {
      configView.style.setProperty("--cat-from", accent[0]);
      configView.style.setProperty("--cat-to", accent[1]);
    }

    document.querySelectorAll(".omnia-category").forEach(function (view) { view.hidden = true; });
    landing.hidden = true;
    configView.hidden = false;
    replay(configView);
    document.body.dataset.view = "config";
    lockLanguage(true);
    window.scrollTo(0, 0);
    configName.focus();
  }

  /** Leave the panel without saving, back to the category it was opened from. */
  function leaveConfig() {
    const key = config ? config.category : "";
    config = null;
    dropForms();
    configView.hidden = true;
    releaseLanguage();
    const tile = key ? tileFor(key) : null;
    if (tile) {
      showCategory(tile);
      if (configButton) {
        configButton.focus();
        configButton = null;
      }
      return;
    }
    showLanding();
  }

  /** Read every control and ask Python to persist it. */
  function saveConfig() {
    if (!config) {
      return;
    }
    const values = formValues(config.form);
    const id = config.id;
    configNote.textContent = t("Saving\u2026", "Đang lưu\u2026");
    send("save-config", {id: id, values: values}, function (res) {
      // A save that could not be applied is not a save that did not happen: the value is
      // stored, and what failed is re-applying it to a running plugin. Saying so beats closing
      // the panel as though all was well.
      if (res && res.error) {
        configNote.textContent = res.error;
        return;
      }
      leaveConfig();
    });
  }

  configView.querySelector(".omnia-config-back").addEventListener("click", leaveConfig);
  configView.querySelector(".omnia-config-cancel").addEventListener("click", leaveConfig);
  configView.querySelector(".omnia-config-save").addEventListener("click", saveConfig);

})();
