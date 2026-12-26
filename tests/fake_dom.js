// Just enough of a browser page to run Omnia's reviewer scripts in node (tests only).
//
// Elements with ids, classes, attributes, text, inline style, listeners and a size; compound
// selectors (tag, #id, .class, [attr], [attr="value"]); a document whose listeners see an
// event before (capture) and after (bubble) the target's own, and that no event lands on
// inside an `inert` node; a window with listeners a test fires by hand (``fireWindow(type)``);
// a MutationObserver a test fires by hand (``mutated(node)``); a recording ``pycmd``. A test
// pushes what it wants to check onto ``out``, which the runner prints as JSON. Sizes are what
// a test sets: ``_left``, ``_width``, ``_height``.

// An element's inline style: properties, and the custom ones ``setProperty`` writes.
function Style() {}
Style.prototype.setProperty = function (name, value) { this[name] = String(value); };
Style.prototype.removeProperty = function (name) { delete this[name]; };

function Node(tag) {
  this.tagName = tag.toUpperCase();
  this.children = [];
  this.parentNode = null;
  this.className = "";
  this.attrs = {};
  this.handlers = {};
  this.id = "";
  this.style = new Style();
  this._text = "";
  this._left = 0;
  this._width = 0;
  this._height = 0;
  this.scrollTop = 0;
  this.offsetTop = 0;
  var self = this;
  this.classList = {
    contains: function (c) { return self.className.split(/\s+/).indexOf(c) >= 0; },
    // Several classes at once, as the DOM's classList takes them.
    add: function () {
      for (var i = 0; i < arguments.length; i++) {
        if (!this.contains(arguments[i])) { self.className = (self.className + " " + arguments[i]).trim(); }
      }
    },
    remove: function () {
      var gone = Array.prototype.slice.call(arguments);
      self.className = self.className.split(/\s+/).filter(function (x) { return x && gone.indexOf(x) < 0; }).join(" ");
    },
    toggle: function (c, force) {
      var on = force === undefined ? !this.contains(c) : !!force;
      if (on) { this.add(c); } else { this.remove(c); }
      return on;
    },
  };
}
Object.defineProperty(Node.prototype, "textContent", {
  get: function () { return this._text + this.children.map(function (c) { return c.textContent; }).join(""); },
  set: function (v) { this.children = []; this._text = String(v); },
});
Object.defineProperty(Node.prototype, "firstChild", { get: function () { return this.children[0] || null; } });
Object.defineProperty(Node.prototype, "nextSibling", {
  get: function () {
    if (!this.parentNode) { return null; }
    var kids = this.parentNode.children;
    return kids[kids.indexOf(this) + 1] || null;
  },
});
Object.defineProperty(Node.prototype, "offsetWidth", { get: function () { return this._width; } });
Object.defineProperty(Node.prototype, "offsetHeight", { get: function () { return this._height; } });
Object.defineProperty(Node.prototype, "isConnected", { get: function () { return documentElement.contains(this); } });
function detach(node) {
  if (node.parentNode) { node.parentNode.removeChild(node); }
}
Node.prototype.appendChild = function (c) { detach(c); c.parentNode = this; this.children.push(c); return c; };
Node.prototype.removeChild = function (c) { this.children.splice(this.children.indexOf(c), 1); c.parentNode = null; return c; };
Node.prototype.insertBefore = function (c, ref) {
  if (!ref) { return this.appendChild(c); }
  detach(c);
  c.parentNode = this;
  this.children.splice(this.children.indexOf(ref), 0, c);
  return c;
};
Node.prototype.setAttribute = function (k, v) { this.attrs[k] = String(v); };
Node.prototype.getAttribute = function (k) { return k in this.attrs ? this.attrs[k] : null; };
Node.prototype.hasAttribute = function (k) { return k in this.attrs; };
Node.prototype.removeAttribute = function (k) { delete this.attrs[k]; };
Node.prototype.addEventListener = function (t, fn) { (this.handlers[t] = this.handlers[t] || []).push(fn); };
Node.prototype.blur = function () {};
Node.prototype.getBoundingClientRect = function () {
  return { left: this._left, top: 0, width: this._width, right: this._left + this._width };
};
Node.prototype.click = function () { fire(this, "click"); };
Node.prototype.contains = function (o) { for (; o; o = o.parentNode) { if (o === this) { return true; } } return false; };
Node.prototype.all = function () {
  var found = [];
  this.children.forEach(function (c) { found.push(c); found = found.concat(c.all()); });
  return found;
};
// Compound selectors, any of a comma-separated list: tag, #id, .class (any number), [attr] and
// [attr="value"].
function matches(node, selector) {
  return selector.split(",").some(function (one) { return matchesOne(node, one); });
}
function matchesOne(node, selector) {
  var part = /([a-zA-Z][\w-]*)|#([\w-]+)|\.([\w-]+)|\[([\w-]+)(?:="([^"]*)")?\]/g;
  var m;
  while ((m = part.exec(selector))) {
    if (m[1] && node.tagName !== m[1].toUpperCase()) { return false; }
    if (m[2] && node.id !== m[2]) { return false; }
    if (m[3] && !node.classList.contains(m[3])) { return false; }
    if (m[4] && !(m[4] in node.attrs)) { return false; }
    if (m[4] && m[5] !== undefined && node.attrs[m[4]] !== m[5]) { return false; }
  }
  return true;
}
Node.prototype.querySelectorAll = function (s) { return this.all().filter(function (n) { return matches(n, s); }); };
Node.prototype.querySelector = function (s) { return this.querySelectorAll(s)[0] || null; };
Node.prototype.getElementsByTagName = function (t) { return this.querySelectorAll(t); };

