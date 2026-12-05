  /**
   * The Assistant's pane — part 2: the composer. Enter sends, Shift+Enter adds a line, Esc
   * stops an answer on its way (or closes the reader, or drops a spoken question). While an
   * answer comes, the box is closed and Send becomes Stop. The microphone takes one spoken
   * question into the box, to read and send (gui/assistant/composer_mic.py).
   */

  const input = byId("as-input");
  const sendButton = byId("as-send");
  const mic = byId("as-mic");
  const share = byId("as-share");
  const cards = byId("as-cards");
  const sentButton = byId("as-sent");
  const sentBox = byId("as-sent-box");

  /** @param {boolean} busy An answer is on its way. */
  function composerBusy(busy) {
    input.disabled = busy;
    sendButton.setAttribute("data-stop", busy ? "true" : "false");
    sendButton.textContent = busy ? t("Stop", "Dừng") : t("Send", "Gửi");
  }

  /** Ask what is in the box. */
  function submit() {
    if (pending) {
      return;
    }
    const text = String(input.value || "").trim();
    if (!text) {
      return;
    }
    input.value = "";
    startPending(text, null);
    send("ask", {text: text}, function (res) {
      if (res && res.request) {
        if (pending && pending.request === null) {
          pending.request = res.request;
        }
        return;
      }
      // Not taken (an error, or no answer at all when the op failed): the question goes back in
      // the box, with why, and the box opens again; nothing is left waiting.
      if (pending) {
        const turn = pending.answer.parentNode;
        turn.parentNode.removeChild(turn);
        pending = null;
      }
      composerBusy(false);
      input.value = text;
      intro.hidden = !!thread.querySelector(".as-turn");
      setStatus((res && res.error) || t("The question could not be asked — see the Omnia log.",
                                        "Không gửi được câu hỏi — xem log của Omnia."));
    });
  }

  function stop() {
    if (pending) {
      send("stop", {});
    }
  }

  byId("as-composer").addEventListener("submit", function (ev) {
    ev.preventDefault();
    if (pending) {
      stop();
    } else {
      submit();
    }
  });

  input.addEventListener("keydown", function (ev) {
    if (ev.key === "Enter" && !ev.shiftKey && !ev.isComposing) {
      ev.preventDefault();
      submit();
    }
  });

  document.addEventListener("keydown", function (ev) {
    if (ev.key !== "Escape") {
      return;
    }
    if (pending) {
      ev.preventDefault();
      stop();
    } else if (!byId("as-reader").hidden) {
      closeReader();
    } else if (mic.getAttribute("aria-pressed") === "true") {
      send("mic-cancel", {});
    }
  });

  mic.addEventListener("click", function () {
    send("mic", {}, function (res) {
      if (res && res.error) {
        setStatus(res.error);
      }
    });
  });

  /** @param {!Object} payload {phase, text, done, error, note, label} — the microphone. */
  function onMic(payload) {
    const active = payload.phase === "listening" || payload.phase === "recording";
    mic.setAttribute("aria-pressed", active ? "true" : "false");
    mic.setAttribute("data-phase", payload.phase);
    if (payload.error) {
      setStatus(payload.error);
    } else if (payload.note) {
      setStatus(payload.note);
    } else {
      setStatus(payload.label || "");
    }
    if (payload.done && payload.text) {
      const before = String(input.value || "").trim();
      input.value = before ? before + " " + payload.text : payload.text;
      input.focus();
    }
  }

  /** @param {!Array<string>} questions */
  function drawSuggestions(questions) {
    const box = byId("as-suggestions");
    box.textContent = "";
    (questions || []).forEach(function (question) {
      const button = el("button", "as-suggestion", question);
      button.type = "button";
      button.addEventListener("click", function () {
        input.value = question;
        submit();
      });
      box.appendChild(button);
    });
  }

  byId("as-clear").addEventListener("click", function () {
    send("clear", {});
    Array.prototype.slice.call(thread.querySelectorAll(".as-turn")).forEach(function (turn) {
      turn.parentNode.removeChild(turn);
    });
    pending = null;
    composerBusy(false);
    intro.hidden = false;
    foot.textContent = "";
    setStatus("");
  });

  share.addEventListener("change", function () {
    send("share-setup", {on: !!share.checked});
    cards.disabled = !share.checked;
    if (!sentBox.hidden) {
      showSent();
    }
  });

  cards.addEventListener("change", function () {
    send("include-cards", {on: !!cards.checked});
  });

  /**
   * Fill "What is sent": the setup a question carries now, and the collection facts the last
   * question was actually sent with.
   */
  function showSent() {
    send("sent-preview", {}, function (res) {
      const off = t("Nothing about your setup or your collection is sent while Use my collection is off.",
                    "Khi tắt Dùng bộ sưu tập của tôi, không gửi gì về thiết lập hay bộ sưu tập của bạn.");
      byId("as-sent-text").textContent = share.checked ? (res && res.text) || "" : off;
      byId("as-sent-collection").textContent = share.checked
        ? (res && (res.collection || res.collection_note)) || ""
        : "";
    });
  }

  sentButton.addEventListener("click", function () {
    const open = sentBox.hidden;
    sentBox.hidden = !open;
    sentButton.setAttribute("aria-expanded", open ? "true" : "false");
    if (open) {
      showSent();
    }
  });
