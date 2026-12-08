// Adapted from SimianW/butter v0.1.0-alpha.23 (MIT; see LICENSE).
// The only callback we delay is the exact known streaming smoother signature.
(() => {
  'use strict';
  const mark = Symbol.for('butter-lite.installed');
  if (window[mark]) return;
  window[mark] = true;

  const raf = window.requestAnimationFrame.bind(window);
  const caf = window.cancelAnimationFrame.bind(window);
  const fnSource = Function.prototype.toString;
  const signature = /^\(\)\s*=>\s*\{\s*this\.frame\s*=\s*void 0\s*,\s*this\.publish\(\)\s*;?\s*\}$/;
  const known = new WeakMap();
  const valid = value => [100, 250, 500, 1000].includes(value) ? value : 0;
  let mode = valid(Number(document.documentElement?.getAttribute('data-butter-lite-ms')));
  let lastRun = -Infinity;
  let matched = 0, published = 0, bypassed = 0, maxDelayMs = 0;
  const pending = new Map();
  const MAX_PENDING = 16;

  function matches(cb) {
    if (typeof cb !== 'function' || cb.length !== 0) return false;
    if (known.has(cb)) return known.get(cb);
    let result = false;
    try { result = signature.test(fnSource.call(cb)); } catch {}
    known.set(cb, result);
    return result;
  }

  function cancelEntry(entry) {
    if (entry.timer !== null) clearTimeout(entry.timer);
    if (entry.realId !== null) caf(entry.realId);
    entry.timer = null;
    entry.realId = null;
  }

  function update() {
    const next = valid(Number(document.documentElement?.getAttribute('data-butter-lite-ms')));
    if (next === mode) return;
    mode = next;
    lastRun = -Infinity;
    // Release deferred frames promptly when the user changes mode.
    for (const entry of pending.values()) {
      if (entry.timer !== null) {
        clearTimeout(entry.timer);
        entry.timer = null;
        entry.realId = raf(entry.attempt);
      }
    }
  }
  document.addEventListener('butter-lite-settings', update);

  const hook = function requestAnimationFrame(cb) {
    // Native mode does no DOM reads, regex matching or bookkeeping per frame.
    if (!mode || !matches(cb)) return raf(cb);
    matched++;
    if (pending.size >= MAX_PENDING) { bypassed++; return raf(cb); }
    const start = performance.now();
    const entry = {timer:null, realId:null, attempt:null};
    let handle;
    entry.attempt = timestamp => {
      if (!pending.has(handle)) return;
      entry.realId = null;
      const now = performance.now();
      // Backpressure guard: under concurrent streams, prefer progress over starvation.
      const deadline = start + Math.min(1000, 2 * mode);
      const wait = Math.min(lastRun + mode, deadline) - now;
      if (mode && wait > 0) {
        entry.timer = setTimeout(() => {
          entry.timer = null;
          if (pending.has(handle)) entry.realId = raf(entry.attempt);
        }, wait);
        return;
      }
      pending.delete(handle);
      lastRun = now;
      published++;
      maxDelayMs = Math.max(maxDelayMs, Math.round(now - start));
      cb(timestamp);
    };
    handle = raf(entry.attempt);
    pending.set(handle, entry);
    return handle;
  };

  window.requestAnimationFrame = hook;
  window.cancelAnimationFrame = function cancelAnimationFrame(id) {
    if (!arguments.length) return caf();
    const key = (+id) >>> 0;
    const entry = pending.get(key);
    if (!entry) return caf(key);
    pending.delete(key);
    caf(key);
    cancelEntry(entry);
  };

  // Page-local, cumulative numeric diagnostics, never persisted.
  document.addEventListener('butter-lite-status-request', () => {
    document.dispatchEvent(new CustomEvent('butter-lite-status-response', {
      detail: JSON.stringify({
        interval: mode, installed: window.requestAnimationFrame === hook,
        matched, published, pending: pending.size, bypassed, maxDelayMs
      })
    }));
  });
})();
