/* Shadowing's microphone on a Movie Listening card. The card says which line is to be said
   ("movie:line" {on, index, text}); this draws a button in the card's slot
   (data-omnia="shadowing"), asks Python to listen, and shows the words heard. The page holds no
   words of its own: Python hands every label over (reviewer/line_microphone.py). Film text and
   transcripts are always drawn as text, never as HTML. */
(function () {
  if (window.omniaShadowing) { return; }
  var api = {}, start = null, line = null, open = false;

  function send(op, data, done) {
    if (typeof pycmd !== "function") { return; }
    pycmd("omnia:" + JSON.stringify({plugin: "shadowing", op: op, data: data || {}}), function (r) {
      if (done) { done(r || {}); }
    });
  }
  function add(parent, tag, cls, text) {
    var node = document.createElement(tag);
    node.className = cls;
    if (text) { node.textContent = text; }
    parent.appendChild(node);
    return node;
  }
  function tell(name, detail) {
    document.dispatchEvent(new CustomEvent(name, {detail: detail || {}}));
  }
  function draw(label, state) {
    var slot = document.querySelector('.omnia-slot[data-omnia="shadowing"]');
    if (!slot) { return null; }
    slot.textContent = "";
    if (!line || !start) { return null; }
    var box = add(slot, "div", "omnia-shadow" + (open ? " omnia-shadow-open" : ""));
    if (!start.voice) {
      add(box, "span", "", start.labels.no_voice);
      return box;
    }
    var button = add(box, "button", "omnia-shadow-mic", "🎤 " + label);
    button.type = "button";
    button.addEventListener("click", function (ev) {
      ev.stopPropagation();
      if (open) { send("stop"); } else { listen(); }
    });
    if (state) { add(box, "span", "omnia-shadow-state", state); }
    return box;
  }
  function listen() {
    var said = line;
    if (!said || !start.voice) { return; }
    tell("movie:pause");
    open = true;
    draw(start.labels.stop, start.labels.listening);
    send("listen", {card_id: start.card_id, text: said.text}, function (r) {
      if (!r.ok && line === said) {
        open = false;
        draw(start.labels.say, r.error);
      }
    });
  }
  api.start = function (with_) {
    start = with_;
    line = null;
    open = false;
    tell("movie:language", {lang: start.lang});
    tell("movie:hello");
  };
  api.heard = function (update) {
    if (!line) { return; }
    if (!update.done) {
      if (update.phase === "transcribing") { open = false; }
      draw(open ? start.labels.stop : start.labels.say,
        update.message || (open ? start.labels.listening : start.labels.hearing));
      return;
    }
    open = false;
    var box = draw(start.labels.again, update.text ? "" : update.message || start.labels.nothing);
    if (!box || !update.words) { return; }
    add(box, "span", "omnia-shadow-score", update.percent + "%");
    var words = add(box, "div", "omnia-shadow-words");
    update.words.forEach(function (word, n) {
      if (n) { words.appendChild(document.createTextNode(" ")); }
      var span = add(words, "span", word.ok ? "omnia-shadow-ok" : "omnia-shadow-miss", word.text);
      if (word.heard) { span.title = word.heard; }
    });
    if (update.percent < 100) {
      add(box, "div", "omnia-shadow-text", start.labels.heard.replace("{text}", update.text));
    }
  };
  document.addEventListener("movie:line", function (ev) {
    var said = ev.detail || {};
    if (!start) { return; }
    if (open) { open = false; send("cancel"); }
    line = said.on ? said : null;
    draw(start.labels.say, "");
  });
  /* The line has played: the learner's turn. */
  document.addEventListener("movie:turn", function () {
    if (start && start.auto && line && !open) { listen(); }
  });
  window.omniaShadowing = api;
})();
