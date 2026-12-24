/* Band Estimate on the IELTS Exam cards. The page holds no words: Python hands every one over
   (reviewer/labels.py) and this draws them, always as text, never as HTML.
   Back: the block in the template's slot (data-omnia="band_estimate"): asks Python what to show
   ("state", with the written answer), and for the estimate at the button ("estimate").
   Front of a Speaking Exam: the template dispatches "ielts:answer" {on, index, part, question}
   on document as each answer starts and ends; it is passed on ("start" / "stop"), with a chip
   while it is heard. With no slot nothing is drawn. Nothing here grades: no quiz is reported
   and the learner's own bands are never touched. */
(function () {
  if (window.omniaBandEstimate) { return; }
  var api = {}, heard = null, opened = 0;

  function send(op, data, done) {
    if (typeof pycmd !== "function") { return; }
    pycmd("omnia:" + JSON.stringify({plugin: "band_estimate", op: op, data: data}), function (r) {
      if (done) { done(r || {}); }
    });
  }
  function slot() {
    return document.querySelector('.omnia-slot[data-omnia="band_estimate"]');
  }
  function add(parent, tag, cls, text) {
    var node = document.createElement(tag);
    node.className = cls;
    if (text) { node.textContent = text; }
    parent.appendChild(node);
    return node;
  }

  /* ----- the front: a Speaking test heard ----- */
  function chip(text) {
    var box = slot();
    if (!box) { return; }
    box.textContent = "";
    if (text) { add(box, "span", "omnia-band-chip", text); }
  }
  api.front = function (start) { heard = start; };
  document.addEventListener("ielts:answer", function (ev) {
    var d = ev.detail || {}, mine = ++opened;
    if (!heard) { return; }
    if (!d.on) {
      chip("");
      send("stop", {card_id: heard.card_id});
      return;
    }
    var say = heard.chip;
    send("start", {
      card_id: heard.card_id, index: d.index, part: d.part, question: d.question
    }, function (r) {
      if (r.ok && mine === opened) { chip(say); }
    });
  });

  /* ----- the back: the block ----- */
  var card = null;
  function written() {
    var el = document.getElementById("ie-yours");
    return el && !el.classList.contains("ie-empty") ? String(el.textContent) : "";
  }
  function ask(op, refused) {
    var id = card;
    send(op, {card_id: id, text: written()}, function (r) {
      if (r.ok && r.view && id === card) { api.show(r.view); } else if (refused) { refused(); }
    });
  }
  api.back = function (start) {
    heard = null;
    card = start.card_id;
    if (slot()) { ask("state"); }
  };
  function line(box, row, cls) {
    var el = add(box, "div", "omnia-band-row " + cls);
    add(el, "span", "omnia-band-name", row.name);
    add(el, "b", "omnia-band-value", row.band || "–");
    if (row.reason) { add(el, "span", "omnia-band-reason", row.reason); }
    if (row.note) { add(el, "span", "omnia-band-note", row.note); }
  }
  function fault(box, f, labels) {
    var el = add(box, "li", "omnia-band-fault");
    var quote = add(el, "div", "omnia-band-quote");
    add(quote, "span", "omnia-band-label", labels.quote);
    add(quote, "span", "", f.quote);
    if (f.better) {
      var better = add(el, "div", "omnia-band-better");
      add(better, "span", "omnia-band-label", labels.better);
      add(better, "span", "", f.better);
    }
    if (f.why) { add(el, "div", "omnia-band-note", f.why); }
  }
  api.show = function (view) {
    var at = slot();
    if (!at || view.card_id !== card) { return; }
    at.textContent = "";
    var box = add(at, "div", "omnia-band omnia-band-" + view.state), e = view.estimate;
    add(box, "div", "omnia-band-title", view.title);
    if (e) {
      line(box, e.overall, "omnia-band-overall");
      e.criteria.forEach(function (row) { line(box, row, ""); });
    }
    if (view.message) { add(box, "div", "omnia-band-message", view.message); }
    (view.notes || []).forEach(function (note) { add(box, "div", "omnia-band-note", note); });
    if (e && e.faults.length) {
      add(box, "div", "omnia-band-label", e.labels.faults);
      var list = add(box, "ol", "omnia-band-faults");
      e.faults.forEach(function (f) { fault(list, f, e.labels); });
    }
    if (view.button) {
      var button = add(box, "button", "omnia-band-button", view.button);
      button.type = "button";
      button.addEventListener("click", function () {
        button.disabled = true;
        ask("estimate", function () { button.disabled = false; });
      });
    }
  };
  window.omniaBandEstimate = api;
})();
