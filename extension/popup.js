'use strict';
const select = document.getElementById('interval');
const status = document.getElementById('status');
select.disabled = true;
chrome.storage.local.get({ interval: 0 }).then(({ interval }) => {
  select.value = String([0, 100, 250, 500, 1000].includes(interval) ? interval : 0);
  select.disabled = false;
  status.textContent = 'Local preference only.';
}).catch(() => { status.textContent = 'Unable to load preferences.'; });
select.addEventListener('change', async () => {
  select.disabled = true;
  try { await chrome.storage.local.set({ interval: Number(select.value) }); status.textContent = 'Saved. Applies to open ChatGPT tabs.'; }
  catch { status.textContent = 'Could not save. Reopen this popup.'; }
  finally { select.disabled = false; }
});
