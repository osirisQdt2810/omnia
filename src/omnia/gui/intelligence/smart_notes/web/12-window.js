  /**
   * Smart Notes config page — the window around the field table, drawn on Omnia's tokens
   * (UI_DESIGN §5.10): the models these fields use (the page's hero, with Smart Notes' own Model
   * section under it), what is filled read as one sentence, and the Save bar saying when
   * something waits to be saved. Concatenated before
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
   * `parts` that say something, joined by " · ": an empty one leaves no stray separator.
   * @param {!Array<string>} parts
   * @return {string}
   */
  function joinParts(parts) {
    return parts.filter(function (part) { return !!part; }).join(" · ");
  }

  /**
   * A tile's title and subtitle: ONE provider or endpoint, then the model (with where it runs,
   * "· GPU"), as every model picker names them; Sound's voice after its model (Provider → Model
   * → Voice).
   *
   * Sound whose voice is Auto-detect speaks each note in the voice its language is mapped to
   * (Settings → Sound → Auto-detect voices): titled by its provider and model, the subtitle the
   * voice and its languages ("Voice: Auto-detect (ar, en, vi)").
   *
   * @param {string} kind "text", "image" or "sound".
   * @param {!Object} used Its entry in `CATALOG.in_use`.
   * @return {!Array<string>} `[title, subtitle]`.
   */
  function chipText(kind, used) {
    const notSet = t("(not set)", "(chưa đặt)");
    const mode = used.model && used.mode ? String(used.mode).toUpperCase() : "";
    if (used.auto) {
      return [
        joinParts([used.provider ? providerLabel("tts", used.provider) : notSet, used.model, mode]),
        t("Voice: Auto-detect ({langs})", "Giọng: Tự nhận diện ({langs})",
          {langs: (used.langs || []).join(", ")}),
      ];
    }
    const voice = kind === "sound" ? used.voice || "" : "";
    return [
      used.provider ? providerLabel(kind === "sound" ? "tts" : kind, used.provider) : notSet,
      used.model || voice ? joinParts([used.model, mode, voice])
        : (kind === "sound" && used.provider ? t("default voice", "giọng mặc định") : notSet),
    ];
  }

  // Whether the Model section is open under the chips: kept when the hero is drawn again (the
  // catalog refreshed after the AI settings), so a section being used does not close.
  let modelsOpen = false;
  let chipsEl = null;

  /**
   * Draw the models the fields use when a row names none: Smart Notes' own choice (its Model
   * section, opened here by Change), else Omnia's default, and the Auto-detect voices for speech
   * (`CATALOG.in_use`, from the dialog).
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
    const section = CATALOG.ai_models ? modelSection(CATALOG.ai_models) : null;
    if (section) {
      const change = document.createElement("button");
      change.type = "button";
      change.className = "sn-models-open";
      const label = function () {
        change.textContent = modelsOpen ? t("Done", "Xong") : t("Change", "Đổi");
        change.setAttribute("aria-expanded", String(modelsOpen));
        section.hidden = !modelsOpen;
      };
      change.addEventListener("click", function () {
        modelsOpen = !modelsOpen;
        label();
      });
      cap.appendChild(change);
      label();
    }
    // Auto-detect's voices, one per language, are Settings → Sound → Auto-detect voices.
    const voices = document.createElement("button");
    voices.type = "button";
    voices.className = "sn-models-open sn-models-voices";
    voices.textContent = t("Voices in Settings", "Giọng trong Cài đặt");
    voices.addEventListener("click", function () {
      send("open_ai_settings", {tab: "sound"}, null);
    });
    cap.appendChild(voices);
    modelsEl.appendChild(cap);

    chipsEl = document.createElement("div");
    chipsEl.className = "sn-models-list";
    fillChips();
    modelsEl.appendChild(chipsEl);

    const note = document.createElement("div");
    note.className = "sn-models-note";
    note.textContent = t(
      "Fields on “(inherit)” use these; a field can pick its own model.",
      "Field để “(kế thừa)” dùng các model này; một field có thể chọn model riêng."
    );
    modelsEl.appendChild(note);
    if (section) {
      modelsEl.appendChild(section);
    }
    modelsEl.hidden = false;
  }

  /** One tile per kind of work Smart Notes does, from `CATALOG.in_use`: Text, Image and Sound
   * (text-to-speech; Smart Notes does no speech recognition), named as everywhere else. */
  function fillChips() {
    const inUse = CATALOG.in_use || {};
    chipsEl.textContent = "";
    [
      ["text", t("Text", "Văn bản")],
      ["image", t("Image", "Hình ảnh")],
      ["sound", t("Sound", "Âm thanh")],
    ].forEach(function (pair) {
      const used = inUse[pair[0]] || {};
      const text = chipText(pair[0], used);
      const chip = document.createElement("div");
      chip.className = "sn-model-chip";
      chip.setAttribute("data-own", String(!!used.own));
      const kind = document.createElement("span");
      kind.className = "sn-model-kind";
      kind.textContent = joinParts([pair[1], used.own ? t("set for Smart Notes", "riêng cho Smart Notes") : ""]);
      const name = document.createElement("span");
      name.className = "sn-model-name";
      name.textContent = text[0];
      const id = document.createElement("span");
      id.className = "sn-model-id";
      id.textContent = text[1];
      chip.appendChild(kind);
      chip.appendChild(name);
      chip.appendChild(id);
      chipsEl.appendChild(chip);
    });
  }

  /**
   * Smart Notes' Model section (gui/shell/kit/web/feature-models.js): its text, image and sound model, each saved
   * as it is picked (`save_ai_choice`), the chips following what is now in use.
   * @param {!Object} models The section's payload (`CATALOG.ai_models`).
   * @return {!Element}
   */
  function modelSection(models) {
    return omniaFeatureModels(models, function (choice, done) {
      send("save_ai_choice", choice, function (answer) {
        if (answer && answer.models) {
          CATALOG.ai_models = answer.models;
        }
        if (answer && answer.in_use) {
          CATALOG.in_use = answer.in_use;
          fillChips();
        }
        done(answer);
      });
    }).element;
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
  // Asked by the settings window before a language switch, which would draw this page anew from
  // what is stored (gui/shell/settings 06-embed).
  window.omniaUnsaved = function () {
    return savedSnapshot !== null && currentSnapshot() !== savedSnapshot;
  };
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
