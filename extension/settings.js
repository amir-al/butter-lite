(() => {
  'use strict';
  let prefs = {interval:0, layout:false};
  const normalize = value => [0,100,250,500,1000].includes(value) ? value : 0;
  const render = () => {
    const root = document.documentElement;
    if (!root) return;
    root.setAttribute('data-butter-lite-ms', String(prefs.interval));
    root.setAttribute('data-butter-lite-layout', prefs.layout ? 'on' : 'off');
    document.dispatchEvent(new Event('butter-lite-settings'));
  };
  if (!document.documentElement) document.addEventListener('DOMContentLoaded', render, {once:true});
  const touched = new Set();
  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== 'local') return;
    if (changes.interval) { touched.add('interval'); prefs.interval = normalize(changes.interval.newValue); }
    if (changes.layout) { touched.add('layout'); prefs.layout = changes.layout.newValue === true; }
    render();
  });
  chrome.storage.local.get(prefs).then(value => {
    if (!touched.has('interval')) prefs.interval = normalize(value.interval);
    if (!touched.has('layout')) prefs.layout = value.layout === true;
    render();
  }).catch(render);

  // Only accept bounded numeric diagnostics from the untrusted page world.
  // Never send page-supplied strings, URLs or content back to the popup.
  const numbers = ['matched','published','pending','bypassed','maxDelayMs'];
  chrome.runtime.onMessage.addListener((message, sender, respond) => {
    if (sender.id !== chrome.runtime.id || message?.type !== 'butter-lite-status') return;
    let result = null;
    const receive = event => {
      if (typeof event.detail !== 'string' || event.detail.length > 512) return;
      try {
        const s = JSON.parse(event.detail);
        if (typeof s.installed !== 'boolean' || ![0,100,250,500,1000].includes(s.interval)) return;
        if (!numbers.every(key => Number.isSafeInteger(s[key]) && s[key] >= 0)) return;
        if (s.pending > 16 || s.published > s.matched || s.bypassed > s.matched) return;
        result = {installed:s.installed, interval:s.interval, layout:prefs.layout};
        for (const key of numbers) result[key] = s[key];
      } catch {}
    };
    document.addEventListener('butter-lite-status-response', receive);
    try { document.dispatchEvent(new Event('butter-lite-status-request')); }
    finally { document.removeEventListener('butter-lite-status-response', receive); }
    respond(result);
  });
})();
