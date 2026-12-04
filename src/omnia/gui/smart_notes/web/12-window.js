  /**
   * Smart Notes config page — the window around the field table, drawn on Omnia's tokens
   * (UI_DESIGN §5.10): the models these fields use (the page's hero), what is filled read as one
   * sentence, and the Save bar saying when something waits to be saved. Concatenated before
   * 07-init, which closes the IIFE; its functions are hoisted, so 05-handlers and 06-graph call
   * `markSaved` after a load and after a save.
   */

  const modelsEl = document.getElementById("sn-models");
  const scopeEl = document.getElementById("sn-scope");
  const dirtyEl = document.getElementById("sn-dirty");
  // What was last loaded or saved, to tell whether anything waits to be saved. null until the
  // first load: before it there is nothing to compare.
  let savedSnapshot = null;

  /**
   * Draw the models the fields use when a row names none: Smart Notes' own choice under AI
   * settings → Per feature, else Omnia's default (`CATALOG.in_use`, from the dialog).
   */
  function renderModels() {
    const inUse = CATALOG.in_use;
    if (!modelsEl || !inUse) {
      if (modelsEl) {
        modelsEl.hidden = true;
      }
      return;
    }
    modelsEl.textContent = "";
    const cap = document.createElement("div");
    cap.className = "sn-models-cap";
    cap.appendChild(document.createTextNode(t("Models these fields use", "Model mà các field này dùng")));
    const open = document.createElement("button");
    open.type = "button";
    open.className = "sn-models-open";
    open.textContent = t("Change in Settings", "Đổi trong Cài đặt");
    open.addEventListener("click", function () {
      send("open_ai_settings", {tab: "text"}, null);
    });
    cap.appendChild(open);
    modelsEl.appendChild(cap);

    const list = document.createElement("div");
    list.className = "sn-models-list";
    [
      ["text", t("Text", "Văn bản")],
      ["sound", t("Speech", "Giọng nói")],
      ["image", t("Image", "Hình ảnh")],
    ].forEach(function (pair) {
      const used = inUse[pair[0]] || {};
      const chip = document.createElement("div");
      chip.className = "sn-model-chip";
      chip.setAttribute("data-own", String(!!used.own));
      chip.setAttribute("data-own-label", t("set for Smart Notes", "riêng cho Smart Notes"));
      const kind = document.createElement("span");
      kind.className = "sn-model-kind";
      kind.textContent = pair[1];
      const name = document.createElement("span");
      name.className = "sn-model-name";
      name.textContent = used.provider || t("(not set)", "(chưa đặt)");
      const id = document.createElement("span");
      id.className = "sn-model-id";
      id.textContent = used.model || t("its default model", "model mặc định của nó");
      chip.appendChild(kind);
      chip.appendChild(name);
      chip.appendChild(id);
      list.appendChild(chip);
    });
    modelsEl.appendChild(list);

    const note = document.createElement("div");
    note.className = "sn-models-note";
    note.textContent = t(
      "A field set to “(inherit)” uses these; a field can name its own provider and model in its row.",
      "Field để “(kế thừa)” dùng các model này; một field có thể chọn nhà cung cấp và model riêng ở dòng của nó."
    );
    modelsEl.appendChild(note);
    modelsEl.hidden = false;
  }

  /**
   * Lay the three scope controls into one sentence: "Fill [note type] notes from their [field]
   * field, in [decks]". The whole sentence is translated, so each language orders it its own way.
   */
  function composeScope() {
    if (!scopeEl) {
      return;
    }
    const controls = {note_type: noteTypeSel, field: baseSel, decks: decksBtn};
    const sentence = t(
      "Fill {note_type} notes from their {field} field, in {decks}",
      "Điền các note {note_type} từ field {field} của chúng, trong {decks}"
    );
    // Taken out one by one, not by clearing the text: the controls are put back in, and keep
    // their listeners.
    while (scopeEl.firstChild) {
      scopeEl.removeChild(scopeEl.firstChild);
    }
    sentence.split(/(\{\w+\})/).forEach(function (part) {
      const key = /^\{(\w+)\}$/.exec(part);
      if (key && controls[key[1]]) {
        scopeEl.appendChild(controls[key[1]]);
        return;
      }
      if (part.trim()) {
        const word = document.createElement("span");
        word.className = "sn-scope-word";
        word.textContent = part.trim();
        scopeEl.appendChild(word);
      }
    });
  }

  /** @return {string} What Save would write now, to compare with what was last saved. */
  function currentSnapshot() {
    return JSON.stringify({
      base: baseSel.value,
      rows: collectRows(),
      decks: selectedDeckIds(),
      options: collectOptions(),
    });
  }

  /** What is on the page is what is saved: a load, or a save that was kept. */
  function markSaved() {
    savedSnapshot = currentSnapshot();
    refreshDirty();
  }

  /** Say in the Save bar whether anything waits to be saved. */
  function refreshDirty() {
    if (!dirtyEl || savedSnapshot === null) {
      return;
    }
    dirtyEl.hidden = currentSnapshot() === savedSnapshot;
  }

  ["input", "change", "click", "keyup"].forEach(function (type) {
    document.addEventListener(type, refreshDirty);
  });
  // ✨ Auto-prompt and ✦ Improve change rows from Python, with no event on the page.
  window.setInterval(refreshDirty, 1500);

  // Ctrl+S (⌘S on macOS) saves, as the Save button does.
  document.addEventListener("keydown", function (ev) {
    if ((ev.ctrlKey || ev.metaKey) && !ev.altKey && String(ev.key || "").toLowerCase() === "s") {
      ev.preventDefault();
      if (!saveBtn.disabled) {
        beginSaveWithSync();
      }
    }
  });

  composeScope();
  renderModels();