var docListeners = [];
// What a user's event lands on: as in a browser, an `inert` node (and all inside it) is never
// hit, so the event goes to the node around the outermost inert one.
function hitTarget(target) {
  var hit = target;
  for (var n = target; n; n = n.parentNode) {
    if (n.inert) { hit = n.parentNode; }
  }
  return hit;
}
function fire(target, type, extra) {
  target = hitTarget(target) || target;
  dispatch(target, Object.assign({type: type, bubbles: true}, extra || {}));
}
// As a browser does, the path an event bubbles along is fixed before any handler runs: a
// handler that moves a node (a dropdown's list put back in its control) does not change who
// hears this event.
function dispatch(target, ev) {
  var stopped = false;
  var type = ev.type;
  ev.target = target;
  var own = ev.stopPropagation;
  ev.stopPropagation = function () { stopped = true; if (own) { own(); } };
  var ended = false;  // as in a browser, no later handler of the same node hears it either
  ev.stopImmediatePropagation = function () { ended = true; ev.stopPropagation(); };
  ev.preventDefault = ev.preventDefault || function () {};
  var path = [];
  for (var n = target; n; n = n.parentNode) {
    path.push(n);
    if (!ev.bubbles) { break; }
  }
  docListeners.filter(function (l) { return l.type === type && l.capture; }).forEach(function (l) { if (!ended) { l.fn(ev); } });
  for (var i = 0; i < path.length && !stopped; i++) {
    (path[i].handlers[type] || []).forEach(function (fn) { if (!ended) { fn(ev); } });
  }
  if (!stopped && ev.bubbles) {
    docListeners.filter(function (l) { return l.type === type && !l.capture; }).forEach(function (l) { l.fn(ev); });
  }
}
// What a page script makes with `new Event(type, {bubbles})` and hands to dispatchEvent.
function Event(type, init) {
  this.type = type;
  this.bubbles = !!(init && init.bubbles);
}
Node.prototype.dispatchEvent = function (ev) { dispatch(this, ev); return true; };
var documentElement = new Node("html");
var document = {
  head: new Node("head"),
  body: new Node("body"),
  createElement: function (t) { return new Node(t); },
  // A text node: a node with words and no tag of its own (it matches no selector).
  createTextNode: function (text) { var n = new Node("#text"); n.textContent = text; return n; },
  getElementById: function (id) {
    return documentElement.all().find(function (n) { return n.id === id; }) || null;
  },
  querySelectorAll: function (s) { return documentElement.querySelectorAll(s); },
  querySelector: function (s) { return documentElement.querySelector(s); },
  getElementsByTagName: function (t) { return documentElement.getElementsByTagName(t); },
  addEventListener: function (t, fn, capture) { docListeners.push({ type: t, fn: fn, capture: !!capture }); },
  removeEventListener: function (t, fn, capture) {
    docListeners = docListeners.filter(function (l) { return !(l.type === t && l.fn === fn && l.capture === !!capture); });
  },
};
// An event dispatched at the document itself: only its own listeners hear it.
document.dispatchEvent = function (ev) {
  docListeners.filter(function (l) { return l.type === ev.type; }).forEach(function (l) { l.fn(ev); });
  return true;
};
document.documentElement = documentElement;
documentElement.appendChild(document.head);
documentElement.appendChild(document.body);

var observers = [];
function MutationObserver(callback) { this.callback = callback; this.target = null; }
MutationObserver.prototype.observe = function (target, options) {
  this.target = target;
  this.options = options || {};
  observers.push(this);
};
MutationObserver.prototype.disconnect = function () {
  var self = this;
  observers = observers.filter(function (o) { return o !== self; });
};
// What the browser does after ``node``'s children (or, for a subtree observer, anything inside
// it) change: tell whoever observes it.
function mutated(node) {
  observers.filter(function (o) { return o.target === node; }).forEach(function (o) { o.callback([]); });
}

var windowListeners = [];
var window = {
  innerWidth: 1000,
  addEventListener: function (t, fn) { windowListeners.push({ type: t, fn: fn }); },
  removeEventListener: function (t, fn) {
    windowListeners = windowListeners.filter(function (l) { return !(l.type === t && l.fn === fn); });
  },
};
function fireWindow(type) {
  windowListeners.filter(function (l) { return l.type === type; }).forEach(function (l) { l.fn({ type: type }); });
}
var calls = [];
function pycmd(msg, cb) { calls.push(msg); if (cb) { cb(null); } }
var out = [];

// An element with ``attrs`` (id, class and anything else), appended to ``parent``.
function make(parent, tag, attrs, text) {
  var node = document.createElement(tag);
  Object.keys(attrs || {}).forEach(function (k) {
    if (k === "id") { node.id = attrs[k]; } else if (k === "class") { node.className = attrs[k]; } else { node.setAttribute(k, attrs[k]); }
  });
  if (text) { node.textContent = text; }
  parent.appendChild(node);
  return node;
}
