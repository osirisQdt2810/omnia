  /**
   * Settings page — a feature's guide, read inside its pane (decision items 14 and 15). Its pane's
   * Guide button (or a settings tab's) asks Python for the guide (`guide`), which answers it as
   * tabs, one per top-level section, in Omnia's language (gui/guides/tabs.py). The guide takes
   * the place of the pane's settings, the first tab on screen, with the way back above it; the
   * header's Guide button stays pressed while its own guide is open (and the pages it links to),
   * not while another one is (a sample feature's Details). A link to another guide page is
   * followed in place (`guide-link`); a web link opens in the browser. No window opens.
   */

  /**
   * Show feature `id`'s guide in `pane`.
   * @param {!Element} pane The pane to read it in: the feature's, or a settings pane.
   * @param {string} id The plugin id whose guide it is.
   */
  function openGuide(pane, id) {
    send("guide", {id: id}, function (guide) {
      if (guide && guide.tabs && guide.tabs.length) {
        drawGuide(pane, guide, id);
      }
    });
  }

  /**
   * Draw a guide (or another of its pages) in place of `pane`'s settings.
   * @param {!Element} pane
   * @param {!Object} guide What Python sent: name, path, title, fallback, tabs [{title, html}].
   * @param {string=} id The plugin id whose guide was opened; none for a page a link in it led
   *     to, which is still read under that guide.
   */
  function drawGuide(pane, guide, id) {
    let view = pane.querySelector(".omnia-guide-view");
    const name = guide.name || (view && view.getAttribute("data-name")) || guide.title || "";
    if (!view) {
      view = el("section", "omnia-guide-view");
      pane.appendChild(view);
    }
    view.textContent = "";
    if (id !== undefined) {
      view.setAttribute("data-id", id);
    }
    view.setAttribute("data-path", guide.path || "");
    view.setAttribute("data-name", name);
    view.setAttribute("aria-label", t("{name} guide", "Hướng dẫn {name}", {name: name}));

    const bar = el("div", "omnia-guide-bar");
    const back = el("button", "omnia-btn omnia-guide-back", t("← Settings", "← Cài đặt"));
    back.type = "button";
    back.addEventListener("click", function () { closeGuide(pane); });
    bar.appendChild(back);
    bar.appendChild(el("h2", "omnia-guide-title",
      t("{name} guide", "Hướng dẫn {name}", {name: name})));
    view.appendChild(bar);
    if (guide.fallback) {
      view.appendChild(el("p", "omnia-guide-note", t(
        "This page has no version in this language yet — showing English.",
        "Trang này chưa có bản tiếng Việt — đang hiển thị tiếng Anh."
      )));
    }

    const tabs = el("div", "omnia-guide-tabs");
    tabs.setAttribute("role", "tablist");
    view.appendChild(tabs);
    const buttons = [];
    const panels = [];
    const stem = "omnia-guide-" + (pane.getAttribute("data-pane") || "").replace(/[^\w-]/g, "_");
    guide.tabs.forEach(function (tab, index) {
      const button = el("button", "omnia-guide-tab", tab.title);
      button.type = "button";
      button.id = stem + "-tab-" + index;
      button.setAttribute("role", "tab");
      button.setAttribute("aria-controls", stem + "-panel-" + index);
      tabs.appendChild(button);
      buttons.push(button);
      const panel = el("div", "omnia-guide-panel");
      panel.id = stem + "-panel-" + index;
      panel.setAttribute("role", "tabpanel");
      panel.setAttribute("aria-labelledby", button.id);
      // Python drew it from the guide's Markdown, every word escaped (gui/guides/markdown.py).
      panel.innerHTML = tab.html;
      view.appendChild(panel);
      panels.push(panel);
      button.addEventListener("click", function () { pick(index); });
      button.addEventListener("keydown", function (ev) {
        const step = {ArrowRight: 1, ArrowLeft: -1}[ev.key];
        if (step === undefined) {
          return;
        }
        ev.preventDefault();
        const next = (index + step + buttons.length) % buttons.length;
        pick(next);
        buttons[next].focus();
      });
    });

    /** @param {number} chosen The tab to put on screen. */
    function pick(chosen) {
      buttons.forEach(function (button, index) {
        button.setAttribute("aria-selected", String(index === chosen));
        button.tabIndex = index === chosen ? 0 : -1;
      });
      panels.forEach(function (panel, index) { panel.hidden = index !== chosen; });
      main.scrollTop = 0;
    }
    pick(0);

    pane.setAttribute("data-mode", "guide");
    // Pressed only for its own guide: after a feature's Details, the header's Guide opens the
    // pane's own guide rather than closing the one on screen.
    headGuides(pane).forEach(function (button) {
      button.setAttribute("aria-pressed",
        String(button.getAttribute("data-id") === view.getAttribute("data-id")));
    });
    main.scrollTop = 0;
    back.focus();
  }

  /**
   * Put `pane`'s settings back in place of its guide.
   * @param {?Element} pane
   * @return {boolean} Whether a guide was open there.
   */
  function closeGuide(pane) {
    const view = pane ? pane.querySelector(".omnia-guide-view") : null;
    if (!view) {
      return false;
    }
    // The focus was inside the guide (its way back): it goes to the Guide that opened it.
    const hadFocus = view.contains(document.activeElement);
    view.parentNode.removeChild(view);
    pane.removeAttribute("data-mode");
    const toggles = headGuides(pane);
    toggles.forEach(function (button) { button.setAttribute("aria-pressed", "false"); });
    if (hadFocus && toggles[0]) {
      toggles[0].focus();
    }
    return true;
  }

  /**
   * @param {!Element} pane
   * @return {!Array<!Element>} The Guide button in `pane`'s header, if it has one (a settings
   *     tab's Guide is not a toggle: its tab is hidden while the guide is read).
   */
  function headGuides(pane) {
    const head = pane.querySelector(".omnia-pane-head");
    return head ? Array.prototype.slice.call(head.querySelectorAll(".omnia-guide")) : [];
  }

  // Guide: the pane's own (in its header), or a settings tab's. Pressed again, it goes back.
  document.querySelectorAll(".omnia-guide").forEach(function (button) {
    button.addEventListener("click", function () {
      const pane = button.closest(".omnia-pane");
      if (!pane) {
        return;
      }
      if (button.getAttribute("aria-pressed") === "true") {
        closeGuide(pane);
        return;
      }
      openGuide(pane, button.getAttribute("data-id"));
    });
  });

  // A link in a guide: Python decides where it goes, and answers another page to draw here.
  document.addEventListener("click", function (ev) {
    const link = ev.target && ev.target.closest ? ev.target.closest(".omnia-guide-link") : null;
    if (!link) {
      return;
    }
    ev.preventDefault();
    const view = link.closest(".omnia-guide-view");
    const pane = link.closest(".omnia-pane");
    if (!view || !pane) {
      return;
    }
    send("guide-link", {path: view.getAttribute("data-path"),
                        href: link.getAttribute("data-href")}, function (page) {
      if (page && page.tabs && page.tabs.length) {
        drawGuide(pane, page);
      }
    });
  });

  /**
   * Go to feature `id`'s pane and read its guide there (a framed page's Details link).
   * @param {string} id
   */
  function showGuide(id) {
    if (!paneOf(id)) {
      return;
    }
    goTo(id, "");
    openGuide(paneOf(id), id);
  }

  /** Close any guide that is open, so a pane opens on its settings next time. */
  function leaveGuides() {
    document.querySelectorAll(".omnia-pane").forEach(function (pane) { closeGuide(pane); });
  }
