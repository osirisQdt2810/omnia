  /**
   * Settings page — a category's settings pane (ADR-041): one tab per setting that is not a
   * feature (Grading: Grading Status, Display Interval). Each tab's form is drawn from the payload
   * Python sends when the pane opens, kept saved as it changes (`save-sections`, one tab at a
   * time) with Undo (`undo-sections`), and opens with its section's live preview (05-preview). A
   * change Python refuses is said above the tabs, and its tab is put on screen.
   */

  // The settings pane open now: its id, its element, and each tab's form, saver and preview.
  let sections = null;

  /**
   * Put one tab of a settings pane on screen and hide the others.
   * @param {!Element} pane The settings pane.
   * @param {string} id The tab's plugin id (`data-tab`).
   */
  function showTab(pane, id) {
    if (noteType && noteType.id !== id && pane.contains(noteType.pane)) {
      leaveNoteType();
    }
    pane.querySelectorAll(".omnia-tab").forEach(function (tab) {
      const on = tab.getAttribute("data-tab") === id;
      tab.setAttribute("aria-selected", String(on));
      tab.tabIndex = on ? 0 : -1;
    });
    pane.querySelectorAll(".omnia-tab-panel").forEach(function (panel) {
      panel.hidden = panel.getAttribute("data-tab") !== id;
    });
  }

  // A tab bar is one stop for Tab; the arrow keys move between its tabs.
  document.querySelectorAll(".omnia-tabs").forEach(function (bar) {
    const pane = bar.closest(".omnia-pane");
    const tabs = Array.prototype.slice.call(bar.querySelectorAll(".omnia-tab"));
    tabs.forEach(function (tab, index) {
      tab.addEventListener("click", function () {
        showTab(pane, tab.getAttribute("data-tab"));
      });
      tab.addEventListener("keydown", function (ev) {
        const step = {ArrowRight: 1, ArrowLeft: -1}[ev.key];
        if (step === undefined) {
          return;
        }
        ev.preventDefault();
        const next = tabs[(index + step + tabs.length) % tabs.length];
        showTab(pane, next.getAttribute("data-tab"));
        next.focus();
      });
    });
  });

  /**
   * Draw a settings pane's tabs from what Python sent, and keep each one saved as it changes.
   * @param {string} id The pane's id.
   * @param {!Array<!Object>} tabs One payload per tab: id, name, fields.
   */
  function openSections(id, tabs) {
    const pane = paneOf(id);
    if (!pane) {
      return;
    }
    sections = {id: id, pane: pane, tabs: {}};
    tabs.forEach(drawTab);
    refuse(pane, "");
  }

  /**
   * Draw one tab's form in the open settings pane (again, in place, after an Undo).
   * @param {!Object} tab Its payload: id, name, fields.
   */
  function drawTab(tab) {
    const open = sections;
    if (!open) {
      return;
    }
    const container = withAttr(".omnia-config-fields", "data-fields", tab.id).filter(
      function (node) { return open.pane.contains(node); }
    )[0];
    if (!container) {
      return;
    }
    stopTab(open.tabs[tab.id]);
    const fields = tab.fields || [];
    const form = buildForm(container, fields);
    const names = namesOf(fields);
    const drawn = {form: form, apply: null, preview: attachPreview(tab.id, container, form)};
    drawn.apply = autoApply(form, {
      save: function (values, done) {
        const posted = {};
        posted[tab.id] = values;
        send("save-sections", {sections: posted}, function (res) {
          if (!res) {
            done(t("Not saved — see the Omnia log.", "Chưa lưu — xem log của Omnia."));
            return;
          }
          done((res.errors || {})[tab.id] || "");
        });
      },
      saved: function (before, after) {
        refuse(open.pane, "");
        toast(savedText(before, after, names), undoSections);
      },
      refused: function (reason) {
        // Each message names its tab; the tab is put on screen.
        refuse(open.pane, reason);
        showTab(open.pane, tab.id);
      },
    });
    open.tabs[tab.id] = drawn;
  }

  /**
   * Stop keeping a tab's form saved, and take its preview off the page.
   * @param {?Object} drawn The tab as `drawTab` drew it, or nothing.
   */
  function stopTab(drawn) {
    if (!drawn) {
      return;
    }
    drawn.apply.stop();
    if (drawn.preview) {
      drawn.preview.stop();
    }
  }

  /** Take the last save back: Python writes back what it replaced; its tabs are redrawn. */
  function undoSections() {
    send("undo-sections", {}, function (res) {
      if (!res) {
        return;
      }
      const errors = res.errors || {};
      const failed = Object.keys(errors);
      if (failed.length) {
        if (sections) {
          refuse(sections.pane, failed.map(function (id) { return errors[id]; }).join(" "));
        }
        return;
      }
      (res.tabs || []).forEach(drawTab);
      toast(t("Undone", "Đã hoàn tác"));
    });
  }

  /** Save what the open settings pane still holds, then take its forms off; next time anew. */
  function leaveSections() {
    if (!sections) {
      return;
    }
    const open = sections;
    sections = null;
    Object.keys(open.tabs).forEach(function (id) {
      const drawn = open.tabs[id];
      drawn.apply.flush();
      stopTab(drawn);
    });
    open.pane.querySelectorAll(".omnia-config-fields").forEach(function (container) {
      container.textContent = "";
    });
    dropForms();
  }
