/**
 * @fileoverview The Assistant's pane — part 1 of the page IIFE: the thread.
 * This fragment OPENS the IIFE (the pieces gui/shell/assistant/document.py lists are concatenated with
 * "\n"; 04-init closes it). The thread is a log (role="log", aria-live="polite"): each turn is
 * the question, then the model's DRAFT as it streams, dimmed under a line saying it is checked
 * against its sources before it is shown, replaced by the audited answer when it ends (Python
 * drew it, every word escaped: gui/shell/assistant/answer_view.py). The draft is never drawn as the
 * answer: the audit may remove all of it, and an answer that appears and then vanishes reads as
 * a bug (ADR-069). While the agent looks things up (ADR-070), a dimmed step line says what it
 * is doing ("Searching your notes…") in the draft's place. Words this script writes itself go
 * through `t()` (web/i18n.js).
 */

(function () {
  const STATE = window.__ASSISTANT || {};
  const MARKER = /\[(S\d+|C)\]/g;

  /**
   * @param {string} op One of AssistantPage's ops.
   * @param {!Object} data
   * @param {?function(*)=} cb
   */
  function send(op, data, cb) {
    omniaSend("assistant", op, data, cb);
  }

  // The shared model picker asks one of the learner's endpoints for its models through this
  // (gui/shell/kit/web/model-source.js); Python answers with omniaModelSourceLoaded(token, payload).
  window.omniaModelLoader = function (request) {
    send("endpoint-models", request, null);
  };

  /** @return {?Element} */
  function byId(id) {
    return document.getElementById(id);
  }

  const thread = byId("as-thread");
  const intro = byId("as-intro");
  const statusLine = byId("as-status");
  const foot = byId("as-foot");

  /**
   * @param {string} tag
   * @param {string} cls
   * @param {string=} text
   * @return {!Element}
   */
  function el(tag, cls, text) {
    const node = document.createElement(tag);
    node.className = cls;
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  }

  // The answer on its way: {request, turn, answer, body, text, citations}, or null.
  let pending = null;

  /** @param {string} text */
  function setStatus(text) {
    statusLine.textContent = text || "";
  }

  /** @param {string} text */
  function setFooter(text) {
    if (text) {
      foot.textContent = text;
    }
  }

  function scrollDown() {
    thread.scrollTop = thread.scrollHeight || 0;
  }

  /**
   * A new turn in the thread, with its question.
   * @param {string} question
   * @return {!Element} The turn.
   */
  function newTurn(question) {
    intro.hidden = true;
    const turn = el("div", "as-turn");
    turn.appendChild(el("div", "as-q", question));
    thread.appendChild(turn);
    return turn;
  }

  /**
   * A chip under an answer: a source that opens in the reader. The collection's chip opens
   * the facts its answer was sent with (they arrive with the finished reply).
   * @param {!Object} source A citation or a suggestion (label, ref, language, number, facts,
   *     collection).
   * @param {!Element} answer The answer it sits under.
   * @return {!Element}
   */
  function chip(source, answer) {
    const button = el("button", "as-chip");
    button.type = "button";
    if (source.number && !source.facts) {
      button.appendChild(el("span", "as-chip-n", source.number));
    }
    button.appendChild(el("span", "as-chip-label", source.label));
    if (source.facts) {
      button.disabled = true;
    } else if (source.collection) {
      button.addEventListener("click", function () { openCollection(answer._collection); });
    } else if (source.page) {
      // Code, a card template or a note: the reader shows exactly what the model read.
      button.addEventListener("click", function () { openReader(source.page); });
    } else {
      button.addEventListener("click", function () { openSource(source); });
    }
    return button;
  }

  /**
   * @param {!Element} answer
   * @param {!Array<!Object>} sources
   */
  function drawChips(answer, sources) {
    let list = answer.querySelector(".as-chips");
    if (!list) {
      list = el("div", "as-chips");
      answer.appendChild(list);
    }
    list.textContent = "";
    sources.forEach(function (source) { list.appendChild(chip(source, answer)); });
  }

  /**
   * Draw a finished reply into its answer box (the streamed text goes).
   * @param {!Element} answer
   * @param {!Object} reply What Python drew (answer_view.AnswerView.reply).
   */
  function drawReply(answer, reply) {
    answer.textContent = "";
    answer.className = "as-a";
    answer.setAttribute("data-kind", reply.kind);
    answer._citations = reply.citations || [];
    answer._collection = reply.collection || null;
    if (reply.html) {
      const body = el("div", "as-a-body");
      // Python drew it from the audited Markdown, every word escaped (GuideMarkdown).
      body.innerHTML = reply.html;
      answer.appendChild(body);
    }
    if (reply.message) {
      answer.appendChild(el("p", "as-a-msg", reply.message));
    }
    const sources = (reply.citations || []).filter(function (c) { return !c.facts; });
    if (sources.length) {
      drawChips(answer, sources);
    } else if ((reply.suggestions || []).length) {
      drawChips(answer, reply.suggestions);
    }
    if ((reply.links || []).length) {
      const links = el("div", "as-links");
      links.appendChild(el("span", "as-links-label", reply.links_label + " "));
      reply.links.forEach(function (link) {
        const a = el("a", "omnia-guide-link as-manual", link.title);
        a.setAttribute("href", "#");
        a.setAttribute("data-href", link.url);
        links.appendChild(a);
      });
      answer.appendChild(links);
    }
    if ((reply.notes || []).length) {
      const notes = el("div", "as-notes");
      reply.notes.forEach(function (note) { notes.appendChild(el("p", "", note)); });
      answer.appendChild(notes);
    }
    if (reply.setup) {
      // Its own model is chosen here, in its Model section (03-models); keys and the local
      // runtime are AI settings'.
      const choose = el("button", "as-btn as-setup", t("Choose a model", "Chọn model"));
      choose.type = "button";
      choose.addEventListener("click", function () { showModels(true); });
      answer.appendChild(choose);
      const button = el("button", "as-btn as-setup", t("Open AI settings", "Mở Cài đặt AI"));
      button.type = "button";
      button.addEventListener("click", function () { send("open-ai-settings", {}); });
      answer.appendChild(button);
    }
  }

  /**
   * A finished turn, drawn whole (the thread a page opens on).
   * @param {!Object} turn {question, reply}
   */
  function drawTurn(turn) {
    const node = newTurn(turn.question);
    const answer = el("div", "as-a");
    node.appendChild(answer);
    drawReply(answer, turn.reply);
  }

  /**
   * Start the answer to `question`: the question in the thread, an empty answer under it.
   * @param {string} question
   * @param {?number} request Its id, once Python has given one.
   */
  function startPending(question, request) {
    const turn = newTurn(question);
    const answer = el("div", "as-a as-pending");
    answer.setAttribute("data-kind", "pending");
    // Until the model writes or looks something up, three pulsing dots, never an empty box.
    const typing = el("p", "as-typing");
    typing.setAttribute("role", "status");
    typing.setAttribute("aria-label", t("Thinking…", "Đang suy nghĩ…"));
    for (let i = 0; i < 3; i++) {
      typing.appendChild(el("span", "as-typing-dot"));
    }
    answer.appendChild(typing);
    const step = el("p", "as-step");
    step.hidden = true;
    answer.appendChild(step);
    const label = el("p", "as-draft-label",
                     t("Draft — it is checked against its sources before it is shown.",
                       "Bản nháp — được đối chiếu với nguồn trước khi hiển thị."));
    label.hidden = true;
    answer.appendChild(label);
    const body = el("div", "as-a-body as-streaming as-draft");
    answer.appendChild(body);
    turn.appendChild(answer);
    pending = {request: request, answer: answer, body: body, label: label, step: step,
               typing: typing, text: "", citations: []};
    composerBusy(true);
    setStatus(t("Reading the guides…", "Đang đọc hướng dẫn…"));
    scrollDown();
  }

  /**
   * Whether a pushed event is the pending answer's (adopting its id the first time).
   * @param {!Object} payload
   * @return {boolean}
   */
  function isPending(payload) {
    if (!pending) {
      return false;
    }
    if (pending.request === null || pending.request === undefined) {
      pending.request = payload.request;
    }
    return pending.request === payload.request;
  }

  /** The chips of the markers the streamed text has used so far. */
  function streamedChips() {
    const seen = {};
    let match;
    MARKER.lastIndex = 0;
    while ((match = MARKER.exec(pending.text))) {
      seen[match[1]] = true;
    }
    const used = pending.citations.filter(function (c) { return seen[c.marker]; });
    if (used.length) {
      drawChips(pending.answer, used);
    }
  }

  /** @param {!Object} payload {request, citations, provider, local} */
  function onBegin(payload) {
    if (!isPending(payload)) {
      return;
    }
    pending.citations = payload.citations || [];
    pending.answer._citations = pending.citations;
    setStatus(payload.local
      ? t("Starting the local model… the first answer can take a moment.",
          "Đang khởi động model trên máy… câu trả lời đầu có thể mất một lúc.")
      : t("Waiting for {provider}…", "Đang chờ {provider}…", {provider: payload.provider}));
  }

  /**
   * The agent runs a tool: its step line replaces the draft (text written before a tool was the
   * model thinking aloud, not the answer).
   * @param {!Object} payload {request, label, tool, citations}
   */
  function onStep(payload) {
    if (!isPending(payload)) {
      return;
    }
    pending.text = "";
    pending.body.textContent = "";
    pending.label.hidden = true;
    pending.step.textContent = payload.label || "";
    pending.step.hidden = !payload.label;
    pending.typing.hidden = !!payload.label;
    pending.citations = payload.citations || pending.citations;
    pending.answer._citations = pending.citations;
    setStatus(t("Looking things up… Esc stops.", "Đang tra cứu… Esc để dừng."));
    scrollDown();
  }

  /** @param {!Object} payload {request, text} */
  function onChunk(payload) {
    if (!isPending(payload)) {
      return;
    }
    pending.text += payload.text;
    pending.body.textContent = pending.text;
    pending.label.hidden = false;
    pending.step.hidden = true;
    pending.typing.hidden = true;
    streamedChips();
    setStatus(t("Writing a draft… Esc stops.", "Đang viết bản nháp… Esc để dừng."));
    scrollDown();
  }

  /** @param {!Object} payload {request, reply, footer} */
  function onFinal(payload) {
    if (!isPending(payload)) {
      return;
    }
    const streamed = pending.text;
    drawReply(pending.answer, payload.reply);
    if (payload.reply.kind === "cancelled" && streamed) {
      // Stopped by the learner, often because they had read enough: what streamed stays, with
      // "Stopped." under it — still dimmed, and said to be unchecked: it never was the answer.
      const kept = el("div", "as-a-body as-streaming as-draft", streamed);
      pending.answer.insertBefore(kept, pending.answer.firstChild);
      pending.answer.insertBefore(
        el("p", "as-draft-label",
           t("Draft, not checked against its sources: it was stopped first.",
             "Bản nháp, chưa được đối chiếu với nguồn: đã dừng trước khi xong.")),
        kept);
    }
    pending = null;
    composerBusy(false);
    setStatus("");
    setFooter(payload.footer || payload.reply.footer);
    scrollDown();
  }
