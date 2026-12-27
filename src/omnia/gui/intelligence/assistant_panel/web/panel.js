// The panel that asks the Assistant about the card on screen, in the reviewer. Self-contained and
// CSP-safe: ``plugins/intelligence/assistant_panel/page/view.py`` puts the shared side drawer
// (``gui/shell/kit/web/side-drawer.js``) in place of the DRAWER mark and evaluates it as the
// panel opens. Every word is Python's (``labels``); none is written here.
//
// ``#omnia-ask-drawer`` sits on <body>, outside #qa, so turning the card over or drawing it again
// leaves it alone; Python closes it when the card changes. From top to bottom: the quick asks as
// chips (1-9 press the first nine while the box has not the keyboard), the conversation, and the
// box. What the learner selects on the card goes with the next question, and is shown first.
// A finished answer's HTML was drawn by Python, every word escaped; a draft is plain text.

(function () {
  /*__DRAWER__*/
  if (window.omniaAssistantPanel) {
    return;
  }

  var MOST_SELECTED = 500;
  // The markers a draft carries before Python has drawn it.
  var MARKS = /\s*\[(?:OWN|ANKI|F|C|S\d+(?:\s*,\s*S\d+)*)\](?:\s+(?=[.,;:!?)]))?/g;
  // ``talk``: {opening, better}: the panel is on a talk about the card, not on questions.
  var state = {labels: {}, asks: [], fields: [], selection: "", pending: null, open: false,
               talk: null};
  var ui = null;
  var drawer = null;

  function send(op, data, cb) {
    pycmd("omnia:" + JSON.stringify({plugin: "assistant_panel", op: op, data: data || {}}), cb);
  }

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    if (cls) {
      node.className = cls;
    }
    if (text !== undefined) {
      node.textContent = text;
    }
    return node;
  }

  function button(cls, text, name, act) {
    var node = el("button", cls, text);
    node.type = "button";
    if (name) {
      node.title = name;
      node.setAttribute("aria-label", name);
    }
    node.addEventListener("click", act);
    return node;
  }

  function status(text, error) {
    ui.status.textContent = text || "";
    ui.status.setAttribute("data-error", error ? "true" : "false");
  }

  function atEnd() {
    return ui.thread.scrollHeight - ui.thread.scrollTop - ui.thread.clientHeight < 60;
  }

  function toEnd() {
    ui.thread.scrollTop = ui.thread.scrollHeight || 0;
  }

  // --- what is selected on the card -------------------------------------------------------
  function selectedOnCard() {
    var found = window.getSelection ? window.getSelection() : null;
    var node = found ? found.anchorNode : null;
    var card = document.getElementById("qa");
    if (!node || !card || !card.contains(node)) {
      return null;
    }
    return String(found.toString()).replace(/\s+/g, " ").trim().slice(0, MOST_SELECTED);
  }

  function select(text) {
    state.selection = text;
    if (!ui) {
      return;
    }
    ui.selection.hidden = !text;
    ui.selected.textContent = text;
    drawChips();
  }

  function onSelectionChange() {
    var text = state.open ? selectedOnCard() : null;
    // In the panel, or nowhere: what was selected on the card stands.
    if (text !== null && text !== state.selection) {
      select(text);
    }
  }

  // --- the quick asks ---------------------------------------------------------------------
  function problemOf(ask) {
    if (ask.problem) {
      return ask.problem;
    }
    return ask.selection && !state.selection ? state.labels.select_first : "";
  }

  function drawChips() {
    ui.chips.textContent = "";
    state.asks.forEach(function (ask, index) {
      var problem = problemOf(ask);
      var chip = button("omnia-ask-chip", undefined, "", function () { run(ask.id); });
      if (index < 9) {
        chip.appendChild(el("span", "omnia-ask-key", String(index + 1)));
      }
      chip.appendChild(el("span", "omnia-ask-chip-name", ask.name));
      chip.title = problem || ask.text;
      chip.setAttribute("aria-disabled", problem ? "true" : "false");
      ui.chips.appendChild(chip);
    });
    if (!state.asks.length && !state.talk) {
      ui.chips.appendChild(button("omnia-ask-chip omnia-ask-chip--add", state.labels.add, "",
                                  function () { send("settings"); }));
    }
  }

  function run(id) {
    var ask = state.asks.filter(function (each) { return each.id === id; })[0];
    if (!ask) {
      return;
    }
    var problem = problemOf(ask);
    if (problem) {
      status(problem, true);
      return;
    }
    if (ask.act) {
      send("ask", {id: id});
      return;
    }
    start(ask.name, "ask", {id: id, selection: state.selection});
  }

  // --- the conversation -------------------------------------------------------------------
  function busy(on) {
    ui.send.textContent = on ? state.labels.stop : state.labels.send;
    ui.send.setAttribute("data-stop", on ? "true" : "false");
  }

  function newTurn(question) {
    ui.empty.hidden = true;
    var turn = el("div", "omnia-ask-turn");
    turn.appendChild(el("div", "omnia-ask-q", question));
    var answer = el("div", "omnia-ask-a");
    turn.appendChild(answer);
    ui.thread.appendChild(turn);
    return {turn: turn, answer: answer};
  }

  // Ask Python: the question is drawn at once, its answer as it comes.
  function start(question, op, data) {
    if (state.pending) {
      status(state.labels.wait, true);
      return;
    }
    var turns = ui.thread.querySelectorAll(".omnia-ask-turn");
    if (data.again && turns.length === 1) {
      // Asked anew in its place; one with a conversation around it is asked after it.
      turns[0].parentNode.removeChild(turns[0]);
    }
    var drawn = newTurn(question);
    var draft = el("div", "omnia-ask-draft");
    var typing = el("p", "omnia-ask-typing");
    typing.setAttribute("aria-label", state.labels.thinking);
    for (var i = 0; i < 3; i++) {
      typing.appendChild(el("span", "omnia-ask-dot"));
    }
    drawn.answer.appendChild(typing);
    drawn.answer.appendChild(draft);
    state.pending = {request: null, turn: drawn.turn, answer: drawn.answer, typing: typing,
                     draft: draft, text: ""};
    busy(true);
    status(state.labels.thinking);
    toEnd();
    send(op, data, function (res) {
      if (res && res.reply) {
        state.pending = null;
        busy(false);
        status("");
        drawReply(drawn.answer, res);
        toEnd();
      } else if (res && res.request) {
        if (state.pending && state.pending.request === null) {
          state.pending.request = res.request;
        }
        if (res.note) {
          status(res.note);
        }
      } else {
        drawn.turn.parentNode.removeChild(drawn.turn);
        state.pending = null;
        busy(false);
        ui.empty.hidden = !!ui.thread.querySelector(".omnia-ask-turn");
        status((res && res.error) || state.labels.failed, true);
        if (op === "send") {
          ui.input.value = data.text;
        }
      }
    });
    if (state.selection) {
      select("");
    }
  }

  function isPending(payload) {
    if (!state.pending) {
      return false;
    }
    if (state.pending.request === null) {
      state.pending.request = payload.request;
    }
    return state.pending.request === payload.request;
  }

  function sources(reply) {
    var list = el("div", "omnia-ask-sources");
    (reply.citations || []).forEach(function (source) {
      if (source.facts) {
        return;
      }
      var words = (source.number ? source.number + " · " : "") + source.label;
      if (source.kind === "guide") {
        list.appendChild(button("omnia-ask-source", words, "", function () {
          send("source", {ref: source.ref});
        }));
      } else {
        list.appendChild(el("span", "omnia-ask-source", words));
      }
    });
    return list;
  }

  // Keep the answer in one of the note's fields: which, and beside what is there or instead.
  function saver(turn) {
    var box = el("div", "omnia-ask-save");
    var row = el("div", "omnia-ask-save-row");
    row.hidden = true;
    var pick = el("select", "omnia-ask-select");
    pick.setAttribute("aria-label", state.labels.field);
    state.fields.forEach(function (name) {
      var option = el("option", "", name);
      option.value = name;
      pick.appendChild(option);
    });
    function save(mode) {
      send("save", {turn: turn, field: pick.value, mode: mode}, function (res) {
        if (res && res.error) {
          status(res.error, true);
        }
      });
    }
    row.appendChild(pick);
    row.appendChild(button("omnia-ask-btn", state.labels.append, state.labels.append_help,
                           function () { save("append"); }));
    row.appendChild(button("omnia-ask-btn", state.labels.replace, state.labels.replace_help,
                           function () { save("replace"); }));
    var open = button("omnia-ask-link", state.labels.save, "", function () {
      row.hidden = !row.hidden;
      open.setAttribute("aria-expanded", row.hidden ? "false" : "true");
    });
    open.setAttribute("aria-expanded", "false");
    box.appendChild(open);
    box.appendChild(row);
    return box;
  }

  // In a talk, the line that says it better stands apart from the answer.
  function better(body) {
    var first = body.querySelector("p");
    var mark = first ? first.querySelector("strong") : null;
    if (state.talk && mark && mark.textContent === state.talk.better &&
        first.firstChild === mark) {
      first.className = "omnia-ask-better";
    }
  }

  // payload: {reply, turn, remembered, again}
  function drawReply(answer, payload) {
    var reply = payload.reply;
    answer.textContent = "";
    answer.setAttribute("data-kind", reply.kind);
    if (payload.remembered) {
      var kept = el("p", "omnia-ask-kept", state.labels.kept + " ");
      kept.appendChild(button("omnia-ask-link", state.labels.again, "", function () {
        start(payload.question, payload.again.op, payload.again.data);
      }));
      answer.appendChild(kept);
    }
    if (reply.html) {
      var body = el("div", "omnia-ask-body");
      // Drawn by Python from the audited Markdown, every word escaped.
      body.innerHTML = reply.html;
      better(body);
      answer.appendChild(body);
    }
    if (reply.message) {
      answer.appendChild(el("p", "omnia-ask-msg", reply.message));
    }
    if ((reply.citations || []).length) {
      answer.appendChild(sources(reply));
    }
    (reply.notes || []).forEach(function (note) {
      answer.appendChild(el("p", "omnia-ask-note", note));
    });
    if (reply.setup || reply.kind === "offline") {
      answer.appendChild(button("omnia-ask-btn", state.labels.ai_settings, "",
                                function () { send("settings", {ai: true}); }));
    }
    var foot = el("div", "omnia-ask-foot");
    if (reply.html && state.fields.length && typeof payload.turn === "number") {
      foot.appendChild(saver(payload.turn));
    }
    if (reply.footer) {
      foot.appendChild(el("span", "omnia-ask-model", reply.footer));
    }
    answer.appendChild(foot);
  }

  // --- the panel --------------------------------------------------------------------------
  function submit() {
    if (state.pending) {
      send("stop");
      return;
    }
    var text = String(ui.input.value || "").trim();
    if (text) {
      ui.input.value = "";
      start(text, "send", {text: text, selection: state.selection});
    }
  }

  function typing(node) {
    return !!node && ["TEXTAREA", "INPUT", "SELECT"].indexOf(node.tagName) >= 0;  // i18n: keep
  }

  function onKey(event) {
    // Nothing typed here reaches the card's own keys.
    event.stopPropagation();
    if (event.ctrlKey || event.metaKey || event.altKey) {
      return;
    }
    if (event.target === ui.input) {
      if (event.key === "Enter" && !event.shiftKey && !event.isComposing) {
        event.preventDefault();
        // Only the button stops an answer: Enter keeps what was typed for after it.
        if (state.pending) { status(state.labels.wait, true); } else { submit(); }
      }
      return;
    }
    if (typing(event.target)) {
      return;
    }
    if (/^[1-9]$/.test(event.key || "")) {
      var ask = state.asks[Number(event.key) - 1];
      if (ask) {
        event.preventDefault();
        run(ask.id);
      }
    } else if (event.target === drawer.element && String(event.key).length === 1 &&
               event.key !== " ") {
      ui.input.focus();  // a letter starts a question
    }
  }

  function build() {
    var labels = state.labels;
    var root = el("div", "omnia-ask");
    var head = el("div", "omnia-ask-head");
    var title = el("div", "omnia-ask-title", labels.title);
    head.appendChild(title);
    if (!state.talk) {
      head.appendChild(button("omnia-ask-icon", "⚙", labels.settings, function () {
        send("settings");
      }));
    }
    head.appendChild(button("omnia-ask-icon", "✕", labels.close, function () { send("close"); }));
    root.appendChild(head);
    ui = {chips: el("div", "omnia-ask-chips"), thread: el("div", "omnia-ask-thread"),
          selection: el("div", "omnia-ask-selection"), selected: el("span", "omnia-ask-selected"),
          status: el("p", "omnia-ask-status"), input: el("textarea", "omnia-ask-input"),
          empty: el("p", "omnia-ask-empty", labels.empty)};
    root.appendChild(ui.chips);
    ui.thread.setAttribute("role", "log");
    ui.thread.setAttribute("aria-live", "polite");
    ui.thread.appendChild(ui.empty);
    if (state.talk && state.talk.opening) {
      ui.thread.appendChild(el("div", "omnia-ask-a omnia-ask-opening", state.talk.opening));
    }
    root.appendChild(ui.thread);
    ui.status.setAttribute("role", "status");
    root.appendChild(ui.status);

    var box = el("div", "omnia-ask-composer");
    ui.selection.appendChild(el("span", "omnia-ask-selection-label", labels.selected));
    ui.selection.appendChild(ui.selected);
    ui.selection.appendChild(button("omnia-ask-icon", "✕", labels.unselect, function () {
      select("");
    }));
    box.appendChild(ui.selection);
    ui.input.rows = 2;
    ui.input.maxLength = 1000;
    ui.input.placeholder = labels.placeholder;
    ui.input.setAttribute("aria-label", labels.placeholder);
    box.appendChild(ui.input);
    var bar = el("div", "omnia-ask-bar");
    bar.appendChild(el("span", "omnia-ask-hint", labels.hint));
    ui.mic = button("omnia-ask-mic", "🎤", labels.mic, function () {
      send("mic", {}, function (res) {
        if (res && res.error) {
          status(res.error, true);
        }
      });
    });
    ui.mic.setAttribute("aria-pressed", "false");
    bar.appendChild(ui.mic);
    ui.send = button("omnia-ask-send", labels.send, "", submit);
    bar.appendChild(ui.send);
    box.appendChild(bar);
    root.appendChild(box);
    drawer.body.textContent = "";
    drawer.body.appendChild(root);
  }

  var api = {
    // payload: {drawer, labels, asks, fields, thread, run, talk}
    open: function (payload) {
      state.labels = payload.labels || {};
      state.asks = payload.asks || [];
      state.fields = payload.fields || [];
      state.talk = payload.talk || null;
      state.pending = null;
      var spec = payload.drawer || {};
      drawer = omniaSideDrawer("omnia-ask-drawer", {
        width: spec.width, min: spec.min, max: spec.max, labels: spec.labels || {},
        onResize: function (width) { send("width", {width: width}); },
        onClose: function () { send("close"); },
      });
      if (!drawer.element.omniaAskReady) {
        drawer.element.omniaAskReady = true;
        drawer.element.tabIndex = -1;
        drawer.element.addEventListener("keydown", onKey);
        ["keyup", "keypress"].forEach(function (type) {
          drawer.element.addEventListener(type, function (event) { event.stopPropagation(); });
        });
        drawer.element.addEventListener("focusin", function () {
          send("focus", {inside: true});
        });
        drawer.element.addEventListener("focusout", function (event) {
          if (!event.relatedTarget || !drawer.element.contains(event.relatedTarget)) {
            send("focus", {inside: false});
          }
        });
        document.addEventListener("selectionchange", onSelectionChange);
      }
      build();
      state.open = true;
      busy(false);
      select(selectedOnCard() || "");
      (payload.thread || []).forEach(function (turn, index) {
        drawReply(newTurn(turn.question).answer, {reply: turn.reply, turn: index});
      });
      drawer.open();
      drawer.element.focus();
      toEnd();
      if (payload.run) {
        run(payload.run);
      }
    },
    run: function (payload) { run(payload.id); },
    asks: function (payload) {
      if (ui) {
        state.asks = payload.asks || [];
        drawChips();
      }
    },
    begin: function () {},
    step: function (payload) {
      if (isPending(payload)) {
        state.pending.text = "";
        state.pending.draft.textContent = "";
        status(payload.label);
      }
    },
    chunk: function (payload) {
      if (!isPending(payload)) {
        return;
      }
      var follow = atEnd();
      state.pending.text += payload.text;
      state.pending.typing.hidden = true;
      state.pending.draft.textContent = state.pending.text.replace(MARKS, "");
      status(state.labels.writing);
      if (follow) {
        toEnd();
      }
    },
    final: function (payload) {
      if (!isPending(payload)) {
        return;
      }
      var answer = state.pending.answer;
      var follow = atEnd();
      state.pending = null;
      busy(false);
      status("");
      drawReply(answer, payload);
      if (follow) {
        toEnd();
      }
    },
    // payload: {phase, text, done, error, note, label}: the microphone (ComposerMic).
    mic: function (payload) {
      var on = payload.phase === "listening" || payload.phase === "recording";
      ui.mic.setAttribute("aria-pressed", on ? "true" : "false");
      status(payload.error || payload.note || payload.label || "", !!payload.error);
      if (payload.done && payload.text) {
        var before = String(ui.input.value || "").trim();
        ui.input.value = before ? before + " " + payload.text : payload.text;
        ui.input.focus();
        if (state.talk && !before && !state.pending) {
          submit();  // spoken as in a conversation; what was typed first is still being written
        }
      }
    },
    status: function (payload) { status(payload.text, !!payload.error); },
    close: function () {
      state.open = false;
      if (drawer) {
        drawer.close();
        if (drawer.element.contains(document.activeElement)) {
          document.activeElement.blur();
        }
      }
    },
    remove: function () {
      state.open = false;
      document.removeEventListener("selectionchange", onSelectionChange);
      if (drawer) {
        drawer.remove();
      }
      drawer = ui = null;
      delete window.omniaAssistantPanel;
    },
  };
  window.omniaAssistantPanel = api;
})();
