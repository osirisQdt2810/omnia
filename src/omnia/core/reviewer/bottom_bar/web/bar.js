// Omnia's buttons in Anki's bottom bar, right after Edit: defines window.omniaBar once per page.
//
// Runs in the reviewer's BOTTOM webview. Anki builds that page once per review session
// (Reviewer._initWeb) and only ever replaces its #middle cell afterwards, so the row added here
// stays across cards; every statement the seam sends starts with this library, so a rebuilt page
// gets it back with the first one. ``__CSS__`` is replaced by bar.css, as a JSON string.
//
// The words come from Python (core/reviewer/bottom_bar) and reach the page through textContent
// or an attribute, never innerHTML. A click or a hover becomes a pycmd: the button's own
// ``omnia:<plugin>:<op>``, or one of the seam's ``omnia:bottom_bar:<op>`` messages.
(function (css) {
  if (window.omniaBar) {
    return;
  }
  var ID = "omnia-bar";
  var STYLE_ID = "omnia-bar-style";
  var SEAM = "omnia:bottom_bar:";
  // The spec each button was last drawn with, by plugin id: the listeners read it, so a click
  // always does what the button says now.
  var specs = {};

  function send(message) {
    // pycmd is missing in some places a page is drawn; nothing to tell there.
    if (typeof pycmd === "function") {
      pycmd(message);
    }
  }

  // Anki's Edit button: the one whose onclick is pycmd('edit'), else the first one in the bar's
  // left cell.
  function editButton() {
    var buttons = document.getElementsByTagName("button");
    for (var i = 0; i < buttons.length; i++) {
      if ((buttons[i].getAttribute("onclick") || "").indexOf("'edit'") >= 0) {
        return buttons[i];
      }
    }
    var cell = document.querySelector("td.stat");
    return cell ? cell.querySelector("button") : null;
  }

  function row() {
    var bar = document.getElementById(ID);
    if (bar) {
      return bar;
    }
    if (!document.getElementById(STYLE_ID)) {
      var style = document.createElement("style");
      style.id = STYLE_ID;
      style.textContent = css;
      document.head.appendChild(style);
    }
    bar = document.createElement("span");
    bar.id = ID;
    var edit = editButton();
    if (edit && edit.parentNode) {
      edit.parentNode.insertBefore(bar, edit.nextSibling);
    } else {
      document.body.appendChild(bar);
    }
    return bar;
  }

  function buttonOf(bar, plugin) {
    for (var i = 0; i < bar.children.length; i++) {
      if (bar.children[i].getAttribute("data-plugin") === plugin) {
        return bar.children[i];
      }
    }
    return null;
  }

  // The left edge the popover is placed by: both webviews span the window's width.
  function left(button) {
    return Math.round(button.getBoundingClientRect().left);
  }

  function build(plugin) {
    var button = document.createElement("button");
    button.type = "button";
    button.setAttribute("data-plugin", plugin);
    var icon = document.createElement("span");
    icon.className = "omnia-bar__icon";
    var label = document.createElement("span");
    label.className = "omnia-bar__label";
    button.appendChild(icon);
    button.appendChild(label);
    button.addEventListener("mouseenter", function () {
      send(SEAM + "hover:" + plugin + ":" + left(button));
    });
    button.addEventListener("mouseleave", function () {
      send(SEAM + "leave:" + plugin);
    });
    button.addEventListener("click", function (event) {
      event.preventDefault();
      button.blur(); // Space and Enter must keep answering the card
      var spec = specs[plugin];
      if (spec && spec.panel) {
        send(SEAM + "pin:" + plugin + ":" + left(button));
      } else if (spec && spec.click) {
        send(spec.click);
      }
    });
    return button;
  }

  function sortsBefore(a, b) {
    return a.order < b.order || (a.order === b.order && a.plugin < b.plugin);
  }

  // A new button goes before the first one that sorts after it. Only when it is created: a
  // button that moved under the pointer would fire mouseleave and mouseenter for nothing.
  function insert(bar, button, spec) {
    for (var i = 0; i < bar.children.length; i++) {
      var other = specs[bar.children[i].getAttribute("data-plugin")];
      if (other && sortsBefore(spec, other)) {
        bar.insertBefore(button, bar.children[i]);
        return;
      }
    }
    bar.appendChild(button);
  }

  // Draw (or redraw) one button from its spec.
  function upsert(spec) {
    specs[spec.plugin] = spec;
    var bar = row();
    var button = buttonOf(bar, spec.plugin);
    if (!button) {
      button = build(spec.plugin);
      insert(bar, button, spec);
    }
    button.className = "omnia-bar__btn" + (spec.state ? " omnia-bar__btn--" + spec.state : "");
    button.querySelector(".omnia-bar__icon").textContent = spec.icon;
    button.querySelector(".omnia-bar__label").textContent = spec.label;
    button.setAttribute("aria-label", spec.name);
    if (spec.panel) {
      button.setAttribute("aria-haspopup", "dialog");
    } else {
      button.removeAttribute("aria-haspopup");
    }
  }

  // Take one button off; the row goes with the last one.
  function drop(plugin) {
    delete specs[plugin];
    var bar = document.getElementById(ID);
    if (!bar) {
      return;
    }
    var button = buttonOf(bar, plugin);
    if (button) {
      bar.removeChild(button);
    }
    if (!bar.children.length && bar.parentNode) {
      bar.parentNode.removeChild(bar);
    }
  }

  // Draw every button, unless the row is already there: Anki rebuilt the page otherwise.
  function ensure(list) {
    if (document.getElementById(ID)) {
      return;
    }
    list.forEach(upsert);
  }

  function onKey(event) {
    if (event.key === "Escape") {
      send(SEAM + "close");
    }
  }

  // No button is left: the row, the stylesheet, the listener and this library go.
  function remove() {
    specs = {};
    [ID, STYLE_ID].forEach(function (id) {
      var node = document.getElementById(id);
      if (node && node.parentNode) {
        node.parentNode.removeChild(node);
      }
    });
    document.removeEventListener("keydown", onKey, true);
    delete window.omniaBar;
  }

  document.addEventListener("keydown", onKey, true);
  window.omniaBar = { upsert: upsert, drop: drop, ensure: ensure, remove: remove };
})(__CSS__);
