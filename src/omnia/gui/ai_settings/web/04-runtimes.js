
  /**
   * AI settings page — part 4 of 6 of the page IIFE.
   * The Native runtimes subtab's "Other runtimes": Omnia's own runtimes (the audio codec)
   * installed into an isolated venv; omnia-infer has a row and a model list of its own.
   */

  // --- Other runtimes (ADR-005) --------------------------------------------------------
  // Omnia's own runtimes installed into an isolated venv. Each row is a checkbox
  // (checked = installed) + a status line. Ticking installs and unticking uninstalls, both
  // OFF-THREAD: the outcome is pushed back through window.__snNativeRuntime* (an uninstall can
  // take seconds on Windows, waiting for the runtime's processes to let go of its files).

  // Name → "install" | "uninstall" for each operation in flight. Re-opening the Native runtimes
  // subtab re-renders rows from the server payload (which shows neither); without this an
  // in-flight row would render enabled and a second click would fire a concurrent operation.
  const nativeInFlight = new Map();
  // Name → what the last uninstall could not delete, shown under the row until its next toggle.
  const nativeNotices = new Map();

  const NATIVE_BUSY = {
    install: function () { return t("Installing…", "Đang cài…"); },
    uninstall: function () { return t("Uninstalling…", "Đang gỡ cài đặt…"); },
  };

  /** Fetch the registered native runtimes and (re)render the panel. */
  function loadNativeRuntimes() {
    send("native_runtimes", {}, renderNativeRuntimes);
  }

  /**
   * Render the grouped native-runtime rows into #sn-native-list.
   * @param {?Object} res {sections: [{section, runtimes: [{name, label, size_hint, installed}]}]}.
   */
  function renderNativeRuntimes(res) {
    nativeListEl.innerHTML = "";
    const sections = (res && res.sections) || [];
    if (!sections.length) {
      nativeListEl.innerHTML =
        '<div class="sn-acct-empty">' +
        esc(t("No native runtimes available.", "Không có runtime cục bộ nào.")) +
        "</div>";
      return;
    }
    // One heading for them all: omnia-infer, above, is the runtime that runs models.
    const head = document.createElement("div");
    head.className = "sn-native-section";
    head.textContent = t("Other runtimes", "Runtime khác").toUpperCase();
    nativeListEl.appendChild(head);
    sections.forEach(function (group) {
      (group.runtimes || []).forEach(function (rt) {
        nativeListEl.appendChild(nativeRuntimeRow(rt));
      });
    });
  }

  /**
   * Build one runtime row: a checkbox (checked = installed) + label/size + a status line.
   * @param {!Object} rt {name, label, size_hint, installed}.
   * @return {!HTMLElement}
   */
  function nativeRuntimeRow(rt) {
    const row = document.createElement("label");
    row.className = "sn-native-row";
    row.dataset.name = rt.name;

    // An operation in flight for this runtime wins over the (stale) server ``installed`` flag:
    // render it disabled, switched the way it is going, with its busy line, so a re-render
    // can't fire a second operation.
    const inFlight = nativeInFlight.get(rt.name);

    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "sn-native-toggle";
    check.checked = inFlight ? inFlight === "install" : !!rt.installed;
    check.disabled = !!inFlight;
    check.title = rt.installed
      ? t("Remove this runtime", "Gỡ runtime này")
      : t("Install this runtime", "Cài runtime này");

    const main = document.createElement("div");
    main.className = "sn-native-main";
    const label = document.createElement("div");
    label.className = "sn-native-label";
    label.textContent = rt.label;
    const size = document.createElement("div");
    size.className = "sn-native-size";
    size.textContent = rt.size_hint || "";
    const status = document.createElement("div");
    status.className = "sn-native-status";
    if (inFlight) {
      setNativeBusy(status, inFlight);
    } else {
      setNativeStatus(
        status,
        rt.installed ? t("Installed ✓", "Đã cài ✓") : t("Not installed", "Chưa cài"),
        rt.installed
      );
    }
    const notice = document.createElement("div");
    notice.className = "sn-native-size sn-native-notice";
    notice.textContent = nativeNotices.get(rt.name) || "";
    main.appendChild(label);
    main.appendChild(size);
    main.appendChild(status);
    main.appendChild(notice);

    check.addEventListener("change", function () {
      const op = check.checked ? "install" : "uninstall";
      check.disabled = true;
      nativeInFlight.set(rt.name, op);
      nativeNotices.delete(rt.name);
      notice.textContent = "";
      setNativeBusy(status, op);
      send("set_native_runtime", {name: rt.name, enabled: op === "install"}, null);
    });

    // Content on the left, the toggle on the right (the row is space-between).
    row.appendChild(main);
    row.appendChild(check);
    return row;
  }

  /**
   * Set a runtime row's status line (text or HTML), styling it as installed/idle/error.
   * @param {!HTMLElement} el The status node.
   * @param {string} text The status content.
   * @param {boolean} ok Whether to style it as installed (accent).
   * @param {boolean=} html Whether `text` is HTML (e.g. the spinner) vs plain text.
   * @param {boolean=} isErr Whether to style it as an error.
   */
  function setNativeStatus(el, text, ok, html, isErr) {
    el.className =
      "sn-native-status" + (ok ? " sn-native-ok" : "") + (isErr ? " sn-err" : "");
    if (html) {
      el.innerHTML = text;
    } else {
      el.textContent = text;
    }
  }

  /**
   * Show an operation in flight on a runtime's status line: a spinner and its busy text.
   * @param {!HTMLElement} el The status node.
   * @param {string} op "install" or "uninstall".
   */
  function setNativeBusy(el, op) {
    setNativeStatus(el, NATIVE_BUSY[op](), false);
    const spin = document.createElement("span");
    spin.className = "sn-spin";
    el.insertBefore(spin, el.firstChild);
  }

  /** Find a native-runtime row's status node by runtime name. */
  function nativeStatusFor(name) {
    const row = nativeListEl.querySelector('.sn-native-row[data-name="' + name + '"]');
    return row ? row.querySelector(".sn-native-status") : null;
  }

  /**
   * Receive an install progress line (off-thread) and show it on the runtime's status.
   * @param {string} name The runtime name.
   * @param {string} msg The progress line.
   */
  window.__snNativeRuntimeProgress = function (name, msg) {
    const status = nativeStatusFor(name);
    if (status) {
      // The backend message is already a full phrase ("creating runtime environment…",
      // "installing … (this may take a while)") — show it as-is, no "Installing…" prefix.
      setNativeStatus(status, '<span class="sn-spin"></span>' + esc(msg), false, true);
    }
  };

  /**
   * Receive the final install/uninstall outcome (off-thread) and sync the row to it.
   * @param {string} name The runtime name.
   * @param {?Object} res {installed, error?, notice?}: `installed` is what is on disk now, an
   *     `error` says the operation failed, a `notice` names what an uninstall left behind.
   */
  window.__snNativeRuntimeDone = function (name, res) {
    res = res || {};
    nativeInFlight.delete(name);
    if (res.notice) {
      nativeNotices.set(name, res.notice);
    } else {
      nativeNotices.delete(name);
    }
    const row = nativeListEl.querySelector('.sn-native-row[data-name="' + name + '"]');
    if (!row) {
      return;
    }
    const check = row.querySelector(".sn-native-toggle");
    const status = row.querySelector(".sn-native-status");
    check.disabled = false;
    check.checked = !!res.installed;
    if (res.error) {
      setNativeStatus(status, t("Error: {error}", "Lỗi: {error}", {error: res.error}), false, false, true);
    } else if (res.installed) {
      setNativeStatus(status, t("Installed ✓", "Đã cài ✓"), true);
    } else {
      setNativeStatus(status, t("Not installed", "Chưa cài"), false);
    }
    row.querySelector(".sn-native-notice").textContent = res.notice || "";
  };
