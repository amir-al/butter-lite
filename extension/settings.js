(() => {
  'use strict';
  let latest = 0;
  const render = () => document.documentElement?.setAttribute('data-butter-lite-ms', String(latest));
  const apply = value => {
    latest = [0, 100, 250, 500, 1000].includes(value) ? value : 0;
    render();
  };
  if (!document.documentElement) document.addEventListener('DOMContentLoaded', render, { once: true });
  let changed = false;
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area === 'local' && changes.interval) { changed = true; apply(changes.interval.newValue); }
  });
  chrome.storage.local.get({ interval: 0 }).then(({ interval }) => {
    if (!changed) apply(interval);
  }).catch(() => { if (!changed) apply(0); });
})();
