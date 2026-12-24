// Voice Answer's typing bar: the items of the back of a card typed instead of said (TODO 78).
// Self-contained, CSP-safe snippets, one per ``// ===NAME===`` section;
// ``plugins/reviewing/voice_answer/panel/typing_bar.py`` slices a section out and substitutes its
// ``__PLACEHOLDER__`` tokens with JSON. All wording is Python's; none is written here.
//
// SHOW draws the bar under the card, inside #qa (the next card's render removes it), and gives
// it the keyboard; drawn already, it is left as it is, so nothing typed is lost. Every key typed
// in it stays in it: Enter sends the text to Python, which judges it as a spoken item and
// replies with Anki's own comparison of it against the closest item, drawn under the bar until
// the next Enter (a wrong one empties the box for another try), and the bar with it is scrolled
// into view; Esc hands the keys back to Anki.
// Focus and blur tell Python, which holds Anki's typing keys only while the bar has them.
// REMOVE takes it away.

// ===SHOW===
(function (bar) {
  var ID = "omnia-typed";
  if (document.getElementById(ID)) {
    return;
  }

  function send(op, data, then) {
    if (typeof pycmd === "function") {
      pycmd("omnia:" + JSON.stringify({plugin: "voice_answer", op: op, data: data}), then);
    }
  }

  var host = document.getElementById("qa") || document.body;
  var box = document.createElement("div");
  box.id = ID;
  var input = document.createElement("input");
  input.id = "omnia-typed-box";
  input.type = "text";
  input.placeholder = bar.placeholder;
  input.title = bar.title;
  input.setAttribute("autocomplete", "off");
  input.setAttribute("spellcheck", "false");
  // The key that submits may be another than Enter (Typed Answers).
  input.setAttribute("data-omnia-answer-box", "");
  var result = document.createElement("div");
  result.className = "omnia-typed-result";
  box.appendChild(input);
  box.appendChild(result);
  host.appendChild(box);

  input.addEventListener("keydown", function (event) {
    // Neither the card's own key handlers nor Omnia's other page scripts see a key typed here.
    event.stopPropagation();
    if (event.key === "Escape") {
      event.preventDefault();
      input.blur();
      return;
    }
    if (event.key !== "Enter" || event.isComposing) {
      return;
    }
    event.preventDefault();
    send("typed", {text: input.value}, function (reply) {
      if (!reply || !reply.ok) {
        return;
      }
      // Anki's comparison (typeGood / typeBad / typeMissed spans), HTML Anki escaped.
      result.innerHTML = reply.compare || "";
      if (reply.right) {
        input.readOnly = true;
      } else {
        input.value = "";
        input.focus({preventScroll: true});
      }
      // Under a long back, the comparison drawn under the bar can fall below the window: the
      // bar and the comparison are brought into view (the keys stay in the box).
      if (typeof box.scrollIntoView === "function") {
        box.scrollIntoView({block: "nearest"});
      }
    });
  });
  input.addEventListener("focus", function () {
    send("typed_focus", {focused: true});
  });
  input.addEventListener("blur", function () {
    send("typed_focus", {focused: false});
  });
  input.focus();
})(__BAR__);

// ===REMOVE===
(function () {
  var box = document.getElementById("omnia-typed");
  if (box) {
    box.parentNode.removeChild(box);
  }
})();
