  /**
   * The Assistant's pane — part 3: the open conversation, as the header shows it. On the left
   * its title (its first question, or "New conversation" while it has none); on the right the
   * Bookmark (kept beyond the newest 50 while it is on; off until the first answer, since an
   * empty conversation is not saved) and **New conversation**, which starts an empty one (the
   * one that was open stays saved). Python keeps them on this computer
   * (gui/shell/assistant/session.py). The saved ones are listed by the History popover
   * (03-history), which opens and deletes them through `openSaved` and `deleteSaved`.
   */

  const convName = byId("as-conv-name");
  const bookmarkButton = byId("as-bookmark");
  // The id of the conversation on screen.
  let openConversation = STATE.conversation || "";

  /**
   * The header's title and bookmark, for the open conversation.
   * @param {string} title Its first question ("" while it has none).
   * @param {boolean} bookmarked
   */
  function setHeader(title, bookmarked) {
    convName.textContent = title || t("New conversation", "Cuộc hội thoại mới");
    convName.setAttribute("data-new", title ? "false" : "true");
    convName.setAttribute("title", title || "");
    bookmarkButton.disabled = !title;
    bookmarkButton.setAttribute("aria-pressed", title && bookmarked ? "true" : "false");
  }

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

  /** @param {!Object} state What Python sent: {conversation, title, bookmarked, thread, footer}. */
  function drawConversation(state) {
    resetThread();
    openConversation = state.conversation || "";
    setHeader(state.title || "", !!state.bookmarked);
    (state.thread || []).forEach(drawTurn);
    setFooter(state.footer || "");
    scrollDown();
  }

  /**
   * A turn finished (or was stopped): its conversation is saved now, under its first question.
   * @param {!Object} payload The `final` push: {title, …}.
   */
  function onTurnSaved(payload) {
    if (payload.title) {
      setHeader(payload.title, bookmarkButton.getAttribute("aria-pressed") === "true");
    }
  }

  /**
   * @param {string} id
   * @param {?function()=} then Run once it is on screen.
   */
  function openSaved(id, then) {
    send("open-conversation", {id: id}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        setStatus(res.error);
        return;
      }
      drawConversation(res);
      if (then) {
        then();
      }
    });
  }

  /**
   * @param {string} id
   * @param {function(!Object)} redraw Draws the list Python sends back.
   */
  function deleteSaved(id, redraw) {
    send("delete-conversation", {id: id}, function (res) {
      if (!res) {
        return;
      }
      if (res.cleared) {
        resetThread();
        openConversation = res.conversation || "";
        setHeader("", false);
      }
      redraw(res);
    });
  }

  /** Start an empty conversation (an answer still on its way is stopped by Python). */
  function newConversation() {
    send("new-conversation", {}, function (res) {
      openConversation = (res && res.conversation) || "";
    });
    resetThread();
    setHeader("", false);
  }

  bookmarkButton.addEventListener("click", function () {
    if (bookmarkButton.disabled) {
      return;
    }
    const on = bookmarkButton.getAttribute("aria-pressed") !== "true";
    send("bookmark", {on: on}, function (res) {
      if (!res) {
        return;
      }
      if (res.error) {
        setStatus(res.error);
        return;
      }
      if (res.conversation === openConversation) {
        bookmarkButton.setAttribute("aria-pressed", res.bookmarked ? "true" : "false");
      }
    });
  });

  byId("as-new").addEventListener("click", newConversation);
