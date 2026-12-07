/**
 * @fileoverview Smart Notes config page — Export / Import of one note type's setup.
 *
 * Export is one call. Import is three, and nothing before the last one writes: read the file
 * and report what is in it; plan what the chosen mode and mapping WOULD do and show that above
 * the button; apply. An import can rewrite prompts, drop rules and run tool code the file
 * carried, so none of that may first become visible afterwards.
 */

  const exportBtn = document.getElementById("sn-export");
  const importBtn = document.getElementById("sn-import");
  const importModal = document.getElementById("sn-import-modal");
  const importClose = document.getElementById("sn-import-close");
  const importCancel = document.getElementById("sn-import-cancel");
  const importGo = document.getElementById("sn-import-go");
  const importSummary = document.getElementById("sn-import-summary");
  const importCollision = document.getElementById("sn-import-collision");
  const importNewName = document.getElementById("sn-import-newname");
  const importNameErr = document.getElementById("sn-import-name-err");
  const importMapping = document.getElementById("sn-import-mapping");
  const importMapRows = document.getElementById("sn-import-map-rows");
  const importMapNote = document.getElementById("sn-import-map-note");
  const importResult = document.getElementById("sn-import-result");
  const importTools = document.getElementById("sn-import-tools");
  const importToolsList = document.getElementById("sn-import-tools-list");
  const importPreview = document.getElementById("sn-import-preview");
  const importPreviewList = document.getElementById("sn-import-preview-list");

  // What the last "read the file" call told us. Null when no import is in flight.
  let pendingImport = null;

  function escapeHtml(text) {
    return String(text == null ? "" : text).replace(/[&<>"']/g, function (ch) {
      return {"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;"}[ch];
    });
  }

  function importMode() {
    const picked = document.querySelector("input[name=sn-import-mode]:checked");
    return picked ? picked.value : "clone";
  }

  // -- export --------------------------------------------------------------------------
  if (exportBtn) {
    exportBtn.addEventListener("click", function () {
      const noteType = noteTypeSel ? noteTypeSel.value : "";
      if (!noteType) {
        setMsg(t("Pick a note type first.", "Hãy chọn một note type trước."), true);
        return;
      }
      exportBtn.disabled = true;
      send("export_note_type", {note_type: noteType}, function (res) {
        exportBtn.disabled = false;
        const out = typeof res === "string" ? JSON.parse(res) : res;
        if (!out || out.cancelled) return;
        if (!out.ok) {
          setMsg((out.error && esc(out.error)) || t("Export failed.", "Xuất không thành công."), true);
          return;
        }
        let msg = t("Exported {count} field rules to {path}", "Đã xuất {count} quy tắc field ra {path}", {
          count: out.fields,
          path: out.path,
        });
        if (out.tools && out.tools.length) {
          msg += " " + t("(with {count} user tool(s))", "(kèm {count} công cụ của bạn)", {count: out.tools.length});
        }
        if (out.missing_tools && out.missing_tools.length) {
          msg += " — " + t("could NOT read: {tools}", "KHÔNG đọc được: {tools}", {tools: out.missing_tools.join(", ")});
        }
        setMsg(msg, !!(out.missing_tools && out.missing_tools.length));
      });
    });
  }

  // -- import, step 1: read the file ----------------------------------------------------
  if (importBtn) {
    importBtn.addEventListener("click", function () {
      importBtn.disabled = true;
      send("read_import_file", {}, function (res) {
        importBtn.disabled = false;
        const out = typeof res === "string" ? JSON.parse(res) : res;
        if (!out || out.cancelled) return;
        if (!out.ok) {
          setMsg((out.error && esc(out.error)) || t("Could not read that file.", "Không đọc được tệp đó."), true);
          return;
        }
        pendingImport = out;
        showImportModal(out);
      });
    });
  }

  function showImportModal(info) {
    const src = info.source || {};
    const provenance = [src.machine, src.platform, src.exported_at]
      .filter(Boolean)
      .join(" · ");
    importSummary.innerHTML =
      "<div class='sn-import-name'>" + escapeHtml(info.note_type) + "</div>" +
      "<div class='sn-import-meta'>" +
      escapeHtml(
        info.source_fields
          ? t("{rules} field rules, {enabled} switched on, {fields} fields", "{rules} quy tắc field, {enabled} đang bật, {fields} field", {
            rules: info.rules,
            enabled: info.enabled,
            fields: info.source_fields.length,
          })
          : t("{rules} field rules, {enabled} switched on", "{rules} quy tắc field, {enabled} đang bật", {
            rules: info.rules,
            enabled: info.enabled,
          })
      ) +
      (provenance
        ? "<br>" + escapeHtml(t("from {source}", "từ {source}", {source: provenance}))
        : "") +
      (info.user_tools && info.user_tools.length
        ? "<br>" + escapeHtml(t("user tools: {tools}", "công cụ của bạn: {tools}", {tools: info.user_tools.join(", ")}))
        : "") +
      (info.missing_tools && info.missing_tools.length
        ? "<br><span class='sn-import-warn'>" +
          escapeHtml(t("missing tool source: {tools}", "thiếu mã nguồn công cụ: {tools}", {tools: info.missing_tools.join(", ")})) +
          "</span>"
        : "") +
      "</div>";

    importResult.hidden = true;
    importResult.innerHTML = "";
    importNameErr.hidden = true;
    importGo.disabled = false;
    importGo.textContent = t("Import", "Nhập");

    buildToolApprovals(info.carried_tools || []);

    if (info.collides) {
      importCollision.hidden = false;
      importNewName.value = uniqueName(info.note_type, info.note_type_names || []);
      buildMappingRows(info);
      syncCollisionUi();  // itself refreshes the preview
    } else {
      importCollision.hidden = true;
      refreshPreview();
    }
    importModal.hidden = false;
  }

  function buildToolApprovals(tools) {
    // Installing a carried tool RUNS it. Show the source and what it reaches for, and install
    // only what the reader ticks — the same read-and-run review the Tools tab asks for.
    const needing = tools.filter(function (tool) { return !tool.already_installed; });
    importToolsList.innerHTML = "";
    importTools.hidden = needing.length === 0;
    needing.forEach(function (tool, index) {
      const wrap = document.createElement("div");
      wrap.className = "sn-import-tool";

      const row = document.createElement("label");
      row.className = "sn-import-tool-row";
      const box = document.createElement("input");
      box.type = "checkbox";
      box.className = "sn-import-tool-approve";
      box.setAttribute("data-tool", tool.name);
      // Approving one moves it from "will not be installed" to "will run here", which is
      // exactly the kind of thing the preview above the button is for.
      box.addEventListener("change", refreshPreview);
      const text = document.createElement("span");
      text.innerHTML =
        "<span class='sn-import-tool-name'>" + escapeHtml(tool.name) + "</span> — " +
        escapeHtml(t("I have read this code and want it to run here", "Tôi đã đọc mã này và muốn nó chạy ở đây")) +
        "<div class='sn-import-tool-risks'>" +
        escapeHtml(
          tool.risks && tool.risks.length
            ? t("Reaches for: {risks}", "Có động tới: {risks}", {risks: tool.risks.join("; ")})
            : t("Only transforms text.", "Chỉ biến đổi văn bản.")
        ) +
        "</div>";
      row.appendChild(box);
      row.appendChild(text);
      wrap.appendChild(row);

      const toggle = document.createElement("button");
      toggle.type = "button";
      toggle.className = "sn-import-tool-toggle";
      toggle.textContent = t("Show the code", "Xem mã");
      const code = document.createElement("pre");
      code.className = "sn-import-tool-code";
      code.hidden = true;
      code.textContent = tool.code || "";
      toggle.addEventListener("click", function () {
        code.hidden = !code.hidden;
        toggle.textContent = code.hidden ? t("Show the code", "Xem mã") : t("Hide the code", "Ẩn mã");
      });
      wrap.appendChild(toggle);
      wrap.appendChild(code);
      importToolsList.appendChild(wrap);
      if (index === 0) code.hidden = true;
    });
  }

  function approvedTools() {
    const names = [];
    document.querySelectorAll(".sn-import-tool-approve").forEach(function (box) {
      if (box.checked) names.push(box.getAttribute("data-tool"));
    });
    return names;
  }

  function uniqueName(base, taken) {
    const used = {};
    (taken || []).forEach(function (n) { used[n] = true; });
    let candidate = base + " (imported)";
    let counter = 2;
    while (used[candidate]) candidate = base + " (imported " + counter++ + ")";
    return candidate;
  }

  function buildMappingRows(info) {
    const suggested = info.suggested_renames || {};
    const targets = info.target_fields || [];
    importMapRows.innerHTML = "";
    (info.source_fields || []).forEach(function (name) {
      const row = document.createElement("tr");
      const left = document.createElement("td");
      left.textContent = name;
      const right = document.createElement("td");
      const select = document.createElement("select");
      select.className = "sn-select sn-import-target";
      select.setAttribute("data-source", name);
      // "" is a real choice: a field with no counterpart here, whose rule is dropped.
      const skip = document.createElement("option");
      skip.value = "";
      skip.textContent = t("— not imported —", "— không nhập —");
      select.appendChild(skip);
      targets.forEach(function (target) {
        const option = document.createElement("option");
        option.value = target;
        option.textContent = target;
        if (suggested[name] === target) option.selected = true;
        select.appendChild(option);
      });
      select.addEventListener("change", describeMapping);
      right.appendChild(select);
      row.appendChild(left);
      row.appendChild(right);
      importMapRows.appendChild(row);
    });
    describeMapping();
  }

  function collectRenames() {
    const renames = {};
    const seen = {};
    let duplicate = null;
    document.querySelectorAll(".sn-import-target").forEach(function (select) {
      const target = select.value;
      if (!target) return;
      if (seen[target]) duplicate = target;
      seen[target] = true;
      renames[select.getAttribute("data-source")] = target;
    });
    return {renames: renames, duplicate: duplicate};
  }

  function describeMapping() {
    const picked = collectRenames();
    const total = document.querySelectorAll(".sn-import-target").length;
    const mapped = Object.keys(picked.renames).length;
    let note =
      total - mapped > 0
        ? t(
          "{mapped} of {total} fields mapped; the rules for the other {rest} will be dropped",
          "Đã ghép {mapped}/{total} field; quy tắc của {rest} field còn lại sẽ bị bỏ",
          {mapped: mapped, total: total, rest: total - mapped}
        )
        : t("{mapped} of {total} fields mapped", "Đã ghép {mapped}/{total} field", {mapped: mapped, total: total});
    if (picked.duplicate) {
      note = t(
        "Two incoming fields both map to “{field}” — each field here can take only one.",
        "Hai field nhập vào cùng ghép với “{field}” — mỗi field ở đây chỉ nhận được một.",
        {field: picked.duplicate}
      );
    }
    importMapNote.textContent = note;
    importMapNote.className = picked.duplicate
      ? "sn-import-note sn-import-warn"
      : "sn-import-note";
    if (importMode() === "overwrite") importGo.disabled = !!picked.duplicate;
    refreshPreview();
  }

  function syncCollisionUi() {
    const mode = importMode();
    importMapping.hidden = mode !== "overwrite";
    importNewName.disabled = mode !== "clone";
    if (mode === "overwrite") describeMapping();
    else importGo.disabled = false;
    refreshPreview();
  }

  document.querySelectorAll("input[name=sn-import-mode]").forEach(function (radio) {
    radio.addEventListener("change", syncCollisionUi);
  });
  // Typing a clone name is the one control that fires per keystroke, and each preview is a
  // pycmd round trip that re-reads the collection config. The others change once per click.
  let previewTimer = null;
  function refreshPreviewSoon() {
    if (previewTimer) clearTimeout(previewTimer);
    previewTimer = setTimeout(refreshPreview, 250);
  }
  if (importNewName) importNewName.addEventListener("input", refreshPreviewSoon);

  /** The payload the Import button would send, with no validation of its own. */
  function currentPayload() {
    const payload = {approved_tools: approvedTools()};
    if (!pendingImport.collides) {
      payload.mode = "create";
    } else if (importMode() === "clone") {
      payload.mode = "clone";
      payload.target_name = (importNewName.value || "").trim();
    } else {
      payload.mode = "overwrite";
      payload.target_name = pendingImport.note_type;
      payload.renames = collectRenames().renames;
    }
    return payload;
  }

  /**
   * Ask what importing right now would do, and show it above the Import button.
   *
   * The plan comes from the same call the apply makes, so what is shown here is what will
   * happen — not a second, hand-written description of it that can drift.
   */
  function refreshPreview() {
    if (!pendingImport || !importPreview) return;
    const payload = currentPayload();
    // While the clone name is still empty there is nothing coherent to plan; the modal's own
    // name error covers that case.
    if (payload.mode === "clone" && !payload.target_name) {
      importPreview.hidden = true;
      return;
    }
    send("preview_import", payload, function (res) {
      const out = typeof res === "string" ? JSON.parse(res) : res;
      const warnings = (out && out.warnings) || [];
      if (!out || !out.ok || (!warnings.length && !out.blocked)) {
        importPreview.hidden = true;
        return;
      }
      importPreviewList.innerHTML = "";
      const lines = out.blocked ? [out.blocked] : warnings;
      lines.forEach(function (line) {
        const item = document.createElement("li");
        item.textContent = line;
        importPreviewList.appendChild(item);
      });
      importPreview.hidden = false;
    });
  }

  function closeImport() {
    importModal.hidden = true;
    // Tell the add-on to drop the parsed bundle too: it holds the tool SOURCE the file
    // carried, and keeping a stranger's code in memory for the dialog's lifetime is not
    // something to do by omission.
    if (pendingImport) send("cancel_import", {}, function () {});
    pendingImport = null;
    if (importPreview) importPreview.hidden = true;
  }
  if (importClose) importClose.addEventListener("click", closeImport);
  if (importCancel) importCancel.addEventListener("click", closeImport);

  // -- import, step 2: apply -------------------------------------------------------------
  if (importGo) {
    importGo.addEventListener("click", function () {
      if (!pendingImport) return closeImport();
      const payload = {approved_tools: approvedTools()};
      if (!pendingImport.collides) {
        payload.mode = "create";
      } else if (importMode() === "clone") {
        const name = (importNewName.value || "").trim();
        const taken = (pendingImport.note_type_names || []).indexOf(name) !== -1;
        if (!name || taken) {
          importNameErr.textContent = name
            ? t("That name is already taken here.", "Tên đó đã có ở đây rồi.")
            : t("Give the new note type a name.", "Hãy đặt tên cho note type mới.");
          importNameErr.hidden = false;
          return;
        }
        importNameErr.hidden = true;
        payload.mode = "clone";
        payload.target_name = name;
      } else {
        const picked = collectRenames();
        if (picked.duplicate) return;
        payload.mode = "overwrite";
        payload.target_name = pendingImport.note_type;
        payload.renames = picked.renames;
      }

      importGo.disabled = true;
      importGo.textContent = t("Importing…", "Đang nhập…");
      send("apply_import", payload, function (res) {
        const out = typeof res === "string" ? JSON.parse(res) : res;
        importGo.textContent = t("Import", "Nhập");
        if (!out || !out.ok) {
          importGo.disabled = false;
          importResult.hidden = false;
          importResult.className = "sn-import-result sn-import-warn";
          importResult.textContent = (out && out.error) || t("Import failed.", "Nhập không thành công.");
          return;
        }
        renderImportResult(out);
      });
    });
  }

  function renderImportResult(out) {
    const lines = [];
    lines.push(
      out.created
        ? t("Created “{name}” with {count} field rules.", "Đã tạo “{name}” với {count} quy tắc field.", {
          name: escapeHtml(out.note_type),
          count: out.fields,
        })
        : t("Updated “{name}” with {count} field rules.", "Đã cập nhật “{name}” với {count} quy tắc field.", {
          name: escapeHtml(out.note_type),
          count: out.fields,
        })
    );
    if (out.tools && out.tools.length) {
      lines.push(
        t("Installed user tool(s): {tools}", "Đã cài công cụ của bạn: {tools}", {tools: escapeHtml(out.tools.join(", "))})
      );
    }
    if (out.unapproved_tools && out.unapproved_tools.length) {
      lines.push(
        t(
          "Not installed, because they were not ticked: {tools}. Chains using them will not run until you add them yourself.",
          "Chưa cài, vì chưa được tick: {tools}. Các chuỗi dùng chúng sẽ không chạy cho tới khi bạn tự thêm vào.",
          {tools: escapeHtml(out.unapproved_tools.join(", "))}
        )
      );
    }
    if (out.tools_failed && out.tools_failed.length) {
      // The import applied, but a chain using this tool will not run — which the user has to
      // know, or they get a field that silently never generates.
      lines.push(
        "<span class='sn-import-warn'>" +
          t(
            "These user tools could not be installed, so the chains using them will not run: {tools}",
            "Không cài được các công cụ này, nên các chuỗi dùng chúng sẽ không chạy: {tools}",
            {tools: escapeHtml(out.tools_failed.join("; "))}
          ) +
          "</span>"
      );
    }
    (out.dropped_fields || []).length &&
      lines.push(
        t("Dropped rules with no field here: {fields}", "Đã bỏ các quy tắc không có field ở đây: {fields}", {
          fields: escapeHtml(out.dropped_fields.join(", ")),
        })
      );
    (out.dropped_dependencies || []).length &&
      lines.push(
        t("Dropped dependency edges: {edges}", "Đã bỏ các cạnh phụ thuộc: {edges}", {
          edges: escapeHtml(out.dropped_dependencies.join(", ")),
        })
      );
    (out.dropped_tool_params || []).length &&
      lines.push(
        "<span class='sn-import-warn'>" +
          t(
            "These tool parameters name a field with no counterpart here, so those tools will read a field that does not exist: {params}",
            "Các tham số công cụ này gọi tên một field không có ở đây, nên các công cụ đó sẽ đọc một field không tồn tại: {params}",
            {params: escapeHtml(out.dropped_tool_params.join("; "))}
          ) +
          "</span>"
      );
    (out.unchecked_tool_params || []).length &&
      lines.push(
        t(
          "Check these tool parameters by hand — the tool did not declare them as fields: {params}",
          "Hãy tự kiểm tra các tham số công cụ này — công cụ không khai báo chúng là field: {params}",
          {params: escapeHtml(out.unchecked_tool_params.join("; "))}
        )
      );
    (out.warnings || []).forEach(function (w) { lines.push(escapeHtml(w)); });

    importResult.hidden = false;
    importResult.className = "sn-import-result";
    importResult.innerHTML = lines.join("<br>");
    importGo.disabled = true;
    // The note-type list and the table both changed underneath us. Re-list, select what was
    // just imported and load it, so the user is looking at the result rather than at the
    // stale render that was on screen when they opened the file.
    send("list_note_types", {}, function (names) {
      fill(noteTypeSel, names || [], out.note_type);
      loadNoteType();
    });
  }
