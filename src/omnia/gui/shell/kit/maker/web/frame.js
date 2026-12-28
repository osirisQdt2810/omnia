/**
 * @fileoverview The frame of a window that makes notes: `OmniaMaker`, and `omniaEl` its views are
 * written with.
 *
 * Python holds the state and pushes it whole (`omniaMaker.show(state)`); `state.step` names the view
 * that draws it. A view is `{mount(body), update(state), heard(topic, what), leave()}`, all but
 * `mount` and `update` optional. What is too heavy to send with every state (a still, a clip) comes
 * beside it (`omniaMaker.tell(topic, what)`).
 */

/**
 * An element, without markup: `omniaEl("button.mk-go", {type: "button", onclick: go}, "Go on")`.
 * @param {string} spec Its tag and classes.
 * @param {?Object=} attrs Attributes; `on…` are listeners, `text` its words; null and false: none.
 * @param {(string|!Node|!Array)=} inside What stands in it; null and "" are left out.
 * @return {!Element}
 */
function omniaEl(spec, attrs, inside) {
  const parts = spec.split(".");
  const node = document.createElement(parts[0]);
  if (parts.length > 1) {
    node.className = parts.slice(1).join(" ");
  }
  const props = ["value", "checked", "disabled", "hidden", "tabIndex", "id"];
  Object.keys(attrs || {}).forEach(function (name) {
    const value = attrs[name];
    if (props.indexOf(name) >= 0) {
      if (value !== undefined && value !== null) {
        node[name] = value;
      }
    } else if (value === null || value === undefined || value === false) {
      return;
    } else if (name.slice(0, 2) === "on") {
      node.addEventListener(name.slice(2), value);
    } else if (name === "text") {
      node.textContent = value;
    } else {
      node.setAttribute(name, value === true ? "" : String(value));
    }
  });
  omniaPut(node, inside);
  return node;
}

/** Put `inside` (a string, an element, or a list of them) at the end of `node`. */
function omniaPut(node, inside) {
  [].concat(inside === undefined ? [] : inside).forEach(function (one) {
    if (one !== null && one !== "" && one !== undefined) {
      node.appendChild(typeof one === "string" ? document.createTextNode(one) : one);
    }
  });
}

/** Have `node` hold `inside` and nothing else. */
function omniaFill(node, inside) {
  node.textContent = "";
  omniaPut(node, inside);
}

/** `text` with what stands in for `{name}` drawn bold: `omniaBold("In {deck}", {deck: "A::B"})`. */
function omniaBold(text, names) {
  return text.split(/(\{\w+\})/).map(function (part) {
    const name = part.slice(1, -1);
    return part[0] === "{" && name in names ? omniaEl("b", {text: names[name]}) : part;
  });
}

/** What went wrong or what is missing, with what helps beside it: `null` when there is nothing. */
function omniaSay(text, help) {
  return text ? omniaEl("div.mk-say", {role: "alert"}, omniaEl("div", {}, [text, help || null])) : null;
}

/** The window's page: one step at a time. */
class OmniaMaker {
  /**
   * @param {string} name Whose ops it sends.
   * @param {!Object<string, function(!OmniaMaker): !Object>} views What draws each step.
   * @param {{heard: function(string, *)}=} store Hears all that comes beside the state, whatever
   *     step is on screen, and keeps it for the others.
   */
  constructor(name, views, store) {
    this.name = name;
    this.views = views;
    this.store = store || null;
    this.step = "";
    this.view = null;
    this.state = {};
    this.body = document.getElementById("mk-body");
    this.foot = document.getElementById("mk-foot");
    this.live = document.getElementById("mk-live");
    this.footed = "";
    document.addEventListener("keydown", this.keyed.bind(this));
  }

  /** Ask Python for `op`. */
  send(op, data) {
    omniaSend(this.name, op, data || {});
  }

  /** Draw `state`: a new step is drawn from nothing, the one on screen is only brought up to date. */
  show(state) {
    this.state = state;
    if (state.step !== this.step) {
      if (this.view && this.view.leave) {
        this.view.leave();
      }
      this.step = state.step;
      this.body.textContent = "";
      this.body.className = "mk-body mk-at-" + state.step;
      this.body.scrollTop = 0;
      this.setFoot(null);
      this.view = this.views[state.step](this);
      this.view.mount(this.body);
      this.view.update(state);
      this.focusStep();
    } else {
      this.view.update(state);
    }
  }

  /** What comes beside the state. */
  tell(topic, what) {
    if (this.store) {
      this.store.heard(topic, what);
    }
    if (this.view && this.view.heard) {
      this.view.heard(topic, what);
    }
  }

  /** A new step is read out from its top, and the keyboard starts there. */
  focusStep() {
    const first = this.body.querySelector("[data-first]");
    if (first && first.focus) {
      first.focus({preventScroll: true});
    }
  }

  /** Have a screen reader say `text`, once. */
  announce(text) {
    if (this.live.textContent !== text) {
      this.live.textContent = text;
    }
  }

  /**
   * The foot: what is said there, and its buttons.
   * @param {?{said: !Array, buttons: !Array<{name: string, text: string, press: function(),
   *     main: boolean, off: boolean}>}} foot null: none.
   */
  setFoot(foot) {
    if (!foot) {
      this.footed = "";
      this.foot.textContent = "";
      return;
    }
    // Drawn anew only when it changed: a button under the pointer, or with the focus, stays.
    const words = foot.said.map(function (one) {
      return one && one.textContent !== undefined ? one.textContent : one;
    });
    const now = JSON.stringify([words, foot.buttons.map(function (b) {
      return [b.name, b.text, !!b.off];
    })]);
    if (now === this.footed) {
      return;
    }
    this.footed = now;
    const on = document.activeElement && document.activeElement.getAttribute
      ? document.activeElement.getAttribute("data-act") : null;
    const buttons = foot.buttons.map(function (b) {
      return omniaEl(b.main ? "button.mk-go" : "button.mk-other", {
        type: "button", "data-act": b.name, disabled: !!b.off, onclick: b.press, text: b.text,
      });
    });
    omniaFill(this.foot, [
      omniaEl("div.mk-foot-said", {}, foot.said),
      omniaEl("div.mk-foot-acts", {}, buttons),
    ]);
    buttons.forEach(function (button) {
      if (on && button.getAttribute("data-act") === on && button.focus) {
        button.focus();
      }
    });
  }

  /** Enter goes on, unless something that takes Enter itself has the focus. */
  keyed(event) {
    if (event.key !== "Enter" || event.defaultPrevented) {
      return;
    }
    const at = event.target;
    const takes = at && at.tagName && /^(BUTTON|INPUT|A|VIDEO|AUDIO)$/.test(at.tagName);
    const main = this.foot.querySelector(".mk-go");
    if (main && !main.disabled && (!takes || event.ctrlKey || event.metaKey)) {
      event.preventDefault();
      main.click();
    }
  }
}
