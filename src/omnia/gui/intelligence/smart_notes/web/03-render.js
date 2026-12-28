
  /**
   * Smart Notes config page — part 3 of 6 of the page IIFE.
   * Row rendering + collection. Each non-base field is one row: under its name, which notes it
   * is made on (every note, or only the notes that fill a chosen field), a Generate toggle, a Lock
   * toggle (freeze + blur), a Type select (text / image / sound), a clickable Prompt summary
   * (opens the editor), a Tools button summarising the row's tool chain (the picker lives in
   * 09-tools.js), and kind-aware Provider / Model / Voice pickers — Model applies to
   * text & image, Voice to sound. The Voice COLUMN only shows when at least one row is a sound
   * field; within a row the not-applicable cells are faded. The editable prompt/model/voice
   * live on the row's data-* attributes so collectRows reads a single source of truth. There is
   * no Language picker: a pinned voice fixes the language, a "Random voice (<Language>)" choice
   * (stored as "random:<lang>") names it, and a voice on "Auto-detect (per language)" lets the
   * engine detect it (the field's saved `language` is preserved as-is).
   */

  /**
   * What the Speed picker offers. "" posts 0, i.e. "use the central [tts] rate".
   * @const {!Array<{value: string, label: string}>}
   */
  const SPEED_CHOICES = [
    {value: "", label: t("Speed: inherit", "Tốc độ: kế thừa")},
    {value: "0.7", label: t("0.7× slower", "0.7× chậm hơn")},
    {value: "0.8", label: t("0.8× slower", "0.8× chậm hơn")},
    {value: "0.9", label: t("0.9× slower", "0.9× chậm hơn")},
    {value: "1.0", label: t("1.0× normal", "1.0× bình thường")},
    {value: "1.1", label: t("1.1× faster", "1.1× nhanh hơn")},
    {value: "1.25", label: t("1.25× faster", "1.25× nhanh hơn")},
    {value: "1.5", label: t("1.5× faster", "1.5× nhanh hơn")}
  ];

  /**
   * What the Clips picker offers a sound row. "" posts one clip of the whole text.
   * @const {!Array<{value: string, label: string}>}
   */
  const SPLIT_CHOICES = [
    {value: "", label: t("One clip", "Một đoạn")},
    {value: "items", label: t("One clip per item (split by ||)", "Mỗi mục một đoạn (tách bởi ||)")}
  ];

  /**
   * Build the table row element for one field config.
   * @param {!Object} row The field config (field, enabled, type, prompt, …).
   * @return {!HTMLTableRowElement}
   */
  function renderRow(row) {
    const tr = document.createElement("tr");
    tr.dataset.field = row.field;
    tr.dataset.prompt = row.prompt || "";
    tr.dataset.model = row.model || "";
    tr.dataset.voice = row.voice || "";
    tr.dataset.language = row.language || "";
    // How fast this field's voice speaks, as a multiplier. "" (and 0) mean inherit the central
    // [tts] speed, matching how voice/language use "" — one way to say "not set".
    tr.dataset.speed = speedChoiceValue(row.speed);
    // One clip of the whole text ("") or one per `||` item ("items"), for a sound row.
    tr.dataset.audioSplit = row.audio_split || "";
    // The field a note must fill for this row to apply to it ("" = every note).
    tr.dataset.appliesWhen = row.applies_when || "";
    // Explicit dependency edges ({field, kind}[]) edited in the Dependencies view; stored as
    // JSON on the row so collectRows reads them as the single source of truth alongside the
    // other editable state.
    tr.dataset.dependsOn = JSON.stringify(row.depends_on || []);
    // The ordered tool chain ([{tool, params}]) edited in the Tools picker; stored as JSON on
    // the row for the same reason as depends_on — collectRows reads one source of truth. An
    // empty chain means NO tool (see 09-tools.js). The old implicit "empty means AI" is
    // written down explicitly by `row_to_payload` for a row that never had a chain, so a row
    // that arrives empty here is empty because somebody emptied it.
    tr.dataset.tools = JSON.stringify(row.tools || []);
    // Whether that chain reads the prompt — the engine's answer, computed server-side because a
    // tool's `reads_prompt` is Python and depends on its params (see row_to_payload). Anything
    // but an explicit false keeps the Prompt cell lit, the engine's own safe default.
    tr.dataset.readsPrompt = row.reads_prompt === false ? "0" : "1";

    const tdName = cell("sn-fieldname");
    const nameEl = document.createElement("div");
    nameEl.textContent = row.field;
    tdName.appendChild(nameEl);
    tdName.appendChild(makeWhenSelect(tr));
    tr.appendChild(tdName);

    // Its own class, because `sn-center` is shared with Preview and Overwrite and the
    // not-generating fade has to keep exactly this cell (and the field name) legible.
    const tdOn = cell("sn-center sn-gen-cell");
    const enabledBox = makeToggle("sn-enabled", row.enabled);
    enabledBox.addEventListener("change", function () {
      applyEnabledState(tr);
    });
    tdOn.appendChild(enabledBox);
    tr.appendChild(tdOn);

    tr.appendChild(makeToolsCell(tr));

    const tdType = cell("sn-lockable");  // type: written by auto-smart, so the lock covers it
    const typeSel = makeTypeSelect(row.type || "text");
    typeSel.addEventListener("change", function () {
      onKindChange(tr, typeSel.value);
    });
    tdType.appendChild(typeSel);
    tr.appendChild(tdType);

    tr.appendChild(makePromptCell(tr, row.prompt_locked));

    tr.appendChild(cell("sn-provider-cell"));
    tr.appendChild(cell("sn-model-cell"));
    tr.appendChild(cell("sn-col-voice sn-voice-cell"));

    const tdPrev = cell("sn-center");
    const prev = document.createElement("button");
    prev.type = "button";
    prev.className = "sn-iconbtn sn-preview";
    prev.textContent = "▶";
    prev.title = t(
      "Preview: generate this field for a random note",
      "Xem trước: tạo field này cho một note ngẫu nhiên"
    );
    prev.addEventListener("click", function (e) {
      e.stopPropagation();
      previewRow(tr);
    });
    tdPrev.appendChild(prev);
    tr.appendChild(tdPrev);

    const tdOver = cell("sn-center");
    tdOver.appendChild(makeCheckbox("sn-overwrite", row.overwrite));
    tr.appendChild(tdOver);

    const kind = row.type || "text";
    rebuildProvider(tr, kind, row.provider || "");
    applyKindState(tr, kind);
    updatePromptSummary(tr);
    updateToolsSummary(tr);
    applyLockState(tr);
    applyEnabledState(tr);
    return tr;
  }

  /**
   * Build the Type select, labelling the ``tts`` value as "sound".
   * @param {string} current The selected type value.
   * @return {!HTMLSelectElement}
   */
  function makeTypeSelect(current) {
    const sel = document.createElement("select");
    sel.className = "sn-type";
    SN_TYPES.forEach(function (type) {
      sel.appendChild(opt(type, TYPE_LABELS[type] || type, type === current));
    });
    return sel;
  }

  /**
   * Build the lock badge that sits in the prompt cell's corner.
   * @param {!HTMLTableRowElement} tr The owning row.
   * @param {boolean} locked Initial locked state.
   * @return {!HTMLButtonElement}
   */
  function makeLockButton(tr, locked) {
    const lock = document.createElement("button");
    lock.type = "button";
    lock.className = "sn-lock" + (locked ? " sn-locked" : "");
    lock.textContent = locked ? "🔒" : "🔓";
    // Says PROMPT, because that is all it does. It used to say "settings" — true when the lock
    // froze the whole row, and a plain lie once it was narrowed to Type and Prompt.
    lock.title = t(
      "Freeze this prompt — Auto-smart and Improve will skip it",
      "Khóa prompt này — Auto-prompt và Improve sẽ bỏ qua nó"
    );
    lock.addEventListener("click", function () {
      const isLocked = lock.classList.toggle("sn-locked");
      lock.textContent = isLocked ? "🔒" : "🔓";
      applyLockState(tr);
    });
    return lock;
  }

  /**
   * Build the Prompt cell: a clickable summary that opens the popup editor when unlocked,
   * plus the lock badge in its corner.
   * @param {!HTMLTableRowElement} tr The owning row.
   * @param {boolean} locked Initial locked state of this row's prompt.
   * @return {!HTMLTableCellElement}
   */
  function makePromptCell(tr, locked) {
    // The lock rides in this cell's top-right corner rather than owning a whole column: it
    // affects ONLY the prompt, so a column of its own claimed table width to say something
    // about a single neighbouring cell.
    const td = cell("sn-prompt-cell");
    const body = document.createElement("div");
    body.className = "sn-prompt-body sn-lockable";
    const summary = document.createElement("div");
    summary.className = "sn-prompt-summary";
    body.appendChild(summary);
    td.appendChild(body);
    td.appendChild(makeLockButton(tr, locked));
    body.addEventListener("click", function () {
      if (!tr.classList.contains("sn-row-locked")) {
        openPromptEditor(tr);
      }
    });
    return td;
  }

  /**
   * Reflect the row's data-prompt in its summary cell (truncated; muted hint when empty).
   * @param {!HTMLTableRowElement} tr The row to refresh.
   */
  function updatePromptSummary(tr) {
    const summary = tr.querySelector(".sn-prompt-summary");
    const text = (tr.dataset.prompt || "").trim();
    if (text) {
      summary.textContent = text.length > 90 ? text.slice(0, 90) + "…" : text;
      summary.classList.remove("sn-prompt-empty");
    } else {
      summary.textContent = t("Click to write a prompt…", "Bấm để viết prompt…");
      summary.classList.add("sn-prompt-empty");
    }
  }

  /**
   * Fill a <select> into a cell from a list, preserving a saved value not in the list.
   * @param {!HTMLTableCellElement} td The cell to (re)fill.
   * @param {string} cls The select's class.
   * @param {!Array<!Object>} options Entries of {value, label}.
   * @param {string} saved The currently-saved value.
   * @param {function(string)} onChange Called with the new value on change.
   */
  function fillCellSelect(td, cls, options, saved, onChange) {
    const sel = document.createElement("select");
    sel.className = cls;
    let matched = false;
    options.forEach(function (o) {
      sel.appendChild(opt(o.value, o.label, o.value === saved));
      matched = matched || o.value === saved;
    });
    if (!matched && saved) {
      sel.appendChild(opt(saved, t("{value} (saved)", "{value} (đã lưu)", {value: saved}), true));
    }
    sel.addEventListener("change", function () {
      onChange(sel.value);
    });
    td.innerHTML = "";
    td.appendChild(sel);
  }

  /**
   * Rebuild the Provider picker for a kind (LLM providers for text/image, TTS for sound), then
   * the Model + Voice pickers (which depend on the chosen provider).
   * @param {!HTMLTableRowElement} tr The row.
   * @param {string} kind text | image | tts
   * @param {string} presetProvider Provider to preselect; one the kind's list does not offer
   *     stays selected as "<id> (saved)".
   */
  function rebuildProvider(tr, kind, presetProvider) {
    const providers = [""].concat(providerNames(kind));
    // A saved provider the list does not offer is KEPT, shown as "<id> (saved)" the way the
    // Model and Voice pickers already keep theirs. It used to become "(inherit)", which looked
    // harmless and was not: collectRows posts what the picker shows, so the next save of ANY
    // row on the note type silently un-pinned the field — a pin on an endpoint removed since,
    // or on a provider this build no longer lists, turned into the default provider.
    const current = presetProvider || "";
    const options = providers.map(function (p) {
      return {value: p, label: p === "" ? t("(inherit)", "(kế thừa)") : providerLabel(kind, p)};
    });
    fillCellSelect(
      tr.querySelector(".sn-provider-cell"),
      "sn-provider",
      options,
      current,
      function (value) {
        const k = tr.querySelector(".sn-type").value;
        rebuildModel(tr, k, value);
        rebuildVoice(tr, value, true);  // user switched provider: a stale voice must not survive
      }
    );
    rebuildModel(tr, kind, current);
    rebuildVoice(tr, current);
  }

  /**
   * Rebuild the Model picker: text/image models for the provider, its TTS models for sound
   * (Provider → Model → Voice); inherit when blank.
   * @param {!HTMLTableRowElement} tr The row.
   * @param {string} kind text | image | tts
   * @param {string} provider The selected provider.
   */
  function rebuildModel(tr, kind, provider) {
    const values = isTts(kind) ? ttsModels(provider) : modelValues(kind, provider);
    const options = [{value: "", label: t("(inherit)", "(kế thừa)")}].concat(
      values.map(function (m) {
        return {value: m, label: m};
      })
    );
    fillCellSelect(
      tr.querySelector(".sn-model-cell"),
      "sn-model",
      options,
      tr.dataset.model || "",
      function (value) {
        tr.dataset.model = value;
        // A voice is its model's: another model offers its own voices.
        if (isTts(tr.querySelector(".sn-type").value)) {
          rebuildVoice(tr, tr.querySelector(".sn-provider").value, true);
        }
      }
    );
  }

  /**
   * The hover text for a "Random voice" choice: who may speak, and why it stays put.
   * @param {string} value A Voice picker value.
   * @param {!Array<!Object>} randoms The provider's randomVoiceEntries.
   * @return {string} The tooltip, or "" when `value` is not one of `randoms`.
   */
  function voiceTitle(value, randoms) {
    const hit = randoms.find(function (r) {
      return r.value === value;
    });
    if (!hit) {
      return "";
    }
    return t(
      "Each note is spoken by one of: {voices}. The pick follows the note's word, so regenerating keeps the same voice.",
      "Mỗi note được đọc bằng một trong: {voices}. Giọng được chọn theo từ của note, nên tạo lại vẫn giữ đúng giọng đó.",
      {voices: hit.voices.join(", ")}
    );
  }

  /**
   * Rebuild the Voice picker for a TTS provider: Auto-detect, its Random choices, its voices —
   * those of the row's model when it names one. A row on "(inherit)" offers "(inherit)" (Smart
   * Notes' Sound choice) and Auto-detect, stored as its own value; a row naming a provider
   * keeps Auto-detect as the blank voice it always was.
   * @param {!HTMLTableRowElement} tr The row.
   * @param {string} provider The selected TTS provider.
   */
  function rebuildVoice(tr, provider, providerChanged) {
    const auto = CATALOG.auto_voice;
    if (provider && tr.dataset.voice === auto.value) {
      // Auto-detect on a row naming a provider is its blank voice.
      tr.dataset.voice = "";
    }
    const model = tr.dataset.model || "";
    const entries = voiceEntries(provider).filter(function (v) {
      return !model || !v.model || v.model === model;
    });
    const randoms = randomVoiceEntries(provider, model);
    if (providerChanged) {
      // The previously saved voice belongs to the PREVIOUS provider. fillCellSelect keeps an
      // unknown value alive as "<voice> (saved)" — right on first paint (the provider's voice
      // list may not have been fetched yet), but wrong here: the row would keep showing a voice
      // the new provider has never heard of, and Preview would fail on it. Drop it unless the
      // new provider genuinely offers it — a random choice included: "random:vi" on a provider
      // with one Vietnamese voice, or none, is not a choice the user can see or make.
      const known = entries.some(function (v) {
        return v.voice === tr.dataset.voice;
      }) || randoms.some(function (r) {
        return r.value === tr.dataset.voice;
      });
      if (!known && tr.dataset.voice !== auto.value) {
        tr.dataset.voice = "";
      }
    }
    const saved = savedRandomVoice(tr.dataset.voice || "");
    if (saved && !randoms.some(function (r) { return r.value === saved.value; })) {
      randoms.push(saved);
    }
    const head = provider
      ? [{value: "", label: auto.label}]
      : [{value: "", label: t("(inherit)", "(kế thừa)")}, {value: auto.value, label: auto.label}];
    const options = head.concat(
      randoms.map(function (r) {
        return {value: r.value, label: r.label};
      }),
      entries.map(function (v) {
        return {value: v.voice, label: v.label};
      })
    );
    const cellEl = tr.querySelector(".sn-voice-cell");
    fillCellSelect(
      cellEl,
      "sn-voice",
      options,
      tr.dataset.voice || "",
      function (value) {
        tr.dataset.voice = value;
        cellEl.querySelector(".sn-voice").title = voiceTitle(value, randoms);
      }
    );
    // The candidates are named on hover rather than in the label: the label is what the
    // closed picker shows, and a list of names there would crowd the row.
    const voiceSel = cellEl.querySelector(".sn-voice");
    Array.prototype.forEach.call(voiceSel.options, function (o) {
      const title = voiceTitle(o.value, randoms);
      if (title) {
        o.title = title;
      }
    });
    voiceSel.title = voiceTitle(tr.dataset.voice || "", randoms);
    // Appended INSIDE the voice cell rather than given a column of its own: pace applies under
    // exactly the same condition as voice (a sound field), so a column would be blank on every
    // row that Voice is blank on, and the table is already wide. Added here because
    // fillCellSelect clears the cell — anything placed outside this function would be wiped the
    // next time the provider changes.
    //
    // ONLY for a sound row. Text and image have no pace, and `.sn-na` is not enough: it blurs
    // and blocks clicks but the control is still drawn, so every text row carried a visible
    // Speed dropdown it can never use — and paid its height. Voice keeps the faded treatment
    // because a row can be switched to sound and the saved voice still means something; a pace
    // on a text row means nothing at all.
    const typeSel = tr.querySelector(".sn-type");
    if (typeSel && isTts(typeSel.value)) {
      cellEl.appendChild(makeSpeedSelect(tr));
      cellEl.appendChild(makeSplitSelect(tr));
    }
  }

  /**
   * The Clips picker for one sound row: one clip of the whole text, or one per `||` item (a
   * Parts field's parts, each its own clip, in order). A value this build does not list is
   * shown as saved rather than replaced, as the Speed picker does.
   * @param {!HTMLTableRowElement} tr The row.
   * @return {!HTMLSelectElement}
   */
  function makeSplitSelect(tr) {
    const sel = document.createElement("select");
    sel.className = "sn-split";
    sel.title = t(
      "One clip per item speaks each part of the text, split by ||, as its own clip, in order.",
      "Mỗi mục một đoạn: đọc từng phần của văn bản, tách bởi ||, thành một đoạn riêng, theo thứ tự."
    );
    const saved = tr.dataset.audioSplit || "";
    let matched = false;
    SPLIT_CHOICES.forEach(function (c) {
      const hit = c.value === saved;
      matched = matched || hit;
      sel.appendChild(opt(c.value, c.label, hit));
    });
    if (!matched && saved) {
      sel.appendChild(opt(saved, t("{value} (saved)", "{value} (đã lưu)", {value: saved}), true));
    }
    sel.addEventListener("change", function () {
      tr.dataset.audioSplit = sel.value;
    });
    return sel;
  }

  /**
   * The "Only notes with …" picker under a row's field name: the field a note must fill for
   * the row to apply to it, such as the field that makes a card. Every field of the note type
   * but the row's own is offered; a saved one this note type no longer has is shown as saved
   * rather than replaced, as the Clips picker does.
   * @param {!HTMLTableRowElement} tr The row.
   * @return {!HTMLSelectElement}
   */
  function makeWhenSelect(tr) {
    const sel = document.createElement("select");
    sel.className = "sn-when";
    sel.title = t(
      "Make this field only on notes that fill the field chosen here, such as the field that makes a card. Other notes are left alone: not made, not blocked, not counted.",
      "Chỉ tạo field này trên các note có điền field chọn ở đây, chẳng hạn field tạo ra một thẻ. Các note khác được để nguyên: không tạo, không bị chặn, không bị tính."
    );
    const saved = tr.dataset.appliesWhen || "";
    sel.appendChild(opt("", t("Every note", "Mọi note"), !saved));
    let matched = !saved;
    Array.prototype.forEach.call(baseSel.querySelectorAll("option"), function (o) {
      const name = o.value;
      if (!name || name === tr.dataset.field) {
        return;
      }
      const hit = name === saved;
      matched = matched || hit;
      sel.appendChild(opt(name, t("Only notes with {field}", "Chỉ note có {field}", {field: name}), hit));
    });
    if (!matched) {
      const label = t("Only notes with {field}", "Chỉ note có {field}", {field: saved});
      sel.appendChild(opt(saved, t("{value} (saved)", "{value} (đã lưu)", {value: label}), true));
    }
    sel.addEventListener("change", function () {
      tr.dataset.appliesWhen = sel.value;
    });
    return sel;
  }

  /**
   * A stored pace as the EXACT string one of SPEED_CHOICES carries.
   *
   * The dataset value is matched against the option values with `===`, and a number that has
   * been through JSON does not spell itself the way the option does: `row_to_payload` emits
   * `1.0`, JS parses it to the number `1`, and `String(1)` is `"1"` — which never equals the
   * option's `"1.0"`. No option was marked selected, so the browser fell back to displaying the
   * first one, "Speed: inherit". `1.0x` is exactly the choice where the difference from inherit
   * is load-bearing, because the whole point of the central rate is that it is not 1.0.
   *
   * Comparing numerically HERE rather than at every use means the dataset always holds a value
   * the picker can match, and the two cannot drift apart again.
   * @param {(number|string|undefined)} raw The stored pace.
   * @return {string} The matching choice's value, "" for inherit, or the number's own spelling
   *     when no choice matches (a pace set on a build that offered a different list).
   */
  function speedChoiceValue(raw) {
    const n = Number(raw || 0);
    if (!n) {
      return "";
    }
    for (let i = 0; i < SPEED_CHOICES.length; i++) {
      const c = SPEED_CHOICES[i];
      if (c.value && Number(c.value) === n) {
        return c.value;
      }
    }
    return String(n);
  }

  /**
   * The pace picker for one sound row: a multiplier, or inherit.
   *
   * Discrete options rather than a free number box. The useful range is narrow and the wrong
   * values in it are not obvious — 3× is not a voice, 0.99× is not a change — so a list that
   * only contains sensible paces needs no validation and no error state, in a table cell that
   * has room for neither.
   * @param {!HTMLTableRowElement} tr The row.
   * @return {!HTMLSelectElement}
   */
  function makeSpeedSelect(tr) {
    const sel = document.createElement("select");
    sel.className = "sn-speed";
    sel.title = t(
      "How fast this voice speaks. Inherit uses the rate set for the TTS provider.",
      "Giọng này đọc nhanh hay chậm. Kế thừa thì dùng tốc độ đặt cho nhà cung cấp TTS."
    );
    const saved = tr.dataset.speed || "";
    let matched = false;
    SPEED_CHOICES.forEach(function (c) {
      const hit = c.value === saved;
      matched = matched || hit;
      sel.appendChild(opt(c.value, c.label, hit));
    });
    if (!matched && saved) {
      // A pace this build's list does not offer — set on another release, or on a device whose
      // choices differ. Shown rather than silently replaced by "inherit", which would then be
      // posted back and erase it. Same rule the Voice picker uses for an unknown voice.
      sel.appendChild(opt(saved, t("{value}× (saved)", "{value}× (đã lưu)", {value: saved}), true));
    }
    sel.addEventListener("change", function () {
      tr.dataset.speed = sel.value;
    });
    return sel;
  }

  /**
   * Mark the cells that don't apply to a row's kind: Voice is n/a for text/image (sound is
   * Provider → Model → Voice); Provider/Model/Voice for a chain that calls no provider; the
   * Prompt for a chain that never reads it (faded via .sn-na).
   * @param {!HTMLTableRowElement} tr The row.
   * @param {string} kind text | image | tts
   */
  function applyKindState(tr, kind) {
    const sound = isTts(kind);
    const usesAi = chainUsesAi(tr);
    // Provider/Model/Voice configure the AI PROVIDER. A chain that never reaches `ai` — a row
    // set to `cloze` alone, say — does not call one, so offering those three implies a choice
    // that changes nothing. They fade together with the kind-specific rule below.
    tr.querySelector(".sn-provider-cell").classList.toggle("sn-na", !usesAi);
    tr.querySelector(".sn-model-cell").classList.toggle("sn-na", !usesAi);
    tr.querySelector(".sn-voice-cell").classList.toggle("sn-na", !sound || !usesAi);
    // The PROMPT fades on its own question: does any tool in the chain READ it? Not the same
    // as reaching a provider — a tool can speak a field its params name through the row's
    // voice and never read the prompt, and a deterministic user tool may read nothing but the
    // fields its params name. Leaving it lit invites someone to write a prompt for a row that
    // will not use one and wonder why nothing changed.
    // The BODY, not the cell: `.sn-na` sets `pointer-events: none`, which inherits — fading
    // the cell took the lock badge inside it down too, and a row whose prompt was locked and
    // whose chain then stopped reading it could not be unlocked from this tab at all.
    const readsPrompt = tr.dataset.readsPrompt !== "0";
    tr.querySelector(".sn-prompt-body").classList.toggle("sn-na", !readsPrompt);
  }

  /**
   * Whether this row's tool chain can still reach a provider.
   *
   * Asked of the CATALOG, not of a hardcoded "ai" name: `uses_provider` is the tool's own
   * declaration, so this stays right for a user-authored tool and needs no second copy of the
   * default tool's name in the JS. It is NOT `!deterministic`: a tool can invent no text (so it
   * costs no LLM tokens) and still synthesize speech with the row's voice — the two flags
   * answer different questions and only this one governs these three cells.
   * @param {!HTMLTableRowElement} tr The row.
   * @return {boolean} True when the chain is empty (the legacy "AI only" default) or holds a
   *     tool that calls a provider — including one this build doesn't have, which cannot be
   *     judged and must not fade the cells away on a guess.
   */
  function chainUsesAi(tr) {
    const chain = readTools(tr);
    if (!chain.length) {
      return true;  // an empty chain compiles to the single `ai` tool
    }
    return chain.some(function (entry) {
      const spec = entry && toolSpec(entry.tool);
      return !spec || spec.uses_provider !== false;
    });
  }

  /**
   * React to a Type change: re-scope Provider/Model/Voice to the new kind, refresh the
   * applicability fade, and show/hide the Voice column.
   * @param {!HTMLTableRowElement} tr The row.
   * @param {string} kind The new type value.
   */
  function onKindChange(tr, kind) {
    // The old model/voice belong to the PREVIOUS kind and don't apply to the new one (a text
    // model can't generate an image, etc.). Reset both to "(inherit)" so a stale value can't leak
    // across the switch — otherwise fillCellSelect would preserve it as a "(saved)" option and the
    // row would preview/generate with an incompatible model. Provider already resets (preset "").
    tr.dataset.model = "";
    tr.dataset.voice = "";
    // The tool chain keeps the tools that serve the new kind (cloze is text-only); with none
    // left it falls back to the AI tool, never to an empty chain, which would generate nothing
    // ("no tools configured").
    writeTools(tr, toolsForKind(readTools(tr), kind));
    rebuildProvider(tr, kind, "");
    applyKindState(tr, kind);
    updateSoundColumns();
  }

  /**
   * Fade everything but Field and Generate on a row that is not generating.
   *
   * A row with Generate off produces nothing, so its Type, Tools, Prompt, Provider, Model,
   * Voice, Preview and Overwrite are settings that cannot take effect. Leaving them lit
   * invites someone to tune a row that will never run and then wonder why nothing changed —
   * the same reasoning as the `.sn-na` fade on a provider column a chain never reaches, one
   * level up. Field stays readable so the row is still identifiable, and Generate stays
   * crisp and clickable so it can be turned back on.
   *
   * @param {!HTMLTableRowElement} tr The row.
   */
  function applyEnabledState(tr) {
    const box = tr.querySelector(".sn-enabled");
    tr.classList.toggle("sn-row-off", !!box && !box.checked);
  }

  /**
   * Apply the row's lock state: toggle the blur class and disable the frozen controls (the
   * Generate switch and the Lock toggle stay live so generation can still be toggled).
   * @param {!HTMLTableRowElement} tr The row.
   */
  function applyLockState(tr) {
    const locked = tr.querySelector(".sn-lock").classList.contains("sn-locked");
    tr.classList.toggle("sn-row-locked", locked);
    // The lock means ONE thing: the auto-smart generator must not overwrite this row's
    // hand-written prompt. That generator writes exactly `type` and `prompt` (authoring/
    // author.py), so those are what freeze. Provider, model, voice, the tool chain, overwrite
    // and preview are the user's own knobs, which no generator touches — freezing them made a
    // locked row unconfigurable for no reason.
    // (The prompt itself needs no `disabled`: its cell opens the editor only when the row is
    // not locked, and it keeps the `sn-lockable` blur.)
    ["sn-type"].forEach(function (cls) {
      const el = tr.querySelector("." + cls);
      if (el) {
        el.disabled = locked;
      }
    });
  }

  /**
   * Sort the table rows by field name, toggling ascending ↔ descending. Reorders the existing
   * <tr> nodes (their state is preserved); a later re-render restores the note type's order.
   */
  function sortByField() {
    sortDir = sortDir === 1 ? -1 : 1;
    const rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
    rows.sort(function (a, b) {
      return sortDir * a.dataset.field.localeCompare(b.dataset.field);
    });
    rows.forEach(function (tr) {
      tbody.appendChild(tr);
    });
    sortBtn.textContent = sortDir === 1 ? "↑" : "↓";
    sortBtn.classList.add("sn-sort-active");
  }

  /** Show the Voice column only when at least one row is a sound field. */
  function updateSoundColumns() {
    let hasSound = false;
    Array.prototype.forEach.call(tbody.querySelectorAll(".sn-type"), function (sel) {
      if (sel.value === "tts") {
        hasSound = true;
      }
    });
    document.querySelector(".sn-table").classList.toggle("sn-has-sound", hasSound);
  }

  /**
   * Render all rows into the table body, showing the empty-state hint when there are none.
   * @param {!Array<!Object>} rows The field configs to render.
   */
  function renderRows(rows) {
    tbody.innerHTML = "";
    toggleMemory = {}; // a new field set — forget the previous note type's toggle-all selection
    rows.forEach(function (row) {
      tbody.appendChild(renderRow(row));
    });
    emptyEl.textContent = rows.length
      ? ""
      : t(
        "This note type has no other fields to generate. Add one with “+ Create field”.",
        "Note type này không còn field nào khác để tạo. Thêm một field bằng “+ Tạo field”."
      );
    updateSoundColumns();
  }

  /**
   * Build the deck hierarchy from the flat `allDecks` ("::"-separated names). Every level is a
   * real Anki deck, so each node carries its own deck id.
   * @return {!Object} A root node {seg, full, id, kids: [node, ...]}.
   */
  function buildDeckTree() {
    const root = {seg: "", full: "", id: null, kids: [], index: {}};
    allDecks.forEach(function (deck) {
      const parts = String(deck.name).split("::");
      let node = root;
      let path = "";
      parts.forEach(function (seg, i) {
        path = i === 0 ? seg : path + "::" + seg;
        let child = node.index[path];
        if (!child) {
          child = {seg: seg, full: path, id: null, kids: [], index: {}};
          node.index[path] = child;
          node.kids.push(child);
        }
        node = child;
      });
      node.id = parseInt(deck.id, 10);
    });
    return root;
  }

  /** All deck ids in a node's subtree (the node + every descendant). */
  function subtreeIds(node) {
    let ids = node.id != null ? [node.id] : [];
    node.kids.forEach(function (kid) {
      ids = ids.concat(subtreeIds(kid));
    });
    return ids;
  }

  /**
   * Render the deck picker as a collapsible, indented tree filtered by the search box.
   * Subdecks are hidden until their parent is expanded (a search auto-expands matches). A
   * deck's checkbox cascades to its whole subtree; "All decks" mode shows everything ticked +
   * disabled (the canonical "no restriction", persisted as []).
   */
  function renderDecks() {
    const term = (decksSearch.value || "").trim().toLowerCase();
    decksList.innerHTML = "";
    let shown = 0;

    function matches(node) {
      if (!term) {
        return true;
      }
      if (node.full.toLowerCase().indexOf(term) >= 0) {
        return true;
      }
      return node.kids.some(matches);
    }

    function renderKids(node, depth) {
      node.kids.forEach(function (child) {
        if (!matches(child)) {
          return;
        }
        shown += 1;
        decksList.appendChild(deckRow(child, depth, term));
        const expanded = term ? true : !!deckExpanded[child.full];
        if (child.kids.length && expanded) {
          renderKids(child, depth + 1);
        }
      });
    }

    if (deckTree) {
      renderKids(deckTree, 0);
    }
    decksEmpty.textContent =
      allDecks.length === 0
        ? t("No decks in this collection.", "Bộ sưu tập này chưa có deck nào.")
        : shown === 0
          ? t("No deck matches “{query}”.", "Không có deck nào khớp “{query}”.", {
            query: decksSearch.value,
          })
          : "";
    decksAll.checked = deckAllMode;
    updateDecksSummary();
  }

  /**
   * Build one tree row: an expand toggle (for nodes with children), a cascading checkbox, and
   * the deck's leaf name, indented by depth.
   * @param {!Object} node The deck node.
   * @param {number} depth Indent level.
   * @param {string} term The active search term (forces expansion when set).
   * @return {!HTMLElement}
   */
  function deckRow(node, depth, term) {
    const row = document.createElement("div");
    row.className = "sn-decks-row";
    row.style.paddingLeft = 6 + depth * 18 + "px";

    const tog = document.createElement("span");
    tog.className = "sn-deck-tog";
    if (node.kids.length) {
      tog.textContent = term || deckExpanded[node.full] ? "▾" : "▸";
      tog.addEventListener("click", function (e) {
        e.preventDefault();
        e.stopPropagation();
        deckExpanded[node.full] = !deckExpanded[node.full];
        renderDecks();
      });
    }

    const label = document.createElement("label");
    label.className = "sn-deck-label";
    label.title = node.full;
    const cb = makeCheckbox(
      "sn-deck-cb",
      deckAllMode || selectedDecks.indexOf(node.id) >= 0
    );
    cb.disabled = deckAllMode;
    cb.addEventListener("change", function () {
      onDeckToggle(node, cb.checked);
    });
    const span = document.createElement("span");
    span.textContent = node.seg;
    label.appendChild(cb);
    label.appendChild(span);

    row.appendChild(tog);
    row.appendChild(label);
    return row;
  }

  /**
   * Toggle a deck (and its whole subtree) in the selection; an empty selection snaps back to
   * "All decks" mode.
   * @param {!Object} node The deck node toggled.
   * @param {boolean} checked The checkbox's new state.
   */
  function onDeckToggle(node, checked) {
    subtreeIds(node).forEach(function (id) {
      const at = selectedDecks.indexOf(id);
      if (checked && at < 0) {
        selectedDecks.push(id);
      } else if (!checked && at >= 0) {
        selectedDecks.splice(at, 1);
      }
    });
    if (selectedDecks.length === 0) {
      deckAllMode = true;
    }
    renderDecks();
  }

  /** Reflect the selection in the toolbar button label ("All decks" or "N deck(s)"). */
  function updateDecksSummary() {
    const n = selectedDecks.length;
    decksBtn.textContent =
      deckAllMode || n === 0
        ? t("All decks", "Mọi deck")
        : n === 1
          ? t("1 deck", "1 deck")
          : t("{n} decks", "{n} deck", {n: n});
  }

  /**
   * Toggle a whole column from its header, PRESERVING the user's per-field selection:
   * if ANY applicable field is active, turn the column OFF but REMEMBER which fields were active;
   * if none is active, RESTORE only the remembered set (fall back to all when there's no memory).
   * So turning a column off and back on brings back exactly the fields you had — it never
   * activates a field you deliberately left off. For "lock", "active" means UNLOCKED (a lock-all
   * remembers which fields were open, and unlock-all reopens only those).
   * @param {string} col "generate" | "lock" | "overwrite"
   */
  function toggleAllColumn(col) {
    const rows = Array.prototype.slice.call(tbody.querySelectorAll("tr"));
    let items;
    if (col === "lock") {
      items = rows.map(function (tr) {
        const lock = tr.querySelector(".sn-lock");
        return {
          field: (tr.dataset.field || "").toLowerCase(),
          isActive: function () {
            return !lock.classList.contains("sn-locked");
          },
          setActive: function (on) {
            lock.classList.toggle("sn-locked", !on);
            lock.textContent = on ? "🔓" : "🔒";
            applyLockState(tr);
          }
        };
      });
    } else {
      const sel = col === "generate" ? ".sn-enabled" : ".sn-overwrite";
      items = [];
      rows.forEach(function (tr) {
        const box = tr.querySelector(sel);
        if (box && !box.disabled) {
          items.push({
            field: (tr.dataset.field || "").toLowerCase(),
            isActive: function () {
              return box.checked;
            },
            setActive: function (on) {
              box.checked = on;
              // Same reason as the graph's toggle: a scripted .checked fires nothing, so the
              // row fade would not follow a whole-column Generate toggle.
              box.dispatchEvent(new Event("change", { bubbles: true }));
            }
          });
        }
      });
    }
    const anyActive = items.some(function (i) {
      return i.isActive();
    });
    if (anyActive) {
      // Turning OFF: snapshot exactly which fields were active, then deactivate all.
      toggleMemory[col] = {};
      items.forEach(function (i) {
        if (i.isActive()) {
          toggleMemory[col][i.field] = true;
        }
        i.setActive(false);
      });
    } else {
      // Turning ON: restore only the remembered set; with no memory yet, activate all.
      const mem = toggleMemory[col];
      const hasMem = mem && Object.keys(mem).length > 0;
      items.forEach(function (i) {
        i.setActive(hasMem ? !!mem[i.field] : true);
      });
    }
  }

  /**
   * Parse a row's stored dependency list (JSON on its data-depends-on attribute).
   * @param {!HTMLElement} tr The row.
   * @return {!Array<!Object>} The depends_on entries ({field, kind}); [] if unset/invalid.
   */
  function readDependsOn(tr) {
    try {
      const parsed = JSON.parse(tr.dataset.dependsOn || "[]");
      return Array.isArray(parsed) ? parsed : [];
    } catch (e) {
      return [];
    }
  }

  /**
   * Read every table row back into a list of row payloads.
   * @return {!Array<!Object>}
   */
  function collectRows() {
    const rows = [];
    Array.prototype.forEach.call(tbody.querySelectorAll("tr"), function (tr) {
      const type = tr.querySelector(".sn-type").value;
      const sound = isTts(type);
      rows.push({
        field: tr.dataset.field,
        enabled: tr.querySelector(".sn-enabled").checked,
        type: type,
        prompt: tr.dataset.prompt || "",
        prompt_locked: tr.querySelector(".sn-lock").classList.contains("sn-locked"),
        provider: tr.querySelector(".sn-provider").value,
        model: tr.dataset.model || "",
        voice: sound ? tr.dataset.voice || "" : "",
        language: sound ? tr.dataset.language || "" : "",
        // 0 is "inherit the central rate", and is also what a text/image row posts — pace is
        // meaningless without a voice.
        speed: sound ? Number(tr.dataset.speed || 0) || 0 : 0,
        audio_split: sound ? tr.dataset.audioSplit || "" : "",
        applies_when: tr.dataset.appliesWhen || "",
        overwrite: tr.querySelector(".sn-overwrite").checked,
        depends_on: readDependsOn(tr),
        // Always posted, even when empty: field_configs_from_payload treats a MISSING key as
        // "this page cannot render chains, keep the stored one" — so a row whose chain the user
        // cleared must post [] to actually clear it.
        tools: readTools(tr)
      });
    });
    return rows;
  }
