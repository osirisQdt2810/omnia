
  /**
   * AI settings page — part 6 of 6 of the page IIFE.
   * Subtab switching, the first load, and the close of the IIFE opened by 01-bridge.js.
   */

  /**
   * Show one subtab and load what it needs.
   *
   * The kind panes (text / image / sound) share the default picker, usage table and
   * playground; Speech recognition (stt) has its default picker and a playground of its own. Per feature draws the
   * cards it holds; Keys loads its cards once and re-checks the OpenRouter quota each time;
   * Native runtimes re-reads the install state each time (an install may have finished
   * elsewhere).
   * @param {string} name text | image | sound | stt | features | keys | runtimes.
   */
  function showSubtab(name) {
    savePlayground();  // stash the OUTGOING kind's prompt before switching
    acctSubtab = name;
    Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (s) {
      s.classList.toggle("sn-subtab-active", s.dataset.subtab === name);
    });
    acctKindEl.hidden = KIND_PANES.indexOf(name) < 0;
    acctUsageBoxEl.hidden = !pgState[name];
    acctTestEl.hidden = !pgState[name];
    // Speech recognition has a playground of its own: a recording, not a typed prompt.
    sttTestEl.hidden = name !== "stt";
    if (name === "stt") {
      sttEnsurePicker();
    }
    featuresEl.hidden = name !== "features";
    keysEl.hidden = name !== "keys";
    runtimesEl.hidden = name !== "runtimes";
    if (name === "features") {
      // Drawn fresh each time: a default changed on another tab is named in its first option.
      renderFeatures();
    } else if (name === "keys") {
      if (!keysLoaded) {
        keysLoaded = true;
        send("account_keys", {}, renderKeys);
      }
      // Refresh the OpenRouter quota bar (off-thread; best-effort).
      send("account_keys_credit", {}, null);
    } else if (name === "runtimes") {
      loadOmniaInfer();
      loadNativeRuntimes();
    } else {
      // The credit line is a network round trip, so it is asked once per window, and only
      // when a pane that shows it is first opened — not every time the window opens on Keys.
      if (!creditLoaded) {
        creditLoaded = true;
        send("account_credit", {}, null);
      }
      renderAccountPane();
      restorePlayground();
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (sub) {
    sub.addEventListener("click", function () {
      showSubtab(sub.dataset.subtab);
    });
  });

  // The usage tables and defaults serve the kind panes, and the cards serve Per feature.
  // Python bakes both into the page so the first paint needs no bridge; a page built without
  // them (the dialog could not read them) asks instead. Python already turned an unknown tab
  // into "text"; the fallback here only covers a page built without one.
  if (window.__AI_ACCOUNT) {
    renderAccount(window.__AI_ACCOUNT);
  } else {
    send("account_data", {}, renderAccount);
  }
  if (window.__AI_PRESETS) {
    applyPresets(window.__AI_PRESETS);
  } else {
    send("presets_data", {}, function (res) {
      applyPresets(res);
      if (acctSubtab === "features") {
        renderFeatures();
      }
    });
  }
  showSubtab(window.__AI_TAB || "text");

  // Another page puts a subtab on screen (Smart Notes' links to 🔑 Keys and Native runtimes,
  // when this page is drawn in its pane of the settings window).
  window.aiSettings = {showTab: showSubtab};
})();
