
  /**
   * AI settings page — part 4 of 6 of the page IIFE.
   * The Native runtimes subtab: optional local engines installed into an isolated venv.
   */

  // --- Native runtimes (ADR-005) -------------------------------------------------------
  // Optional local engines (TTS/...) installed into an isolated venv. Each row is a checkbox
  // (checked = installed) + a status line. Ticking installs OFF-THREAD (the result is pushed
  // back through window.__snNativeRuntime*); unticking uninstalls (fast, synchronous callback).

  // Names with an install in flight. Re-opening the Native runtimes subtab re-renders rows from
  // the server payload (installed=false during an install); without this an in-flight row would
  // render enabled+unchecked and a second click would fire a concurrent install.
  const nativeInFlight = new Set();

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
    sections.forEach(function (group) {
      const head = document.createElement("div");
      head.className = "sn-native-section";
      // The section's title in the page's language, from Python; the id is the fallback.
      head.textContent = (group.title || group.section || "").toUpperCase();
      nativeListEl.appendChild(head);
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

    // An install in flight for this runtime wins over the (stale) server ``installed`` flag:
    // render it checked + disabled + "Installing…" so a re-render can't fire a second install.
    const inFlight = nativeInFlight.has(rt.name);

    const check = document.createElement("input");
    check.type = "checkbox";
    check.className = "sn-native-toggle";
    check.checked = inFlight || !!rt.installed;
    check.disabled = inFlight;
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
      setNativeStatus(status, '<span class="sn-spin"></span>' + esc(t("Installing…", "Đang cài…")), false, true);
    } else {
      setNativeStatus(
        status,
        rt.installed ? t("Installed ✓", "Đã cài ✓") : t("Not installed", "Chưa cài"),
        rt.installed
      );
    }
    main.appendChild(label);
    main.appendChild(size);
    main.appendChild(status);

    check.addEventListener("change", function () {
      if (check.checked) {
        check.disabled = true;
        nativeInFlight.add(rt.name);
        setNativeStatus(status, '<span class="sn-spin"></span>' + esc(t("Installing…", "Đang cài…")), false, true);
        send("set_native_runtime", {name: rt.name, enabled: true}, null);
      } else {
        setNativeStatus(status, t("Removing…", "Đang gỡ…"), false);
        send("set_native_runtime", {name: rt.name, enabled: false}, function (r) {
          setNativeStatus(status, t("Not installed", "Chưa cài"), false);
          if (r && r.error) {
            setNativeStatus(status, t("Error: {error}", "Lỗi: {error}", {error: r.error}), false, false, true);
            check.checked = true;  // uninstall failed → it's still installed
          }
        });
      }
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
   * Receive the final install outcome (off-thread): installed ✓ or an error; sync the checkbox.
   * @param {string} name The runtime name.
   * @param {?Object} res {installed} on success, {installed:false, error} on failure.
   */
  window.__snNativeRuntimeDone = function (name, res) {
    nativeInFlight.delete(name);
    const row = nativeListEl.querySelector('.sn-native-row[data-name="' + name + '"]');
    if (!row) {
      return;
    }
    const check = row.querySelector(".sn-native-toggle");
    const status = row.querySelector(".sn-native-status");
    check.disabled = false;
    if (res && res.installed) {
      check.checked = true;
      setNativeStatus(status, t("Installed ✓", "Đã cài ✓"), true);
    } else {
      check.checked = false;
      setNativeStatus(
        status,
        t("Error: {error}", "Lỗi: {error}", {error: (res && res.error) || t("install failed", "không cài được")}),
        false,
        false,
        true
      );
    }
  };
