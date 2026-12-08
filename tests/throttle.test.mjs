import { test } from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import { readFileSync } from 'node:fs';
const code = readFileSync(new URL('../extension/throttle.js',import.meta.url),'utf8');
function fixture(ms=250){
  let now=0,id=0,mode=ms,frames=new Map(),timers=new Map(),events=new Map(),status;
  const doc={documentElement:{getAttribute:()=>String(mode)},addEventListener:(name,cb)=>events.set(name,cb),dispatchEvent:e=>{if(e.type==='butter-lite-status-response')status=JSON.parse(e.detail)}};
  const context=vm.createContext({document:doc,location:{pathname:'/'},performance:{now:()=>now},requestAnimationFrame:cb=>{if(typeof cb!=='function')throw new TypeError('callback');const key=++id;frames.set(key,cb);return key},cancelAnimationFrame:key=>frames.delete(key),setTimeout:(cb,wait)=>{const key=++id;timers.set(key,{cb,due:now+wait});return key},clearTimeout:key=>timers.delete(key),CustomEvent:class{constructor(type,options){this.type=type;this.detail=options.detail}}});
  context.window=context;vm.runInContext(code,context);
  vm.runInContext('var calls=[];var obj={frame:0,publish(){calls.push(performance.now())},schedule(){return requestAnimationFrame(()=>{this.frame=void 0,this.publish()})}};',context);
  return {context,calls:context.calls,schedule:()=>vm.runInContext('obj.schedule()',context),native:()=>vm.runInContext('requestAnimationFrame(()=>calls.push(performance.now()))',context),cancel:key=>context.cancelAnimationFrame(key),mode:value=>mode=value,step:t=>{now=t;for(const [key,val] of [...timers])if(val.due<=t){timers.delete(key);val.cb()}const batch=[...frames];frames.clear();for(const [,cb] of batch)cb(t)},status:()=>{events.get('butter-lite-status-request')();return status}};
}
test('native default and unknown callbacks remain unthrottled',()=>{const f=fixture(0);f.schedule();f.step(16);f.schedule();f.step(32);assert.deepEqual([...f.calls],[16,32]);assert.equal(f.status().matched,0);f.mode(250);f.native();f.step(48);f.native();f.step(64);assert.deepEqual([...f.calls],[16,32,48,64]);assert.equal(f.status().matched,0)});
test('recognized callbacks throttle at chosen interval',()=>{const f=fixture();f.schedule();f.step(16);f.schedule();f.step(32);f.step(250);assert.deepEqual([...f.calls],[16]);f.step(266);assert.deepEqual([...f.calls],[16,266]);assert.equal(f.status().matched,2);assert.equal(f.status().published,2)});
test('cancellation before initial frame and during deferred timer',()=>{const f=fixture();f.cancel(f.schedule());f.step(16);assert.equal(f.calls.length,0);f.schedule();f.step(32);const handle=f.schedule();f.step(48);f.cancel(handle);f.step(400);assert.deepEqual([...f.calls],[32]);assert.equal(f.status().pending,0)});
test('concurrent recognized callbacks respect global spacing',()=>{const f=fixture();f.schedule();f.schedule();f.schedule();f.step(16);f.step(266);f.step(516);assert.deepEqual([...f.calls],[16,266,516])});
test('invalid setting fails open and native callback validation remains',()=>{const f=fixture(123);f.schedule();f.step(16);f.schedule();f.step(32);assert.deepEqual([...f.calls],[16,32]);assert.throws(()=>f.context.requestAnimationFrame(null),TypeError)});
test('reinstallation does not stack hooks',()=>{const f=fixture();const original=f.context.requestAnimationFrame;vm.runInContext(code,f.context);assert.equal(f.context.requestAnimationFrame,original)});
test('switch to native while delayed releases pending callback',()=>{const f=fixture();f.schedule();f.step(16);f.schedule();f.step(32);f.mode(0);f.step(266);assert.deepEqual([...f.calls],[16,266]);assert.equal(f.status().pending,0)});
