// Conversation View reviewer button and panel: defines window.omniaThreadView once per page.
//
// Injected by the web injector on both sides, before the per-card statement that calls
// render(payload) (a card whose note has a conversation) or clear() (any other card). The
// payload and every word come from plugins/samples/sample/interview_speaking/conversation_view;
// none is written here. Every string reaches the page through textContent, never innerHTML: the
// conversation is note content.
//
// Where the button goes (payload.slot / payload.corner): into the slot the card template keeps
// for it (<span class="omnia-slot" data-omnia="thread_view">), through window.omniaSlot
// (core/reviewer/placement/card_slot), where its panel opens below it; else position:fixed in a
// corner, on <body> outside Anki's #qa, so the card never moves. Anki's answer buttons live in a
// separate webview and cannot be covered. The panel is filled on click
// (omnia:thread_view:load:<note id>:<side>), never while the card is drawn.
//
// The panel shows the whole conversation, step by step (hiring bar, status dot, R, topic
// chips; a step Study Path holds is dimmed with its reason), or a mock interview's scenario,
// rubric and pushbacks. "Practise the whole conversation" asks the steps in turn: Voice Answer listens to
// each answer (pushed back through heard(update)) and Python checks it; with Voice Answer off,
// the learner reveals the model answer and ticks the key phrases said. Nothing is graded.
(function () {
  if (window.omniaThreadView) {
    return;
  }
  var ID = "omnia-thread-view";
  var STYLE_ID = "omnia-style-thread_view";
  var PLUGIN = "thread_view";
  var OPEN = "omnia-tv--open";
  var REVEALED = "omnia-tv--revealed";
  // The kind of a mock interview's reply (the other kind is a conversation).
  var MOCK = "mock";  // i18n: keep (a value, not shown)
  // The payload of the card on screen; a reply for an older card is dropped.
  var current = null;
  // Counts loads: only the reply to the latest one is drawn. A slower, earlier reply arriving
  // last would otherwise redraw the panel and fold away a "Show the rest" already opened.
  var loads = 0;
  // The last conversation drawn, and the practice run in progress (null: none).
  var shown = null;
  var practice = null;

  function el(tag, cls, text) {
    var node = document.createElement(tag);
    node.className = cls;
    if (text) {
      node.textContent = text;
    }
    return node;
  }

  function button(cls, text) {
    var node = el("button", cls, text);
    node.type = "button";
    return node;
  }

  function send(message, callback) {
    // pycmd is missing in some places a card is drawn; nothing to ask there.
    if (typeof pycmd === "function") {
      pycmd(message, callback);
    }
  }

  // An op with a JSON payload (the router's envelope form).
  function ask(op, data, callback) {
    send("omnia:" + JSON.stringify({plugin: PLUGIN, op: op, data: data || {}}), callback);
  }

  function rootNode() {
    return document.getElementById(ID);
  }

  function isOpen(root) {
    return !!root && root.classList.contains(OPEN);
  }

  function empty(node) {
    while (node.firstChild) {
      node.removeChild(node.firstChild);
    }
  }

  function setOpen(root, open) {
    if (!open) {
      stopPractice();
    }
    root.classList.toggle(OPEN, open);
    root.querySelector(".omnia-tv__button").setAttribute("aria-expanded", open ? "true" : "false");
  }

  function note(body, text, cls) {
    empty(body);
    body.appendChild(el("div", "omnia-tv__note" + (cls ? " " + cls : ""), text));
  }

  // A NodeList as an array (a real page's NodeList has no filter or map).
  function all(nodes) {
    return Array.prototype.slice.call(nodes);
  }

  function fill(words, values) {
    return Object.keys(values).reduce(function (out, key) {
      return out.split("{" + key + "}").join(String(values[key]));
    }, words);
  }

  // One speaker's line: "Interviewer:" or "You:", then the texts, one paragraph each.
  function speaker(who, texts, cls) {
    var block = el("div", "omnia-tv__line " + cls);
    block.appendChild(el("div", "omnia-tv__who", who));
    texts.forEach(function (item) {
      var para = el("div", "omnia-tv__text", item.text);
      if (item.hidden) {
        para.classList.add("omnia-tv__spoiler");
      }
      block.appendChild(para);
    });
    return block;
  }

  // A step's status: its dot and word, its R, a lock, and its topic chips.
  function statusRow(progress, labels) {
    var row = el("div", "omnia-tv__status");
    var dot = el("span", "omnia-tv__dot omnia-tv__dot--" + progress.state);
    dot.setAttribute("aria-hidden", "true");
    row.appendChild(dot);
    row.appendChild(el("span", "omnia-tv__state", progress.word));
    if (progress.recall !== null && progress.recall !== undefined) {
      row.appendChild(el("span", "omnia-tv__recall",
        fill(labels.recall, {percent: Math.round(progress.recall * 100)})));
    }
    if (progress.locked) {
      row.appendChild(el("span", "omnia-tv__lock", "🔒 " + labels.locked));  // i18n: keep (a symbol)
    }
    (progress.topics || []).forEach(function (topic) {
      var chip = button("omnia-tv__chip", topic.label);
      chip.title = labels.topic_tip;
      chip.addEventListener("click", function () {
        chip.blur();
        ask("topic", {topic: topic.key});
      });
      row.appendChild(chip);
    });
    return row;
  }

  // Why a locked step waits, and the way to its lessons.
  function lockReason(progress, labels) {
    var box = el("div", "omnia-tv__reason", progress.reason);
    var deck = (progress.topics || []).map(function (t) { return t.learnDeck; })
      .filter(Boolean)[0];
    if (deck) {
      var link = button("omnia-tv__learn", labels.learn_deck);
      link.addEventListener("click", function () {
        link.blur();
        ask("learn", {deck: deck});
      });
      box.appendChild(link);
    }
    return box;
  }

  function stepNode(step, labels) {
    var box = el("section", "omnia-tv__turn");
    if (step.current) {
      box.classList.add("omnia-tv__turn--current");
      box.setAttribute("aria-current", "step");
    }
    if (step.hidden) {
      box.classList.add("omnia-tv__spoiler");
    }
    var progress = step.progress;
    if (progress && progress.locked) {
      box.classList.add("omnia-tv__turn--locked");
    }
    var head = el("div", "omnia-tv__step-head");
    head.appendChild(el("div", "omnia-tv__step", step.title));
    // The hiring bar its notes' bar:: tag gives it (bar::hire, bar::strong-hire).
    if (step.bar) {
      head.appendChild(el("span", "omnia-tv__bar omnia-tv__bar--" + step.bar.level, step.bar.label));
    }
    if (progress) {
      head.appendChild(statusRow(progress, labels));
    }
    box.appendChild(head);
    if (progress && progress.locked && progress.reason) {
      box.appendChild(lockReason(progress, labels));
    }
    if (step.questions.length) {
      var asked = step.questions.map(function (text) { return {text: text, hidden: false}; });
      box.appendChild(speaker(labels.interviewer, asked, "omnia-tv__line--q"));
    }
    if (step.parts.length) {
      var answer = speaker(labels.you, step.parts, "omnia-tv__line--a");
      // Nothing of the answer is shown yet: its "You:" waits with it.
      if (step.parts.every(function (part) { return part.hidden; })) {
        answer.classList.add("omnia-tv__spoiler");
      }
      box.appendChild(answer);
    } else if (!step.answered) {
      box.appendChild(speaker(labels.you, [{text: labels.no_answer, hidden: false}],
        "omnia-tv__line--a omnia-tv__line--none"));
    }
    return box;
  }

  // The "Show the rest" toggle goes right before the first thing it hides.
  function addToggle(list, labels) {
    var first = list.querySelector(".omnia-tv__spoiler");
    if (!first) {
      return;
    }
    var toggle = button("omnia-tv__toggle", labels.show_rest);
    toggle.setAttribute("aria-expanded", "false");
    toggle.addEventListener("click", function () {
      var on = list.classList.toggle(REVEALED);
      toggle.textContent = on ? labels.hide_rest : labels.show_rest;
      toggle.setAttribute("aria-expanded", on ? "true" : "false");
      toggle.blur();
    });
    first.parentNode.insertBefore(toggle, first);
  }

  // A mock interview's scenario and its rubric to tick (counted here, never saved).
  function mockHead(reply, labels) {
    var box = el("div", "omnia-tv__mock");
    box.appendChild(el("div", "omnia-tv__step", labels.scenario));
    box.appendChild(el("div", "omnia-tv__text omnia-tv__scenario", reply.scenario));
    if (reply.rubric.length) {
      var head = el("div", "omnia-tv__rubric-head");
      head.appendChild(el("div", "omnia-tv__step", labels.rubric));
      var score = el("span", "omnia-tv__score");
      head.appendChild(score);
      box.appendChild(head);
      var list = el("ul", "omnia-tv__rubric");
      var count = function () {
        var ticked = all(list.querySelectorAll("input")).filter(function (b) { return b.checked; });
        score.textContent = fill(labels.rubric_score,
          {ticked: ticked.length, total: reply.rubric.length});
      };
      reply.rubric.forEach(function (point) {
        var item = el("li", "omnia-tv__point");
        var label = el("label", "");
        var tick = el("input", "");
        tick.type = "checkbox";
        tick.addEventListener("change", count);
        label.appendChild(tick);
        label.appendChild(el("span", "", point));
        item.appendChild(label);
        list.appendChild(item);
      });
      box.appendChild(list);
      count();
    }
    if (reply.steps.length) {
      box.appendChild(el("div", "omnia-tv__step omnia-tv__pushbacks", labels.pushbacks));
    }
    return box;
  }

  function draw(body, reply, labels) {
    shown = null;
    if (!reply || !reply.ok) {
      note(body, (reply && reply.error) || labels.error, "omnia-tv__note--error");
      return;
    }
    var mock = reply.kind === MOCK;
    if (!reply.steps.length && !mock) {
      note(body, labels.empty);
      return;
    }
    shown = reply;
    empty(body);
    if (reply.steps.some(function (s) { return s.questions.length; })) {
      var go = button("omnia-tv__practise", labels.practise);
      go.title = labels.practise_tip;
      go.addEventListener("click", function () {
        go.blur();
        startPractice(body, labels);
      });
      body.appendChild(go);
    }
    var list = el("div", "omnia-tv__list");
    if (mock) {
      list.appendChild(mockHead(reply, labels));
    }
    var here = null;
    reply.steps.forEach(function (step) {
      var node = stepNode(step, labels);
      if (step.current) {
        here = node;
      }
      list.appendChild(node);
    });
    addToggle(list, labels);
    body.appendChild(list);
    if (here) {
      // Scroll the panel only: scrollIntoView would scroll the card behind it too.
      body.scrollTop = Math.max(0, here.offsetTop - 8);
    }
  }

  // --- the practice run --------------------------------------------------------------------
  // One step at a time: the question, then listening (Voice Answer) or a reveal and ticks
  // (Voice Answer off), then the check; the next question follows. An end summary.

  function startPractice(body, labels) {
    var steps = shown.steps.filter(function (s) { return s.questions.length; });
    practice = {body: body, labels: labels, steps: steps, at: -1, results: [], voice: null,
      askedAt: 0, startMs: 0, waiting: false};
    empty(body);
    var bar = el("div", "omnia-tv__practice-bar");
    var stop = button("omnia-tv__stop", labels.stop);
    stop.addEventListener("click", function () {
      stop.blur();
      finish();
    });
    bar.appendChild(stop);
    body.appendChild(bar);
    practice.list = el("div", "omnia-tv__chat");
    body.appendChild(practice.list);
    next();
  }

  function stopPractice() {
    if (practice) {
      practice = null;
      ask("cancel", {});
    }
  }

  function scrollDown() {
    if (practice) {
      practice.body.scrollTop = practice.body.scrollHeight;
    }
  }

  function next() {
    var run = practice;
    run.at += 1;
    if (run.at >= run.steps.length) {
      finish();
      return;
    }
    var step = run.steps[run.at];
    var labels = run.labels;
    var turn = el("section", "omnia-tv__turn omnia-tv__turn--practice");
    turn.appendChild(el("div", "omnia-tv__step", step.title));
    turn.appendChild(speaker(labels.interviewer,
      step.questions.map(function (text) { return {text: text, hidden: false}; }),
      "omnia-tv__line--q"));
    run.status = el("div", "omnia-tv__note omnia-tv__live");
    turn.appendChild(run.status);
    run.turn = turn;
    run.list.appendChild(turn);
    run.askedAt = Date.now();
    run.startMs = 0;
    scrollDown();
    ask("listen", {}, function (reply) {
      if (practice !== run) {
        return;
      }
      run.voice = !!(reply && reply.voice);
      if (run.voice) {
        run.status.textContent = labels.listening;
        var done = button("omnia-tv__done", labels.done_speaking);
        done.addEventListener("click", function () {
          done.blur();
          ask("stop", {});
        });
        run.done = done;
        turn.appendChild(done);
      } else {
        selfCheck(step);
      }
      scrollDown();
    });
  }

  // Voice Answer off: say it, then see the model answer and tick the key phrases said.
  function selfCheck(step) {
    var run = practice;
    var labels = run.labels;
    run.status.textContent = labels.self_check;
    var reveal = button("omnia-tv__reveal", labels.reveal);
    reveal.addEventListener("click", function () {
      reveal.blur();
      run.startMs = Date.now() - run.askedAt;
      reveal.parentNode.removeChild(reveal);
      run.turn.appendChild(speaker(labels.you, step.parts.length ? step.parts.map(function (p) {
        return {text: p.text, hidden: false};
      }) : [{text: labels.no_answer, hidden: false}], "omnia-tv__line--a"));
      var ticks = el("div", "omnia-tv__ticks");
      step.keyPhrases.forEach(function (phrase) {
        var label = el("label", "omnia-tv__tick");
        var box = el("input", "");
        box.type = "checkbox";
        box.value = phrase;
        label.appendChild(box);
        label.appendChild(el("span", "", phrase));
        ticks.appendChild(label);
      });
      run.turn.appendChild(ticks);
      var go = button("omnia-tv__next", labels.next);
      go.addEventListener("click", function () {
        go.blur();
        var said = all(ticks.querySelectorAll("input")).filter(function (b) { return b.checked; })
          .map(function (b) { return b.value; });
        check(step, {ticks: said});
        go.parentNode.removeChild(go);
      });
      run.turn.appendChild(go);
      scrollDown();
    });
    run.turn.appendChild(reveal);
  }

  // One update of the answer being listened to (Python pushes them).
  function heard(update) {
    var run = practice;
    if (!run || !run.voice || !update) {
      return;
    }
    var labels = run.labels;
    if (update.phase === "recording" && !run.startMs) {
      run.startMs = Date.now() - run.askedAt;
    }
    if (!update.done) {
      run.status.textContent = labels[update.phase] || update.note || "";
      return;
    }
    if (run.done && run.done.parentNode) {
      run.done.parentNode.removeChild(run.done);
    }
    var step = run.steps[run.at];
    if (update.error || !update.text) {
      run.status.textContent = update.error || update.note || "";
      check(step, {text: ""});
      return;
    }
    run.status.textContent = "";
    run.turn.appendChild(speaker(labels.heard, [{text: update.text, hidden: false}],
      "omnia-tv__line--a"));
    check(step, {text: update.text});
  }

  function check(step, said) {
    var run = practice;
    var data = {note: step.noteId, startMs: run.startMs};
    Object.keys(said).forEach(function (key) { data[key] = said[key]; });
    ask("check", data, function (reply) {
      if (practice !== run) {
        return;
      }
      var result = reply && reply.ok ? reply : {missed: [], slow: false, said: ""};
      result.title = step.title;
      run.results.push(result);
      var line = el("div", "omnia-tv__result",
        [result.said, result.slowWords].filter(Boolean).join(" · "));  // i18n: keep (a separator)
      run.turn.appendChild(line);
      if (result.missed && result.missed.length) {
        run.turn.appendChild(el("div", "omnia-tv__missed",
          run.labels.missed + " " + result.missed.join(", ")));
      }
      next();
    });
  }

  function finish() {
    var run = practice;
    if (!run) {
      return;
    }
    practice = null;
    ask("cancel", {});
    var labels = run.labels;
    var body = run.body;
    empty(body);
    body.appendChild(el("div", "omnia-tv__step", labels.summary));
    var flagged = run.results.filter(function (r) {
      return (r.missed && r.missed.length) || r.slow;
    });
    if (!flagged.length) {
      body.appendChild(el("div", "omnia-tv__note", labels.summary_none));
    }
    var list = el("ul", "omnia-tv__summary");
    flagged.forEach(function (r) {
      var item = el("li", "");
      item.appendChild(el("div", "omnia-tv__summary-step", r.title));
      if (r.missed && r.missed.length) {
        item.appendChild(el("div", "omnia-tv__missed", labels.missed + " " + r.missed.join(", ")));
      }
      if (r.slow) {
        item.appendChild(el("div", "omnia-tv__slow", r.slowWords));
      }
      list.appendChild(item);
    });
    body.appendChild(list);
    var again = button("omnia-tv__again", labels.again);
    again.addEventListener("click", function () {
      again.blur();
      startPractice(body, labels);
    });
    var back = button("omnia-tv__back", labels.back);
    back.addEventListener("click", function () {
      back.blur();
      draw(body, shown, labels);
    });
    body.appendChild(again);
    body.appendChild(back);
  }

  // --- the button and the panel ------------------------------------------------------------

  function load(root) {
    var asked = current;
    var token = ++loads;
    var body = root.querySelector(".omnia-tv__body");
    stopPractice();
    note(body, asked.labels.loading);
    send("omnia:" + PLUGIN + ":load:" + asked.note_id + ":" + asked.side, function (reply) {
      if (token === loads && current === asked && rootNode() === root) {
        var mock = !!reply && reply.kind === MOCK;
        root.querySelector(".omnia-tv__title").textContent =
          mock ? asked.labels.mock_title : asked.labels.title;
        draw(body, reply, asked.labels);
      }
    });
  }

  // The button and an empty panel; relabel() puts the words in.
  function build() {
    var root = el("div", "");
    root.id = ID;
    // Clicks inside stay inside: a card template listening on the page never sees them, and
    // the outside-click handler below never closes the panel the learner is using.
    root.addEventListener("click", function (event) {
      event.stopPropagation();
    });
    var open = button("omnia-tv__button", "💬");
    open.setAttribute("aria-haspopup", "dialog");
    open.addEventListener("click", function () {
      open.blur();  // Space and Enter must keep answering the card
      if (isOpen(root)) {
        setOpen(root, false);
        return;
      }
      setOpen(root, true);
      load(root);
    });
    var panel = el("div", "omnia-tv__panel");
    panel.setAttribute("role", "dialog");
    var head = el("div", "omnia-tv__head");
    head.appendChild(el("div", "omnia-tv__title"));
    var close = button("omnia-tv__close", "✕");
    close.addEventListener("click", function () {
      close.blur();
      setOpen(root, false);
    });
    head.appendChild(close);
    panel.appendChild(head);
    panel.appendChild(el("div", "omnia-tv__body"));
    root.appendChild(open);
    root.appendChild(panel);
    document.body.appendChild(root);
    return root;
  }

  // The element outlives the card that built it: its fixed words follow Omnia's language now.
  function relabel(root, labels) {
    var open = root.querySelector(".omnia-tv__button");
    open.title = labels.open;
    open.setAttribute("aria-label", labels.open);
    root.querySelector(".omnia-tv__title").textContent = labels.title;
    var close = root.querySelector(".omnia-tv__close");
    close.title = labels.close;
    close.setAttribute("aria-label", labels.close);
  }

  function onKey(event) {
    var root = rootNode();
    if (event.key === "Escape" && isOpen(root)) {
      event.preventDefault();
      event.stopPropagation();
      setOpen(root, false);
    }
  }

  function onOutsideClick() {
    var root = rootNode();
    if (isOpen(root)) {
      setOpen(root, false);
    }
  }

  // The root's place class: omnia-tv--slot, or omnia-tv--<corner>. An open panel stays open.
  function mark(root, where) {
    root.className = "omnia-tv--" + where + (isOpen(root) ? " " + OPEN : "");
  }

  // In the card's slot when the setting asks for it and the card has one, else in the corner.
  function put(root, payload) {
    if (payload.slot && window.omniaSlot) {
      window.omniaSlot.place(PLUGIN, root, function (slotted) {
        mark(root, slotted ? "slot" : payload.corner);
      });
      return;
    }
    if (window.omniaSlot) {
      window.omniaSlot.release(PLUGIN);
    }
    if (root.parentNode !== document.body) {
      document.body.appendChild(root);
    }
    mark(root, payload.corner);
  }

  // Draw the button for the card on screen. An open panel follows the same note to its other
  // side (reloaded, so the answer side shows what the question side hid) and closes on a new
  // note; a practice run in progress goes on across the flip.
  function render(payload) {
    var previous = current;
    current = payload;
    var root = rootNode() || build();
    put(root, payload);
    relabel(root, payload.labels);
    if (!isOpen(root)) {
      return;
    }
    if (previous && previous.note_id === payload.note_id) {
      if (!practice) {
        load(root);
      }
    } else {
      setOpen(root, false);
    }
  }

  // This card's note has no conversation: no button.
  function clear() {
    current = null;
    stopPractice();
    if (window.omniaSlot) {
      window.omniaSlot.release(PLUGIN);
    }
    var root = rootNode();
    if (root && root.parentNode) {
      root.parentNode.removeChild(root);
    }
  }

  // The feature was switched off: the button, its stylesheet, the listeners and this library.
  function remove() {
    clear();
    var style = document.getElementById(STYLE_ID);
    if (style && style.parentNode) {
      style.parentNode.removeChild(style);
    }
    document.removeEventListener("keydown", onKey, true);
    document.removeEventListener("click", onOutsideClick);
    delete window.omniaThreadView;
  }

  document.addEventListener("keydown", onKey, true);
  document.addEventListener("click", onOutsideClick);
  window.omniaThreadView = {render: render, clear: clear, remove: remove, heard: heard};
})();
