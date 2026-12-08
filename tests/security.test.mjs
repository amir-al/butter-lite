import {test} from 'node:test';
import assert from 'node:assert/strict';
import {readFileSync,readdirSync} from 'node:fs';
const root=new URL('../extension/',import.meta.url);
const manifest=JSON.parse(readFileSync(new URL('manifest.json',root)));
test('strict MV3 permission and host allowlist',()=>{
  assert.equal(manifest.manifest_version,3);
  assert.equal(manifest.version,'0.2.0');
  assert.deepEqual(manifest.permissions,['storage']);
  assert.deepEqual(Object.keys(manifest).sort(),['action','content_scripts','content_security_policy','description','manifest_version','minimum_chrome_version','name','permissions','version'].sort());
  assert.deepEqual(manifest.content_scripts,[
    {matches:['https://chatgpt.com/*'],js:['throttle.js'],run_at:'document_start',world:'MAIN'},
    {matches:['https://chatgpt.com/*'],js:['settings.js'],css:['layout.css'],run_at:'document_start',world:'ISOLATED'}
  ]);
  assert.equal(manifest.action.default_popup,'popup.html');
  assert.match(manifest.content_security_policy.extension_pages,/connect-src 'none'/);
});
test('runtime file and prohibited API allowlists',()=>{
  assert.deepEqual(readdirSync(root).sort(),['layout.css','manifest.json','popup.css','popup.html','popup.js','settings.js','throttle.js']);
  for(const name of readdirSync(root)){
    if(name==='manifest.json')continue;
    const source=readFileSync(new URL(name,root),'utf8');
    assert.doesNotMatch(source,/\b(fetch|XMLHttpRequest|WebSocket|EventSource|sendBeacon|indexedDB|localStorage|sessionStorage|eval|importScripts|cookies)\b|backend-api|\/api\/auth|https?:\/\//i,name);
    assert.doesNotMatch(source,/\bnew\s+Function\b|\bimport\s*\(|@import\b|url\s*\(/i,name);
  }
  const css=readFileSync(new URL('layout.css',root),'utf8');
  assert.doesNotMatch(css,/opacity\s*:|display\s*:\s*none|content-visibility\s*:/);
});
