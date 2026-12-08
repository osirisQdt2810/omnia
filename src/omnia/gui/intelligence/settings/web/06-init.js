
  /**
   * AI settings page — part 6 of 6 of the page IIFE.
   * Subtab switching, the first load, and the close of the IIFE opened by 01-bridge.js.
   */

  /**
   * Show one subtab and load what it needs.
   *
   * The kind panes (text / image / sound) share the default picker, usage table and
   * playground; Speech recognition (stt) has its default picker and a playground of its own.
   * Keys loads its cards once and re-checks the OpenRouter quota each time;
   * Native runtimes re-reads the install state each time (an install may have finished
   * elsewhere).
   * @param {string} name text | image | sound | stt | keys | runtimes.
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
    keysEl.hidden = name !== "keys";
    runtimesEl.hidden = name !== "runtimes";
    if (name === "keys") {
      if (!keysLoaded) {
        keysLoaded = true;
        send("account_keys", {}, renderKeys);
      }
      // Refresh the OpenRouter quota bar (off-thread; best-effort).
      send("account_keys_credit", {}, null);
    } else if (name === "runtimes") {
      loadOmniaInfer();
      loadModelLibrary();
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

  // The usage tables and defaults serve the kind panes. Python bakes them into the page so the
  // first paint needs no bridge; a page built without them (the dialog could not read them)
  // asks instead. Python already turned an unknown tab into "text"; the fallback here only
  // covers a page built without one.
  if (window.__AI_ACCOUNT) {
    renderAccount(window.__AI_ACCOUNT);
  } else {
    send("account_data", {}, renderAccount);
  }
  showSubtab(window.__AI_TAB || "text");

  // Another page puts a subtab on screen (Smart Notes' links to 🔑 Keys and Native runtimes,
  // when this page is drawn in its pane of the settings window).
  window.aiSettings = {showTab: showSubtab};

  // The settings window keeps the reader's place across a language switch, which draws this
  // page anew (gui/shell/settings 06-embed): the subtab on screen, the kind of model Native
  // runtimes → Models shows, and the size picked on each family's card. Nothing here is a
  // setting, so nothing is lost by a switch that never asks (a default picked and not saved
  // holds the switch back instead: `omniaUnsaved`).
  window.omniaPlace = function () {
    return {tab: acctSubtab, kind: mlibFilters.kind, sizes: mlibSizes};
  };
  /** @param {{tab: string, kind: string, sizes: !Object}} place What `omniaPlace` said. */
  window.omniaRestorePlace = function (place) {
    if (typeof place.kind === "string") {
      mlibFilters.kind = place.kind;
    }
    if (place.sizes && typeof place.sizes === "object") {
      mlibSizes = Object.assign({}, place.sizes);
    }
    const known = Array.prototype.some.call(document.querySelectorAll(".sn-subtab"), function (s) {
      return s.dataset.subtab === place.tab;
    });
    if (known) {
      showSubtab(place.tab);
    }
  };
})();
