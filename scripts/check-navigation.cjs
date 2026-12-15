/* Exercise menu behavior without browser or third-party dependencies. */
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const vm = require('node:vm');
const source = fs.readFileSync(path.join(__dirname, '../js/header-nav.js'), 'utf8');

function run(hasMenu) {
  let document;
  function element() {
    const classes = new Set();
    return {
      classList: {
        add: x => classes.add(x), remove: x => classes.delete(x),
        contains: x => classes.has(x),
        toggle(x, value) { value ? classes.add(x) : classes.delete(x); }
      },
      attributes: {}, events: {},
      setAttribute(k, v) { this.attributes[k] = v; },
      addEventListener(k, f) { this.events[k] = f; },
      removeEventListener(k) { delete this.events[k]; },
      focus() { document.activeElement = this; }
    };
  }
  const header = element(), nav = element(), toggle = element(), overlay = element();
  const close = element(), first = element(), last = element(), body = element(), mobile = element();
  mobile.matches = true;
  nav.querySelector = () => close;
  nav.querySelectorAll = () => [close, first, last];
  nav.contains = el => [close, first, last].includes(el);
  header.querySelector = selector => hasMenu ? {
    '[data-nav]': nav, '.nav-toggle': toggle,
    '[data-nav-overlay]': overlay, '[data-nav-close]': close
  }[selector] : null;
  document = Object.assign(element(), {body, querySelector: () => header});
  const window = Object.assign(element(), {
    scrollY: 0,
    matchMedia(query) { assert.equal(query, '(max-width: 1100px)'); return mobile; }
  });
  vm.runInNewContext(source, {window, document});
  window.initSiteHeader();
  assert.equal(header.classList.contains('nav-ready'), hasMenu);
  if (!hasMenu) return;
  assert.equal(nav.inert, true, 'closed mobile links must be inert');
  toggle.events.click();
  assert.equal(nav.inert, false);
  assert.equal(toggle.attributes['aria-expanded'], 'true');
  assert.equal(body.classList.contains('nav-open'), true);
  assert.equal(document.activeElement, close);
  let prevented = 0;
  document.activeElement = last;
  document.events.keydown({key: 'Tab', shiftKey: false, preventDefault() { prevented++; }});
  assert.equal(document.activeElement, close);
  document.events.keydown({key: 'Tab', shiftKey: true, preventDefault() { prevented++; }});
  assert.equal(document.activeElement, last);
  assert.equal(prevented, 2);
  close.events.click();
  assert.equal(document.activeElement, toggle);
  assert.equal(nav.inert, true);
  assert.equal(body.classList.contains('nav-open'), false);
  toggle.events.click();
  overlay.events.click();
  assert.equal(toggle.attributes['aria-expanded'], 'false');
  toggle.events.click();
  document.events.keydown({key: 'Escape'});
  assert.equal(document.activeElement, toggle);
  toggle.events.click();
  mobile.matches = false;
  mobile.events.change();
  assert.equal(nav.inert, false, 'desktop links must remain interactive');
  assert.equal(body.classList.contains('nav-open'), false);
  assert.equal(nav.classList.contains('is-open'), false);
  toggle.events.click();
  assert.equal(nav.classList.contains('is-open'), false, 'desktop must not open mobile drawer');
  document.activeElement = first;
  mobile.matches = true;
  mobile.events.change();
  assert.equal(nav.inert, true);
  assert.equal(document.activeElement, toggle);
  window.scrollY = 50;
  window.events.scroll();
  assert.equal(header.classList.contains('is-scrolled'), true);
  window.initSiteHeader();
  assert.equal(header.classList.contains('nav-ready'), true);
  assert.equal(body.classList.contains('nav-open'), false);
}
run(true);
run(false);
console.log('PASS: menu open/close, close button, overlay, keyboard loop, Escape, viewport change, scroll, reinitialization, fallback header.');
