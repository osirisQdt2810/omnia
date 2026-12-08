  /**
   * The Assistant's pane — part 3: its conversations. **New conversation** starts an empty one
   * (the one that was open stays saved); **Conversations** opens the list of saved ones, the
   * one last added to first: open one to read and continue it, × deletes it. Python keeps them
   * on this computer (gui/shell/assistant/session.py). The open conversation, and whether the
   * list is open, ride the settings window's place across a language switch (06-embed), beside
   * the reader's (03-reader).
   */

  const convButton = byId("as-convs");
  const convBox = byId("as-conv-box");
  const convList = byId("as-conv-list");
  // The id of the conversation on screen.
  let openConversation = STATE.conversation || "";

  /** The thread emptied: no turn, no answer on its way, the intro back. */
  function resetThread() {
    Array.prototype.slice.call(thread.querySelectorAll(".as-turn")).forEach(function (turn) {
      turn.parentNode.removeChild(turn);
    });
    pending = null;
    composerBusy(false);
    intro.hidden = false;
    foot.textContent = "";
    setStatus("");
  }

  /** @param {!Object} state What Python sent: {conversation, thread, footer}. */
  function drawConversation(state) {
    resetThread();
    openConversation = state.conversation || "";
    (state.thread || []).forEach(drawTurn);
    setFooter(state.footer || "");
    scrollDown();
  }

  /** @param {?Object} payload {conversations: [{id, title, when}]}. */
  function drawConversations(payload) {
    convList.textContent = "";
    const items = (payload && payload.conversations) || [];
    if (!items.length) {
      convList.appendChild(el("li", "as-conv-empty",
                              t("No saved conversations yet.",
                                "Chưa có cuộc hội thoại nào được lưu.")));
      return;
    }
    items.forEach(function (item) {
      const row = el("li", "as-conv");
      if (item.id === openConversation) {
        row.setAttribute("aria-current", "true");
      }
      const open = el("button", "as-conv-open");
      open.type = "button";
      open.appendChild(el("span", "as-conv-title", item.title));
      open.appendChild(el("span", "as-conv-when", item.when));
      open.addEventListener("click", function () { openSaved(item.id, false); });
      const remove = el("button", "as-conv-delete", "×");  // i18n: keep (a symbol; its name is its aria-label)
      remove.type = "button";
      remove.setAttribute("aria-label", t("Delete this conversation",
                                          "Xóa cuộc hội thoại này"));
      remove.addEventListener("click", function () { deleteSaved(item.id); });
      row.appendChild(open);
      row.appendChild(remove);
      convList.appendChild(row);
    });
  }

  /** @param {boolean} show */
  function showConversations(show) {
    convBox.hidden = !show;
    convButton.setAttribute("aria-expanded", show ? "true" : "false");
    if (show) {
      send("conversations", {}, drawConversations);
    }
  }

  /**
   * @param {string} id
   * @param {boolean} keepList Leave the list open (a language switch had it open).
   */
  function openSaved(id, keepList) {
    send("open-conversation", {id: id}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        setStatus(res.error);
        return;
      }
      drawConversation(res);
      showConversations(keepList);
    });
  }

  /** @param {string} id */
  function deleteSaved(id) {
    send("delete-conversation", {id: id}, function (res) {
      if (!res) {
        return;
      }
      if (res.cleared) {
        resetThread();
        openConversation = res.conversation || "";
      }
      drawConversations(res);
    });
  }

  convButton.addEventListener("click", function () { showConversations(convBox.hidden); });

  byId("as-new").addEventListener("click", function () {
    send("new-conversation", {}, function (res) {
      openConversation = (res && res.conversation) || "";
    });
    resetThread();
    showConversations(false);
  });

  const readerPlace = window.omniaPlace;
  const readerRestore = window.omniaRestorePlace;
  window.omniaPlace = function () {
    const place = readerPlace();
    place.conversation = openConversation;
    place.conversations = !convBox.hidden;
    return place;
  };
  /** @param {!Object} place What omniaPlace gave before the switch. */
  window.omniaRestorePlace = function (place) {
    if (place.conversation && place.conversation !== openConversation) {
      openSaved(place.conversation, !!place.conversations);
    } else if (place.conversations) {
      showConversations(true);
    }
    readerRestore(place);
  };
