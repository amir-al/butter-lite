// Adapted from SimianW/butter v0.1.0-alpha.23, extension/stream/throttle-main.js.
// Copyright (c) 2026 SimianW; MIT, see LICENSE.
(() => {
  'use strict';
  const mark = Symbol.for('butter-lite.installed');
  if (window[mark]) return;
  window[mark] = true;
  const raf = window.requestAnimationFrame.bind(window);
  const caf = window.cancelAnimationFrame.bind(window);
  const fnToString = Function.prototype.toString;
  const signature = /^\(\)\s*=>\s*\{\s*this\.frame\s*=\s*void 0\s*,\s*this\.publish\(\)\s*;?\s*\}$/;
  const matches = cb => {
    try { return typeof cb === 'function' && cb.length === 0 && signature.test(fnToString.call(cb)); }
    catch { return false; }
  };
  const interval = () => {
    const value = Number(document.documentElement?.getAttribute('data-butter-lite-ms'));
    return [100, 250, 500, 1000].includes(value) ? value : 0;
  };
  const pending = new Map();
  let lastRun = -Infinity;
  let matched = 0;
  let published = 0;
  let path = location.pathname;
  const reset = () => {
    if (path !== location.pathname) { path = location.pathname; matched = 0; published = 0; lastRun = -Infinity; }
  };
  const hook = function requestAnimationFrame(cb) {
    if (!interval() || !matches(cb)) return raf(cb);
    reset(); matched++;
    const entry = { timer: null, realId: null };
    let handle;
    const attempt = timestamp => {
      if (!pending.has(handle)) return;
      reset();
      const wait = lastRun + interval() - performance.now();
      if (interval() && wait > 0) {
        entry.timer = setTimeout(() => {
          entry.timer = null;
          if (pending.has(handle)) entry.realId = raf(attempt);
        }, wait);
        return;
      }
      pending.delete(handle);
      lastRun = performance.now(); published++;
      cb(timestamp);
    };
    handle = raf(attempt);
    pending.set(handle, entry);
    return handle;
  };
  window.requestAnimationFrame = hook;
  window.cancelAnimationFrame = function cancelAnimationFrame(id) {
    const entry = pending.get(id);
    if (!entry) return caf(id);
    pending.delete(id); caf(id);
    if (entry.timer !== null) clearTimeout(entry.timer);
    if (entry.realId !== null) caf(entry.realId);
  };
  // Numeric diagnostics only. No account, conversation or message data.
  document.addEventListener('butter-lite-status-request', () => {
    reset();
    document.dispatchEvent(new CustomEvent('butter-lite-status-response', {
      detail: JSON.stringify({ interval: interval(), installed: window.requestAnimationFrame === hook, matched, published, pending: pending.size })
    }));
  });
})();
