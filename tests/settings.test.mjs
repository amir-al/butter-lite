import {test} from 'node:test';
import assert from 'node:assert/strict';
import vm from 'node:vm';
import {readFileSync} from 'node:fs';
const source=readFileSync(new URL('../extension/settings.js',import.meta.url),'utf8');
async function fixture(initial={interval:250,layout:true}){
  let listener,change,resolveGet,response=null;const attrs=new Map(),listeners=new Map();
  const document={documentElement:{setAttribute:(k,v)=>attrs.set(k,v)},addEventListener:(k,fn)=>listeners.set(k,fn),removeEventListener:(k,fn)=>{if(listeners.get(k)===fn)listeners.delete(k)},dispatchEvent:e=>{if(e.type==='butter-lite-status-request')listeners.get('butter-lite-status-response')?.({detail:response});else listeners.get(e.type)?.(e)}};
  const chrome={storage:{local:{get:()=>new Promise(r=>resolveGet=r)},onChanged:{addListener:fn=>change=fn}},runtime:{id:'local',onMessage:{addListener:fn=>listener=fn}}};
  vm.runInNewContext(source,{document,chrome,Event:class{constructor(type){this.type=type}}});
  return {attrs,finish:async()=>{resolveGet(initial);await new Promise(r=>setImmediate(r))},change:(c,area='local')=>change(c,area),query:(value,sender='local')=>{response=value;let result;listener({type:'butter-lite-status'},{id:sender},v=>result=v);return result}};
}
test('storage preference validation and defaults',async()=>{const f=await fixture({interval:999,layout:'true'});await f.finish();assert.equal(f.attrs.get('data-butter-lite-ms'),'0');assert.equal(f.attrs.get('data-butter-lite-layout'),'off');f.change({interval:{newValue:500},layout:{newValue:true}});assert.equal(f.attrs.get('data-butter-lite-ms'),'500');assert.equal(f.attrs.get('data-butter-lite-layout'),'on')});
test('late initial read cannot overwrite recent preference change',async()=>{const f=await fixture();f.change({interval:{newValue:0}});await f.finish();assert.equal(f.attrs.get('data-butter-lite-ms'),'0');assert.equal(f.attrs.get('data-butter-lite-layout'),'on')});
test('page diagnostics strip unknown fields and reject malformed values',async()=>{const f=await fixture();await f.finish();const base={installed:true,interval:250,matched:4,published:3,pending:1,bypassed:0,maxDelayMs:200};const r=f.query(JSON.stringify({...base,privateText:'never return'}));assert.equal(r.matched,4);assert.equal(r.privateText,undefined);assert.equal(f.query(JSON.stringify({...base,pending:99})),null);assert.equal(f.query('invalid'),null);assert.equal(f.query(JSON.stringify(base),'other'),undefined)});
