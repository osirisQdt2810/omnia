
  /**
   * Smart Notes config page — part 4 of 6 of the page IIFE.
   * The prompt-editor popup (a plain in-page overlay, not a nested webview) plus the
   * Preview/Improve actions it and the row ▶ button share. Improve and Preview run off the Qt
   * main thread, so their results arrive through the window.__sn*Result push hooks rather than
   * the synchronous bridge callback.
   */

  // The row currently open in the editor (null when the popup is closed).
  let modalRow = null;

  // --- image lightbox --------------------------------------------------------------
  // Generated images are shown as a line + a "Preview" button (never inlined — a full-res
  // picture overflows the dialog and breaks the layout). The button opens this borderless
  // overlay across the whole Smart Notes UI; click anywhere or press Esc to close.
  /**
   * Open the full-screen image lightbox for a data URI.
   * @param {string} src The image data URI.
   */
  function openLightbox(src) {
    if (!src) {
      return;
    }
    lightboxImg.src = src;
    lightbox.hidden = false;
  }

  function closeLightbox() {
    lightbox.hidden = true;
    lightboxImg.src = "";
  }

  lightbox.addEventListener("click", closeLightbox);
  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape" && !lightbox.hidden) {
      closeLightbox();
    }
  });

  /**
   * Build an image-result block: a "🖼️ <message>" line + a Preview button that opens the
   * lightbox. Used by the prompt-editor preview (the AI settings playground keeps a copy), so a
   * generated image is presented identically and never overflows.
   * @param {!Object} payload {image: dataURI, message}.
   * @return {!HTMLElement}
   */
  function imageResultNode(payload) {
    const wrap = document.createElement("div");
    wrap.className = "sn-img-result";
    const line = document.createElement("div");
    line.textContent = "🖼️ " + (payload.message || t("Image generated.", "Đã tạo ảnh."));
    wrap.appendChild(line);
    if (payload.image) {
      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "sn-btn sn-img-preview";
      btn.textContent = t("🔍 Preview image", "🔍 Xem ảnh");
      btn.addEventListener("click", function () {
        openLightbox(payload.image);
      });
      wrap.appendChild(btn);
    }
    return wrap;
  }

  // The few named entities a field or a model actually writes; numeric ones are decoded too.
  // `&nbsp;` is a PLAIN space here, as in core/language/notes/text.py.
  const NAMED_ENTITIES = {amp: "&", lt: "<", gt: ">", quot: '"', apos: "'", nbsp: " "};

  /**
   * Turn a field value or a model's output into the readable text a person would see, for the
   * preview only (the stored value is untouched). Comments go; `<br>` breaks the line; each
   * `<li>` is a line of its own — "• " in a list, "1. ", "2. " in an ordered one; every other
   * tag goes and entities are decoded. The ends of `<p>`, `<div>` and lists are BLOCK breaks,
   * which, as in a browser, merge with a block break next to them (two lists in a row are not
   * a blank line apart) — a `<br>` or a newline the text itself holds is kept. Whitespace
   * around block tags is the source's layout, not text, so it is dropped first.
   * Pure string work: nothing is parsed into the DOM, so no markup can create an element.
   * @param {?string} markup The raw value.
   * @return {string}
   */
  function readableText(markup) {
    const BLOCK = "\u0001"; // a block break, until runs of them merge into one newline
    let text = String(markup || "")
      .replace(/\u0001/g, "")
      .replace(/<!--[\s\S]*?(?:-->|$)/g, "")
      // Bounded, not `\s*`: an unbounded run of whitespace with no tag nearby (a field or a
      // model output that is mostly blank lines) made the global match retry its greedy scan
      // at every one of those characters before failing, which is O(n^2) on the whitespace
      // run's length — 200KB of blank text alone took ~16s. 200 spaces of real indentation
      // around one tag does not happen; whatever runs longer than that is left as text.
      .replace(/\s{0,200}(<\/?(?:br|p|div|ul|ol|li)\b[^>]*>)\s{0,200}/gi, "$1")
      .replace(/<ol\b[^>]*>([\s\S]*?)(?:<\/ol\s*>|$)/gi, function (whole, items) {
        let n = 0;
        return (
          items.replace(/<li\b[^>]*>/gi, function () {
            n += 1;
            return BLOCK + n + ". ";
          }) + BLOCK
        );
      })
      .replace(/<li\b[^>]*>/gi, BLOCK + "• ")
      .replace(/<\/(?:p|div|ul)\s*>/gi, BLOCK)
      .replace(/<br\s*\/?>/gi, "\n")
      .replace(/<[^>]*>/g, "")
      .replace(/\u0001+/g, "\n")
      .replace(/&(#x[0-9a-f]+|#[0-9]+|[a-z]+);/gi, function (whole, code) {
        if (code.charAt(0) !== "#") {
          const named = NAMED_ENTITIES[code.toLowerCase()];
          return named === undefined ? whole : named;
        }
        const hex = code.charAt(1).toLowerCase() === "x";
        const point = parseInt(code.slice(hex ? 2 : 1), hex ? 16 : 10);
        return point > 0 && point <= 0x10ffff ? String.fromCodePoint(point) : whole;
      });
    text = text
      .split("\n")
      .map(function (line) {
        return line.trim();
      })
      .join("\n");
    return text.replace(/\n{3,}/g, "\n\n").trim();
  }

  /**
   * Build the "inputs" block for a preview result: the fields this generation READ ({{Field}}) and
   * the sample values it ran against — so the user sees the INPUT, not just the output. Values are
   * user content, so they go in as readable text via textContent (never innerHTML). Returns null
   * when there are no inputs (e.g. an empty-prompt field with no source) so callers can skip it.
   * @param {?Array<!Object>} inputs [{field, value}] from the preview payload.
   * @return {?HTMLElement}
   */
  function inputsResultNode(inputs) {
    if (!inputs || !inputs.length) {
      return null;
    }
    const wrap = document.createElement("div");
    wrap.className = "sn-preview-inputs";
    const label = document.createElement("div");
    label.className = "sn-preview-inputs-label";
    label.textContent = t("Ran on these input fields:", "Đã chạy trên các field đầu vào này:");
    wrap.appendChild(label);
    inputs.forEach(function (inp) {
      const row = document.createElement("div");
      row.className = "sn-preview-input";
      const name = document.createElement("span");
      name.className = "sn-preview-input-field";
      name.textContent = "{{" + inp.field + "}}";
      const val = document.createElement("span");
      val.className = "sn-preview-input-value";
      const text = readableText(inp.value);
      if (text) {
        val.textContent = text;
      } else {
        // A value of markup alone (a picture, a sound) is not empty, it just has no words.
        val.textContent = inp.value
          ? t("(no text)", "(không có chữ)")
          : t("(empty)", "(trống)");
        val.classList.add("sn-preview-input-empty");
      }
      row.appendChild(name);
      row.appendChild(val);
      wrap.appendChild(row);
    });
    return wrap;
  }

  /**
   * Open the prompt editor for a row: seed the textarea + the {{Field}} reference hint.
   * @param {!HTMLTableRowElement} tr The row whose prompt is being edited.
   */
  function openPromptEditor(tr) {
    modalRow = tr;
    modalTitle.textContent = t("Edit prompt — {field}", "Sửa prompt — {field}", {
      field: tr.dataset.field,
    });
    modalPrompt.value = tr.dataset.prompt || "";
    setModalMsg("", false);
    setModalResult("", false);
    modalFields.textContent = fieldRefHint(tr.dataset.field);
    refreshModalWarn(); // surface a bad {{ref}} / brace right away on an already-saved prompt
    modal.hidden = false;
    modalPrompt.focus();
  }

  /** Close the editor without touching the row. */
  function closeModal() {
    modal.hidden = true;
    modalRow = null;
  }

  /**
   * The "Reference fields: {{Base}} {{Other}} …" hint for the field being edited.
   * @param {string} field The field currently edited (excluded from the list).
   * @return {string}
   */
  function fieldRefHint(field) {
    const names = [baseSel.value];
    Array.prototype.forEach.call(tbody.querySelectorAll("tr"), function (tr) {
      if (tr.dataset.field !== field) {
        names.push(tr.dataset.field);
      }
    });
    const refs = names
      .filter(Boolean)
      .map(function (n) {
        return "{{" + n + "}}";
      });
    return refs.length
      ? t("Reference fields: {refs}", "Field có thể gọi: {refs}", {refs: refs.join("  ")})
      : "";
  }

  /** A lower-cased set of every field name that exists on this note type (base + all rows). */
  function knownFieldsLower() {
    const set = {};
    const add = function (name) {
      const key = (name || "").trim().toLowerCase();
      if (key) {
        set[key] = true;
      }
    };
    add(baseSel.value);
    Array.prototype.forEach.call(tbody.querySelectorAll("tr"), function (tr) {
      add(tr.dataset.field);
    });
    return set;
  }

  /**
   * Validate the editor's prompt (the guard rail for direct prompt edits): report ``{{Field}}``
   * references to fields that DON'T exist on this note type, and a broken placeholder. Broken
   * is decided from the placeholders, not by counting braces: once every cloze marker
   * (``{{c1::…}}``) and every well-formed ``{{name}}`` is taken out, any ``{{`` left over was
   * opened and never closed (``{{Word``, ``{{Word}``) or names no field (``{{ }}``). A stray
   * ``}}`` is fine — a prompt may show the model literal JSON, whose nested objects end in
   * ``}}``. Mirrors ``validate_brace_syntax`` in ``engine/interpolation.py``.
   * @param {string} prompt The prompt text to validate.
   * @return {!Object} ``{unknown: [displayRef, ...], syntaxBad: boolean}``.
   */
  function promptRefIssues(prompt) {
    const text = prompt || "";
    const known = knownFieldsLower();
    const unknown = [];
    const seen = {};
    const re = /\{\{(?!c\d+::)([^{}]+)\}\}/g;
    let match;
    while ((match = re.exec(text))) {
      const name = match[1].trim();
      const lc = name.toLowerCase();
      if (!lc || known[lc] || seen[lc]) {
        continue;
      }
      seen[lc] = true;
      unknown.push("{{" + name + "}}");
    }
    const rest = text
      .replace(/\{\{c\d+::[\s\S]*?\}\}/g, "")
      .replace(/\{\{([^{}]*)\}\}/g, function (whole, name) {
        return name.trim() ? "" : whole;
      });
    return {unknown: unknown, syntaxBad: rest.indexOf("{{") !== -1};
  }

  /**
   * Guard for an IMAGE field's prompt. An image field's prompt is sent VERBATIM to the image model
   * as the picture description, so it must DESCRIBE the image — not instruct the model to WRITE OUT
   * a text prompt. Auto-prompt/Improve, being text-oriented, tend to produce "meta-prompts" ("…
   * generate an image generation prompt … output ONLY the prompt text") that make the image model
   * return text instead of a picture (finishReason=STOP). Flag the tell-tale phrasings.
   * @param {string} prompt The prompt text.
   * @return {string} A short problem clause, or "" when the prompt looks like a real image brief.
   */
  function imagePromptIssue(prompt) {
    const text = (prompt || "").toLowerCase();
    if (!text.trim()) {
      return "";
    }
    if (/output\s+only\b[^.]{0,60}\b(prompt|text)\b/.test(text)) {
      return t(
        "it tells the model to “output only … text/prompt”",
        "nó bảo model “chỉ xuất … văn bản/prompt”"
      );
    }
    if (/\bimage[\s-]?(generation\s+)?prompt\b/.test(text)) {
      return t(
        "it asks the model to write an image PROMPT (text)",
        "nó yêu cầu model viết một PROMPT hình ảnh (văn bản)"
      );
    }
    if (/\b(dall[\s-]?e|dall·e|midjourney|stable\s+diffusion)\b/.test(text)) {
      return t(
        "it writes a prompt for another image tool (DALL·E / Midjourney)",
        "nó viết prompt cho một công cụ tạo ảnh khác (DALL·E / Midjourney)"
      );
    }
    return "";
  }

  /** The kind (text|image|tts) of the row being edited, from its Type picker ("" if none). */
  function modalKind() {
    if (!modalRow) {
      return "";
    }
    const sel = modalRow.querySelector(".sn-type");
    return sel ? sel.value : "";
  }

  /**
   * Refresh the editor's guard-rail warning band from the current prompt. Returns true ONLY for a
   * BLOCKING issue (an unknown field ref or a broken placeholder), so Save can refuse. The image-prompt
   * heuristic is ADVISORY: it still shows its warning band but must NOT block Save (a valid image
   * brief can legitimately contain a flagged style word like "midjourney").
   * @return {boolean}
   */
  function refreshModalWarn() {
    if (!modalWarn) {
      return false;
    }
    const issues = promptRefIssues(modalPrompt.value);
    const parts = [];
    let blocking = false;
    if (issues.syntaxBad) {
      parts.push(t(
        "A <b>{{ }}</b> placeholder is broken — a <b>{{</b> is never closed, or names no field.",
        "Có chỗ <b>{{ }}</b> bị hỏng — một <b>{{</b> chưa được đóng, hoặc không ghi tên field."
      ));
      blocking = true;
    }
    if (issues.unknown.length) {
      parts.push(
        t(
          "Not a field on this note type: <b>{refs}</b> — fix or remove it (it won’t be filled in).",
          "Không phải field của note type này: <b>{refs}</b> — hãy sửa hoặc xóa đi (nó sẽ không được điền).",
          {refs: issues.unknown.map(esc).join(" ")}
        )
      );
      blocking = true;
    }
    if (modalKind() === "image") {
      const imgIssue = imagePromptIssue(modalPrompt.value);
      if (imgIssue) {
        // Advisory only — warn, but don't set `blocking` (don't gate Save on a heuristic).
        parts.push(
          t(
            "This is an <b>image</b> field — its prompt is sent to the image model AS the picture description, but this one reads like a text prompt ({issue}), so the model returns text, not a picture. Describe the image directly, e.g. “A photorealistic photo of {{Word}} …”.",
            "Đây là field <b>hình ảnh</b> — prompt của nó được gửi tới model hình ảnh để LÀM mô tả bức ảnh, nhưng prompt này đọc như một prompt văn bản ({issue}), nên model trả về chữ chứ không phải ảnh. Hãy mô tả thẳng bức ảnh, ví dụ “A photorealistic photo of {{Word}} …”.",
            {issue: esc(imgIssue)}
          )
        );
      }
    }
    if (parts.length) {
      modalWarn.innerHTML = "⚠ " + parts.join("<br>⚠ ");
      modalWarn.hidden = false;
      return blocking;
    }
    modalWarn.hidden = true;
    return false;
  }

  /**
   * Set the editor's status line.
   * @param {string} html Message HTML (empty clears).
   * @param {boolean} isErr Render as an error.
   */
  function setModalMsg(html, isErr) {
    modalMsg.className = "sn-msg" + (isErr ? " sn-err" : "");
    modalMsg.innerHTML = html || "";
  }

  /**
   * Set the editor's result area.
   * @param {string} html Result HTML (empty clears).
   * @param {boolean} isErr Render as an error.
   */
  function setModalResult(html, isErr) {
    modalResult.className = "sn-modal-result" + (isErr ? " sn-err" : "");
    modalResult.innerHTML = html || "";
  }

  /**
   * Build the `preview` op payload for a row, optionally overriding the prompt with the text
   * currently in the editor.
   * @param {!HTMLTableRowElement} tr The row to preview.
   * @param {?string} promptOverride The in-editor prompt, or null to use the saved one.
   * @return {!Object}
   */
  function previewPayload(tr, promptOverride) {
    const type = tr.querySelector(".sn-type").value;
    const sound = isTts(type);
    return {
      note_type: noteTypeSel.value,
      base_field: baseSel.value,
      field: tr.dataset.field,
      type: type,
      prompt: promptOverride !== null ? promptOverride : tr.dataset.prompt || "",
      provider: tr.querySelector(".sn-provider").value,
      model: tr.dataset.model || "",
      voice: sound ? tr.dataset.voice || "" : "",
      language: sound ? tr.dataset.language || "" : "",
      // The row's tool chain, so a preview runs the SAME tools generation will: without it a
      // row configured "cloze → ai" would always preview the AI path and cost a call the real
      // run never makes.
      tools: readTools(tr),
      decks: selectedDeckIds()
    };
  }

  /**
   * Preview a row from its ▶ button (result shown in its row under the toolbar; audio is played).
   * @param {!HTMLTableRowElement} tr The row to preview.
   */
  function previewRow(tr) {
    // NO lock check. Preview only READS the row and generates a throwaway sample — it writes
    // nothing to the note and nothing to the row — so the lock, which exists to stop the
    // auto-smart generator overwriting a hand-written prompt, has no business blocking it.
    //
    // It used to return here, and that was survivable only while the cell was also blurred by
    // `sn-lockable`: the button plainly looked frozen. Freeing the cell (the lock now covers
    // just Type and Prompt) turned the same early return into a DEAD BUTTON — fully lit,
    // clicking it did nothing at all, not even an error.
    setMsg(
      '<span class="sn-spin"></span>' +
        t("Previewing {field}…", "Đang xem trước {field}…", {field: esc(tr.dataset.field)}),
      false
    );
    send("preview", previewPayload(tr, null), null);
  }

  modalClose.addEventListener("click", closeModal);
  modalCancel.addEventListener("click", closeModal);
  // Live guard rail: re-validate the prompt's refs/braces as the user types.
  modalPrompt.addEventListener("input", refreshModalWarn);
  modal.addEventListener("click", function (e) {
    if (e.target === modal) {
      closeModal();
    }
  });

  modalSave.addEventListener("click", function () {
    // Guard rail: refuse to save a prompt that references a non-existent field or has a broken
    // {{ }} placeholder — the warning band says what's wrong; fix it (or remove the ref) and Save
    // again.
    if (modalRow && refreshModalWarn()) {
      return;
    }
    if (modalRow) {
      const oldPrompt = modalRow.dataset.prompt || "";
      const newPrompt = modalPrompt.value;
      modalRow.dataset.prompt = newPrompt;
      updatePromptSummary(modalRow);
      maybeClassifyDeps(modalRow, oldPrompt, newPrompt);
    }
    closeModal();
  });

  /**
   * After a prompt is saved, kick off the prompt→graph dependency sync (Feature 1) when the
   * prompt actually changed and references at least one field — the off-thread classifier labels
   * the new refs hard/soft and the result recolours the graph via window.__snDepsResult.
   * @param {!HTMLTableRowElement} tr The row whose prompt was saved.
   * @param {string} oldPrompt The prompt before this save.
   * @param {string} newPrompt The prompt after this save.
   */
  function maybeClassifyDeps(tr, oldPrompt, newPrompt) {
    // Skip when unchanged or there's no FIELD ref. The negative lookahead mirrors Python's
    // extract_field_refs so a cloze-only prompt ({{c1::…}}) doesn't fire a no-op classify.
    if (newPrompt === oldPrompt || !/\{\{(?!c\d+::)[^{}]+\}\}/.test(newPrompt)) {
      return;
    }
    setMsg(
      '<span class="sn-spin"></span>' +
        t("↻ Updating dependencies…", "↻ Đang cập nhật phụ thuộc…"),
      false
    );
    send(
      "classify_deps",
      {
        note_type: noteTypeSel.value,
        base_field: baseSel.value,
        rows: [
          {
            field: tr.dataset.field,
            prompt: newPrompt,
            depends_on: readDependsOn(tr)
          }
        ]
      },
      null
    );
  }

  // ✨ Improve (mechanism X): rewrite the rough prompt in the editor into a polished one.
  modalImprove.addEventListener("click", function () {
    if (!modalRow) {
      return;
    }
    modalImprove.disabled = true;
    setModalMsg(
      '<span class="sn-spin"></span>' + t("Improving the prompt…", "Đang cải thiện prompt…"),
      false
    );
    send(
      "improve_prompt",
      {
        note_type: noteTypeSel.value,
        base_field: baseSel.value,
        field: modalRow.dataset.field,
        prompt: modalPrompt.value,
        type: modalKind()
      },
      null
    );
  });

  /**
   * Receive an Improve result (off-thread). Updates the editor when still open for the field,
   * otherwise writes straight into the row.
   * @param {string} field The field the result is for.
   * @param {?Object} res {prompt} on success, {error} on failure.
   */
  window.__snImproveResult = function (field, res) {
    modalImprove.disabled = false;
    if (res && res.prompt) {
      if (modalRow && modalRow.dataset.field === field && !modal.hidden) {
        modalPrompt.value = res.prompt;
        refreshModalWarn(); // the prompt just changed — re-evaluate the guard band, don't leave it stale
        setModalMsg(
          t("Improved — review and Save prompt.", "Đã cải thiện — xem lại rồi bấm Lưu prompt."),
          false
        );
      } else {
        const tr = rowByField(field);
        if (tr) {
          tr.dataset.prompt = res.prompt;
          updatePromptSummary(tr);
        }
      }
    } else {
      setModalMsg(
        esc((res && res.error) || t("Improve failed — see logs.", "Improve không thành công — xem log.")),
        true
      );
    }
  };

  // ▶ Preview from inside the editor (uses the in-editor prompt text).
  modalPreview.addEventListener("click", function () {
    if (!modalRow) {
      return;
    }
    modalPreview.disabled = true;
    setModalMsg(
      '<span class="sn-spin"></span>' + t("Generating a preview…", "Đang tạo bản xem trước…"),
      false
    );
    send("preview", previewPayload(modalRow, modalPrompt.value), null);
  });

  /**
   * Receive a Preview result (off-thread). Shows it in the editor when open for the field,
   * otherwise in the footer's preview row under the toolbar (an error stays on the footer line).
   * @param {string} field The field the result is for.
   * @param {?Object} res {kind, text|message} on success, {error} on failure.
   */
  window.__snPreviewResult = function (field, res) {
    modalPreview.disabled = false;
    const inModal = modalRow && modalRow.dataset.field === field && !modal.hidden;
    if (!res || res.error) {
      // The error can be ProviderError text (untrusted) written into an innerHTML sink — escape
      // it so it renders as text, not markup.
      const msg = esc(
        (res && res.error) || t("Preview failed — see logs.", "Xem trước không thành công — xem log.")
      );
      if (inModal) {
        setModalMsg("", false);
        setModalResult(msg, true);
      } else {
        setMsg(msg, true);
      }
      return;
    }
    // Success: render the INPUT fields it ran on (when present) ABOVE the generated output, as DOM
    // nodes so user field values are safely escaped. Same layout in the modal and in the footer,
    // where it takes its own full-width row under the toolbar (never a flex sibling of the
    // buttons, which a short result such as an audio line used to squeeze in beside).
    const container = inModal ? modalResult : previewEl;
    if (inModal) {
      setModalMsg("", false);
      modalResult.className = "sn-modal-result";
    } else {
      setMsg("", false);
      previewEl.hidden = false;
    }
    container.textContent = "";
    const inputsNode = inputsResultNode(res.inputs);
    if (inputsNode) {
      container.appendChild(inputsNode);
    }
    if (res.kind === "image") {
      // Don't inline the (often huge) image — a line + a Preview button (lightbox).
      container.appendChild(imageResultNode(res));
      return;
    }
    const out = document.createElement("div");
    out.className = "sn-preview-output";
    if (res.kind === "text") {
      // Model output as readable TEXT, never HTML (XSS guard).
      out.textContent = readableText(res.text) || t("(empty result)", "(kết quả trống)");
    } else if (res.kind === "tts") {
      out.textContent = "🔊 " + (res.message || t("Audio preview played.", "Đã phát bản nghe thử."));
    } else {
      out.textContent = "🖼️ " + (res.message || t("Image generated.", "Đã tạo ảnh."));
    }
    container.appendChild(out);
  };
