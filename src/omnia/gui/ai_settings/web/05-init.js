
  /**
   * AI settings page — part 5 of 5 of the page IIFE.
   * Subtab switching, the first load, and the close of the IIFE opened by 01-bridge.js.
   */

  /**
   * Show one subtab and load what it needs.
   *
   * The kind panes (text / image / sound) share the default picker, usage table and
   * playground; Keys loads its cards once and re-checks the OpenRouter quota each time; Native
   * runtimes re-reads the install state each time (an install may have finished elsewhere).
   * @param {string} name text | image | sound | keys | runtimes.
   */
  function showSubtab(name) {
    savePlayground();  // stash the OUTGOING kind's prompt before switching
    acctSubtab = name;
    Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (s) {
      s.classList.toggle("sn-subtab-active", s.dataset.subtab === name);
    });
    acctKindEl.hidden = !pgState[name];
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
      loadNativeRuntimes();
    } else {
      renderAccountPane();
      restorePlayground();
    }
  }

  Array.prototype.forEach.call(document.querySelectorAll(".sn-subtab"), function (sub) {
    sub.addEventListener("click", function () {
      showSubtab(sub.dataset.subtab);
    });
  });

  // The usage tables, defaults and the credit line serve all three kind panes, so they load
  // once, whichever subtab the window opens on. Python already turned an unknown tab into
  // "text"; the fallback here only covers a page built without one.
  send("account_data", {}, renderAccount);
  send("account_credit", {}, null);
  showSubtab(window.__AI_TAB || "text");
})();
