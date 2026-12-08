'use strict';
const byId = id => document.getElementById(id);
const select = byId('interval'), layout = byId('layout'), refresh = byId('refresh');
const status = byId('status'), metrics = byId('metrics'), diagnostic = byId('diagnostic');
const valid = n => [0,100,250,500,1000].includes(n) ? n : 0;
let sequence = 0;
async function inspect() {
  const request = ++sequence;
  metrics.hidden = true;
  status.textContent = 'Checking active tab…';
  diagnostic.textContent = '';
  try {
    const [tab] = await chrome.tabs.query({active:true,currentWindow:true});
    if (!Number.isInteger(tab?.id)) throw new Error('Unavailable');
    const data = await chrome.tabs.sendMessage(tab.id,{type:'butter-lite-status'});
    if (request !== sequence) return;
    if (!data?.installed) throw new Error('Unavailable');
    status.textContent = data.interval === 0 ? 'Native mode' : data.matched ? 'Streaming callback detected' : 'Ready · awaiting a matching stream';
    diagnostic.textContent = data.interval && !data.matched ? 'Start a response, then refresh. Zero matches after a full response may indicate a changed frontend.' : 'Counters are local to this page load. Max wait includes ordinary frame scheduling.';
    for (const key of ['matched','published','pending','bypassed']) byId(key).textContent = String(data[key]);
    byId('delay').textContent = data.maxDelayMs + ' ms';
    metrics.hidden = false;
  } catch {
    if (request !== sequence) return;
    status.textContent = 'ChatGPT tab not detected';
    diagnostic.textContent = 'Open or reload ChatGPT, then reopen this popup.';
  }
}
async function save() {
  select.disabled = layout.disabled = true;
  try {
    await chrome.storage.local.set({interval:valid(Number(select.value)), layout:layout.checked});
    await inspect();
  } catch { status.textContent = 'Could not save preferences.'; }
  finally { select.disabled = layout.disabled = false; }
}
chrome.storage.local.get({interval:0,layout:false}).then(prefs => {
  select.value = String(valid(prefs.interval));
  layout.checked = prefs.layout === true;
  select.disabled = layout.disabled = false;
  return inspect();
}).catch(() => {status.textContent = 'Could not load preferences.';});
select.addEventListener('change',save);
layout.addEventListener('change',save);
refresh.addEventListener('click',inspect);
