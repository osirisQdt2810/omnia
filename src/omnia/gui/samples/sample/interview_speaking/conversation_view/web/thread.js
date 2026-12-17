// Conversation View reviewer button and panel: defines window.omniaThreadView once per page.
//
// Injected by the web injector on both sides, before the per-card statement that calls
// render(payload) (a card whose note is in a thread) or clear() (any other card). The payload
// and every word come from plugins/samples/sample/interview_speaking/conversation_view; none is written
// here. Every string reaches the page through textContent, never innerHTML: the conversation is
// note content.
//
// Where the button goes (payload.slot / payload.corner): into the slot the card template keeps
// for it (<span class="omnia-slot" data-omnia="thread_view">), through window.omniaSlot
// (core/reviewer/placement/card_slot), where its panel opens below it; else position:fixed in a corner, on
// <body> outside Anki's #qa, so the card never moves. Anki's answer buttons live in a separate
// webview and cannot be covered. The panel is filled on click
// (omnia:thread_view:load:<note id>:<side>), never while the card is drawn.
(function () {
  if (window.omniaThreadView) {
    return;
  }
  var ID = "omnia-thread-view";
  var STYLE_ID = "omnia-style-thread_view";
  var PLUGIN = "thread_view";
  var OPEN = "omnia-tv--open";
  var REVEALED = "omnia-tv--revealed";
  // The payload of the card on screen; a reply for an older card is dropped.
  var current = null;
  // Counts loads: only the reply to the latest one is drawn. A slower, earlier reply arriving
  // last would otherwise redraw the panel and fold away a "Show the rest" already opened.
  var loads = 0;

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
    root.classList.toggle(OPEN, open);
    root.querySelector(".omnia-tv__button").setAttribute("aria-expanded", open ? "true" : "false");
  }

  function note(body, text, cls) {
    empty(body);
    body.appendChild(el("div", "omnia-tv__note" + (cls ? " " + cls : ""), text));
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

  function turnNode(turn, labels) {
    var box = el("section", "omnia-tv__turn");
    if (turn.current) {
      box.classList.add("omnia-tv__turn--current");
      box.setAttribute("aria-current", "step");
    }
    if (turn.hidden) {
      box.classList.add("omnia-tv__spoiler");
    }
    box.appendChild(el("div", "omnia-tv__step", turn.title));
    if (turn.questions.length) {
      var asked = turn.questions.map(function (text) { return { text: text, hidden: false }; });
      box.appendChild(speaker(labels.interviewer, asked, "omnia-tv__line--q"));
    }
    if (turn.parts.length) {
      var answer = speaker(labels.you, turn.parts, "omnia-tv__line--a");
      // Nothing of the answer is shown yet: its "You:" waits with it.
      if (turn.parts.every(function (part) { return part.hidden; })) {
        answer.classList.add("omnia-tv__spoiler");
      }
      box.appendChild(answer);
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
      var shown = list.classList.toggle(REVEALED);
      toggle.textContent = shown ? labels.hide_rest : labels.show_rest;
      toggle.setAttribute("aria-expanded", shown ? "true" : "false");
      toggle.blur();
    });
    first.parentNode.insertBefore(toggle, first);
  }

  function draw(body, reply, labels) {
    if (!reply || !reply.ok) {
      note(body, (reply && reply.error) || labels.error, "omnia-tv__note--error");
      return;
    }
    if (!reply.turns.length) {
      note(body, labels.empty);
      return;
    }
    empty(body);
    var list = el("div", "omnia-tv__list");
    var here = null;
    reply.turns.forEach(function (turn) {
      var node = turnNode(turn, labels);
      if (turn.current) {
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

  function load(root) {
    var asked = current;
    var token = ++loads;
    var body = root.querySelector(".omnia-tv__body");
    note(body, asked.labels.loading);
    send("omnia:" + PLUGIN + ":load:" + asked.note_id + ":" + asked.side, function (reply) {
      if (token === loads && current === asked && rootNode() === root) {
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
  // side (reloaded, so the answer side shows what the question side hid) and closes on a new note.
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
      load(root);
    } else {
      setOpen(root, false);
    }
  }

  // This card's note is in no thread: no button.
  function clear() {
    current = null;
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
  window.omniaThreadView = { render: render, clear: clear, remove: remove };
})();
