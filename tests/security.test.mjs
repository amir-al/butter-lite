import { test } from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync, readdirSync } from 'node:fs';
const root = new URL('../extension/', import.meta.url);
const manifest = JSON.parse(readFileSync(new URL('manifest.json', root)));
test('manifest allowlist', () => {
  assert.deepEqual(manifest.permissions, ['storage']);
  assert.equal(manifest.manifest_version, 3);
  assert.deepEqual(Object.keys(manifest).sort(), ['action','content_scripts','description','manifest_version','minimum_chrome_version','name','permissions','version'].sort());
  assert.deepEqual(manifest.content_scripts, [
    {matches:['https://chatgpt.com/*'],js:['throttle.js'],run_at:'document_start',world:'MAIN'},
    {matches:['https://chatgpt.com/*'],js:['settings.js'],run_at:'document_start',world:'ISOLATED'}
  ]);
  assert.deepEqual(manifest.action,{default_popup:'popup.html'});
});
test('runtime file and sensitive API denylist (defense in depth, not a proof)', () => {
  assert.deepEqual(readdirSync(root).sort(), ['manifest.json','popup.html','popup.js','settings.js','throttle.js']);
  for(const name of readdirSync(root)) {
    if(name === 'manifest.json') continue;
    const source = readFileSync(new URL(name,root),'utf8');
    assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|indexedDB|localStorage|sessionStorage|eval|importScripts|cookies)\b|backend-api|\/api\/auth|https?:\/\//i,name);
    assert.doesNotMatch(source,/\bnew\s+Function\b|\bimport\s*\(/,name);
  }
});
