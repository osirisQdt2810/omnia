  /**
   * Settings page — a part of the page IIFE: search.
   *
   * Typing in the sidebar's box narrows the sidebar to what matches and lists the matching
   * features, windows and settings as a view of their own ("Record shortcut — Voice Answer ›
   * Recording"). Enter or a click opens the first or the chosen one; a setting's row is then
   * pointed at. Escape clears the search and puts back the view it covered. Ctrl+F (⌘F on
   * macOS) goes to the box from anywhere. What is searched is baked in by Python
   * (`window.__OMNIA_SEARCH`, gui/settings/page/search.py): names and labels in the page's
   * language, never help text.
   */

  const searchBox = document.getElementById("omnia-search");
  const resultsTitle = document.getElementById("omnia-results-title");
  const resultsList = document.getElementById("omnia-results-list");
  const resultsEmpty = document.getElementById("omnia-results-empty");
  const searchIndex = window.__OMNIA_SEARCH || [];
  const isMac = typeof navigator !== "undefined" && /Mac/.test(navigator.platform || "");
  // The view the results covered, put back when the search is cleared.
  let beforeSearch = "";

  /**
   * The entries `query` finds, in the page's order.
   * @param {string} query Lower case, trimmed.
   * @return {!Array<!Object>}
   */
  function findAll(query) {
    return searchIndex.filter(function (entry) {
      return (entry.label + "\n" + entry.where).toLowerCase().indexOf(query) >= 0;
    });
  }

  /**
   * Narrow the sidebar to the items `hits` lead to; a group with none left is hidden whole.
   * Overview stays: it is where you go back to.
   * @param {?Array<!Object>} hits Null shows everything again.
   */
  function narrowSidebar(hits) {
    document.querySelectorAll(".omnia-nav").forEach(function (item) {
      const pane = item.getAttribute("data-pane");
      const action = item.getAttribute("data-action");
      const target = item.getAttribute("data-for") || "";
      item.hidden = !!hits && pane !== "" && !hits.some(function (hit) {
        return action ? hit.action === action && hit.target === target
                      : !!pane && hit.pane === pane;
      });
    });
    document.querySelectorAll(".omnia-nav-group").forEach(function (group) {
      const shown = Array.prototype.some.call(group.querySelectorAll(".omnia-nav"),
        function (item) { return !item.hidden; });
      group.hidden = !shown;
    });
  }

  /**
   * One result: what it is called, and where it lives.
   * @param {!Object} hit An index entry.
   * @return {!Element}
   */
  function resultRow(hit) {
    const row = el("button", "omnia-result");
    row.type = "button";
    row.appendChild(el("span", "omnia-result-label", hit.label));
    row.appendChild(el("span", "omnia-result-where", hit.where));
    row.addEventListener("click", function () { choose(hit); });
    return row;
  }

  /** Show what the box finds, or put the page back when it is empty. */
  function runSearch() {
    const typed = searchBox.value.trim();
    if (!typed) {
      clearSearch();
      return;
    }
    if (results.hidden) {
      beforeSearch = current;
    }
    const hits = findAll(typed.toLowerCase());
    resultsTitle.textContent = t(
      "Results for “{query}”", "Kết quả cho “{query}”", {query: typed}
    );
    resultsList.textContent = "";
    hits.forEach(function (hit) { resultsList.appendChild(resultRow(hit)); });
    resultsList.hidden = !hits.length;
    resultsEmpty.hidden = hits.length > 0;
    overview.hidden = true;
    document.querySelectorAll(".omnia-pane").forEach(function (pane) { pane.hidden = true; });
    results.hidden = false;
    document.body.dataset.view = "search";
    markCurrent();
    narrowSidebar(hits);
  }

  /** Empty the box and put back the view the results covered, as it was. */
  function clearSearch() {
    searchBox.value = "";
    narrowSidebar(null);
    if (!results.hidden) {
      results.hidden = true;
      show(beforeSearch);
    }
  }

  /**
   * Open what a result leads to: its window, or its pane — pointing at the setting's row.
   * @param {!Object} hit An index entry.
   */
  function choose(hit) {
    const before = beforeSearch;
    searchBox.value = "";
    narrowSidebar(null);
    results.hidden = true;
    if (hit.action) {
      show(before);
      send(hit.action, {category: hit.target || ""}, null);
      return;
    }
    goTo(hit.pane, hit.key || "", hit.tab || "");
  }

  /**
   * Point at setting `key`'s row in the open pane: its tab put on screen, scrolled to, and
   * briefly highlighted.
   * @param {string} key "" points at nothing.
   * @param {string=} tab The tab of a settings pane the setting is on.
   */
  function flash(key, tab) {
    if (!key) {
      return;
    }
    const pane = paneOf(current);
    if (tab && pane) {
      showTab(pane, tab);
    }
    const row = withAttr(".omnia-field", "data-key", key).filter(function (node) {
      return !pane || pane.contains(node);
    }).filter(function (node) {
      const panel = node.closest(".omnia-tab-panel");
      return !panel || !panel.hidden;
    })[0];
    if (!row) {
      return;
    }
    if (typeof row.scrollIntoView === "function") {
      row.scrollIntoView({block: "center"});
    }
    row.classList.add("omnia-flash");
    window.setTimeout(function () { row.classList.remove("omnia-flash"); }, 1600);
  }

  searchBox.addEventListener("input", runSearch);
  searchBox.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape") {
      ev.preventDefault();
      clearSearch();
      return;
    }
    if (ev.key === "Enter") {
      ev.preventDefault();
      const hits = findAll(searchBox.value.trim().toLowerCase());
      if (searchBox.value.trim() && hits.length) {
        choose(hits[0]);
      }
    }
  });
  const searchKey = document.getElementById("omnia-search-key");
  if (searchKey) {
    searchKey.textContent = isMac ? "⌘F" : "Ctrl F";  // i18n: keep (key names)
  }
  document.addEventListener("keydown", function (ev) {
    if ((isMac ? ev.metaKey : ev.ctrlKey) && (ev.key === "f" || ev.key === "F")) {
      ev.preventDefault();
      searchBox.focus();
      if (typeof searchBox.select === "function") {
        searchBox.select();
      }
    }
  });
