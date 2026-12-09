  /**
   * The Assistant's pane — part 3: the History popover, opened by the clock in the header. It
   * lies over the page under its button, and the conversation behind it stays as it is: a
   * search field (focused as it opens; it matches titles whatever their case and accents, so
   * "nhac" finds "nhắc"), the saved conversations the one last added to first (title, and how
   * long ago on the right; the open one marked), and the **Bookmarked** group, folded until it
   * is opened (and remembered while the page lives). A bookmarked conversation is listed in that
   * group only. A row opens its conversation and closes the popover; its × (shown while the row
   * is hovered or focused) deletes it. Esc, a click outside it, or New conversation closes it.
   * The open conversation, whether the popover and the group are open, ride the settings
   * window's place across a language switch (06-embed), beside the reader's (03-reader).
   */

  const historyButton = byId("as-convs");
  const historyBox = byId("as-history");
  const historyQuery = byId("as-history-q");
  const convList = byId("as-conv-list");
  const bmGroup = byId("as-bm");
  const bmToggle = byId("as-bm-toggle");
  const bmList = byId("as-bm-list");
  const bmCount = byId("as-bm-count");
  // The rows Python sent last: [{id, title, ago, when, open, bookmarked}].
  let historyRows = [];
  // Whether the Bookmarked group is open (folded until the learner opens it).
  let bookmarksOpen = false;
  // The first row on screen (what Enter in the search field opens), or null.
  let firstShown = null;

  /**
   * What a title is matched on: lower case, no accents (Vietnamese's đ is a d).
   * @param {string} text
   * @return {string}
   */
  function fold(text) {
    const decomposed = "NFD";  // i18n: keep (a Unicode normal form, not a word)
    return String(text || "").normalize(decomposed).replace(/[\u0300-\u036f]/g, "")
      .toLowerCase().replace(/đ/g, "d");
  }

  /**
   * Open a saved conversation from the popover, which closes.
   * @param {string} id
   */
  function openFromHistory(id) {
    showHistory(false, false);
    openSaved(id);
  }

  /**
   * One conversation's row.
   * @param {!Object} item {id, title, ago, when}
   * @return {!Element}
   */
  function historyRow(item) {
    const row = el("li", "as-conv");
    if (item.id === openConversation) {
      row.setAttribute("aria-current", "true");
    }
    const open = el("button", "as-conv-open");
    open.type = "button";
    open.setAttribute("title", item.title + "\n" + item.when);
    open.appendChild(el("span", "as-conv-title", item.title));
    open.appendChild(el("span", "as-conv-when", item.ago));
    open.addEventListener("click", function () { openFromHistory(item.id); });
    const remove = el("button", "as-conv-delete", "×");  // i18n: keep (a symbol; its name is its aria-label)
    remove.type = "button";
    const name = t("Delete this conversation", "Xóa cuộc hội thoại này");
    remove.setAttribute("aria-label", name);
    remove.setAttribute("title", name);
    remove.addEventListener("click", function () {
      deleteSaved(item.id, function (res) {
        historyRows = res.conversations || [];
        drawHistory();
        historyQuery.focus();
      });
    });
    row.appendChild(open);
    row.appendChild(remove);
    return row;
  }

  /** Draw the rows that match the search: the saved ones, then the Bookmarked group. */
  function drawHistory() {
    const wanted = fold(historyQuery.value).trim();
    const shown = historyRows.filter(function (item) {
      return !wanted || fold(item.title).indexOf(wanted) >= 0;
    });
    const saved = shown.filter(function (item) { return !item.bookmarked; });
    const marked = shown.filter(function (item) { return item.bookmarked; });
    // While searching, a match among the bookmarked ones is shown, folded or not.
    const expanded = bookmarksOpen || !!wanted;
    convList.textContent = "";
    saved.forEach(function (item) { convList.appendChild(historyRow(item)); });
    if (!historyRows.length) {
      convList.appendChild(el("li", "as-conv-empty",
                              t("No saved conversations yet.",
                                "Chưa có cuộc hội thoại nào được lưu.")));
    } else if (!shown.length) {
      convList.appendChild(el("li", "as-conv-empty",
                              t("No conversation matches.",
                                "Không có cuộc hội thoại nào khớp.")));
    } else if (!saved.length && !expanded) {
      // Every one is bookmarked and the group is folded: say where they are.
      convList.appendChild(el("li", "as-conv-empty",
                              t("Every saved conversation is bookmarked: open Bookmarked below.",
                                "Mọi cuộc hội thoại đã lưu đều đã đánh dấu: mở Đã đánh dấu bên dưới.")));
    }
    bmList.textContent = "";
    marked.forEach(function (item) { bmList.appendChild(historyRow(item)); });
    bmGroup.hidden = !marked.length;
    bmCount.textContent = String(marked.length);
    bmToggle.setAttribute("aria-expanded", expanded ? "true" : "false");
    bmList.hidden = !expanded;
    firstShown = saved[0] || (expanded && marked[0]) || null;
  }

  /**
   * Open or close the popover.
   * @param {boolean} show
   * @param {boolean} refocus On closing, give the focus back to the History button.
   */
  function showHistory(show, refocus) {
    historyBox.hidden = !show;
    historyButton.setAttribute("aria-expanded", show ? "true" : "false");
    if (!show) {
      if (refocus) {
        historyButton.focus();
      }
      return;
    }
    historyQuery.value = "";
    if (historyRows.length) {
      // The list it had, until Python's arrives (never "none saved" for a moment).
      drawHistory();
    }
    historyQuery.focus();
    send("conversations", {}, function (res) {
      historyRows = (res && res.conversations) || [];
      drawHistory();
    });
  }

  /** @return {!Array<!Element>} The search field, then every row's button on screen. */
  function historyStops() {
    const lists = bmList.hidden ? [convList] : [convList, bmList];
    return lists.reduce(function (stops, list) {
      return stops.concat(Array.prototype.slice.call(list.querySelectorAll(".as-conv-open")));
    }, [historyQuery]);
  }

  historyButton.addEventListener("click", function () {
    showHistory(historyBox.hidden, false);
  });

  historyQuery.addEventListener("input", drawHistory);

  historyBox.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter" && ev.target === historyQuery) {
      // Enter opens the first match.
      ev.preventDefault();
      if (firstShown) {
        openFromHistory(firstShown.id);
      }
      return;
    }
    if (ev.key !== "ArrowDown" && ev.key !== "ArrowUp") {
      return;
    }
    const stops = historyStops();
    const here = stops.indexOf(document.activeElement);
    const next = here + (ev.key === "ArrowDown" ? 1 : -1);
    if (next >= 0 && next < stops.length) {
      ev.preventDefault();
      stops[next].focus();
    }
  });

  bmToggle.addEventListener("click", function () {
    bookmarksOpen = !bookmarksOpen;
    drawHistory();
  });

  // Esc closes the popover before it stops an answer or closes the reader (02-composer).
  document.addEventListener("keydown", function (ev) {
    if (ev.key === "Escape" && !historyBox.hidden) {
      ev.preventDefault();
      ev.stopPropagation();
      showHistory(false, true);
    }
  }, true);

  document.addEventListener("mousedown", function (ev) {
    if (!historyBox.hidden && !historyBox.contains(ev.target) &&
        !historyButton.contains(ev.target)) {
      showHistory(false, false);
    }
  }, true);

  byId("as-new").addEventListener("click", function () { showHistory(false, false); });

  const readerPlace = window.omniaPlace;
  const readerRestore = window.omniaRestorePlace;
  window.omniaPlace = function () {
    const place = readerPlace();
    place.conversation = openConversation;
    place.conversations = !historyBox.hidden;
    place.bookmarks = bookmarksOpen;
    return place;
  };
  /** @param {!Object} place What omniaPlace gave before the switch. */
  window.omniaRestorePlace = function (place) {
    bookmarksOpen = !!place.bookmarks;
    const reopen = function () {
      if (place.conversations) {
        showHistory(true, false);
      }
    };
    if (place.conversation && place.conversation !== openConversation) {
      openSaved(place.conversation, reopen);
    } else {
      reopen();
    }
    readerRestore(place);
  };
