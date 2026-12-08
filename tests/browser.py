"""Real Chromium extension smoke tests + repeatable synthetic CPU benchmarks.

No authenticated sessions, live ChatGPT traffic, prompts, account data or credentials.
The fixture modifies only a temporary copy's host match and appends a test-only
marker exposing its extension ID. The release tree remains unchanged.
"""
import argparse, json, os, random, shutil, statistics, tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT=Path(__file__).resolve().parents[1]
URL="http://127.0.0.1:8765/"
HTML="""<!doctype html><html><head><style>
body{font:15px system-ui;margin:0} .outer{container-type:inline-size;width:900px;margin:auto}
.min-h-full{container-type:inline-size;min-height:100vh;width:760px}
article{border-bottom:1px solid #ccc;padding:6px;max-width:90cqi}
article span{display:inline-block;margin:1px} #output{width:90cqi} pre{white-space:pre-wrap}
table{width:100%;border-collapse:collapse} td{border:1px solid #aaa}
</style></head><body><main class="outer"><div id="thread" class="[container-type:inline-size] min-h-full">
<div id="history"></div><div id="output"></div></div></main></body></html>"""
STATUS="""() => {let value=null;document.addEventListener('butter-lite-status-response',e=>value=JSON.parse(e.detail),{once:true});document.dispatchEvent(new Event('butter-lite-status-request'));return value}"""
MODE="""({ms,layout})=>{document.documentElement.setAttribute('data-butter-lite-ms',String(ms));document.documentElement.setAttribute('data-butter-lite-layout',layout?'on':'off');document.dispatchEvent(new Event('butter-lite-settings'))}"""
BUILD_HISTORY="""(n)=>{const fragment=document.createDocumentFragment();for(let i=0;i<n;i++){const article=document.createElement('article');for(let j=0;j<20;j++){const s=document.createElement('span');s.textContent='Historical text '+i+' '+j;article.append(s)}fragment.append(article)}document.getElementById('history').replaceChildren(fragment);void document.body.offsetHeight}"""
WORKLOAD="""async ({duration,rows})=>{
  const output=document.getElementById('output');
  const start=performance.now();
  let publishes=0,frames=0,ended=false,resolveDone;
  const gaps=[],longTasks=[];
  const observer=new PerformanceObserver(list=>longTasks.push(...list.getEntries().map(e=>e.duration)));
  observer.observe({entryTypes:['longtask']});
  let previous=start;
  const done=new Promise(resolve=>resolveDone=resolve);
  const marker=document.createElement('p');marker.id='completion';
  const build=(progress)=>{
    const fragment=document.createDocumentFragment();
    for(let i=0;i<rows;i++){
      const article=document.createElement('article');
      const heading=document.createElement('strong');heading.textContent='Section '+i+' · '+progress;article.append(heading);
      for(let j=0;j<8;j++){const span=document.createElement('span');span.textContent='Synthetic token '+i+'-'+j+' '+progress;article.append(span)}
      if(i%12===0){const pre=document.createElement('pre');pre.textContent='function example() { return '+progress+'; }';article.append(pre)}
      if(i%20===0){const table=document.createElement('table');const tr=table.insertRow();for(let k=0;k<4;k++)tr.insertCell().textContent='Value '+k;article.append(table)}
      fragment.append(article);
    }
    marker.textContent='Complete: '+progress+'/1000';fragment.append(marker);
    output.replaceChildren(fragment);
    // Model a renderer that needs the current content geometry after publishing.
    void output.offsetHeight;
  };
  const stream={frame:undefined,schedule(){this.frame=requestAnimationFrame(()=>{this.frame=void 0,this.publish()})},publish(){
    publishes++;
    const progress=Math.min(1000,Math.floor((performance.now()-start)/duration*1000));
    build(progress);
    if(progress===1000){ended=true;resolveDone()}else this.schedule();
  }};
  const independent=()=>{const now=performance.now();gaps.push(now-previous);previous=now;frames++;if(!ended)requestAnimationFrame(independent)};
  requestAnimationFrame(independent);stream.schedule();
  let timeout;
  try{await Promise.race([done,new Promise((_,reject)=>{timeout=setTimeout(()=>reject(new Error('Synthetic completion timeout')),20000)})])}
  finally{clearTimeout(timeout)}
  await new Promise(resolve=>requestAnimationFrame(()=>setTimeout(resolve,0)));
  for(const entry of observer.takeRecords())longTasks.push(entry.duration);
  observer.disconnect();
  gaps.sort((a,b)=>a-b);
  return {publishes,frames,longTasks:longTasks.length,blockingMs:longTasks.reduce((s,n)=>s+Math.max(0,n-50),0),
    frameGapP95:gaps[Math.max(0,Math.ceil(gaps.length*.95)-1)]||0,
    elapsedMs:performance.now()-start,complete:marker.textContent==='Complete: 1000/1000',finalRows:output.querySelectorAll('article').length};
}"""
CANCEL="""async()=>{
  let count=0;const o={frame:0,publish(){count++},schedule(){return requestAnimationFrame(()=>{this.frame=void 0,this.publish()})}};
  const first=o.schedule();cancelAnimationFrame(first);
  await new Promise(r=>setTimeout(r,350));
  o.schedule();await new Promise(r=>setTimeout(r,40));
  const delayed=o.schedule();await new Promise(r=>setTimeout(r,40));cancelAnimationFrame(String(delayed));
  await new Promise(r=>setTimeout(r,350));return count;
}"""
RELEASE="""async()=>{
  let count=0;const o={frame:0,publish(){count++},schedule(){return requestAnimationFrame(()=>{this.frame=void 0,this.publish()})}};
  o.schedule();await new Promise(r=>setTimeout(r,40));o.schedule();await new Promise(r=>setTimeout(r,40));
  document.documentElement.setAttribute('data-butter-lite-ms','0');document.dispatchEvent(new Event('butter-lite-settings'));
  await new Promise(r=>setTimeout(r,100));return count;
}"""
DIAGNOSTIC="""async()=>{for(const t of await chrome.tabs.query({})){try{const data=await chrome.tabs.sendMessage(t.id,{type:'butter-lite-status'});if(data?.installed)return data}catch{}}return null}"""
METRICS=("TaskDuration","ScriptDuration","LayoutDuration","RecalcStyleDuration","LayoutCount","RecalcStyleCount")

def make_fixture(dest):
    ext=Path(dest)/"extension";shutil.copytree(ROOT/"extension",ext)
    manifest_path=ext/"manifest.json";manifest=json.loads(manifest_path.read_text())
    for script in manifest["content_scripts"]:script["matches"]=["http://127.0.0.1/*"]
    manifest_path.write_text(json.dumps(manifest))
    with (ext/"settings.js").open("a",encoding="utf-8") as out:
        out.write("\n{ const mark=()=>document.documentElement?.setAttribute('data-test-extension-id',chrome.runtime.id); if(document.documentElement)mark();else document.addEventListener('DOMContentLoaded',mark,{once:true}); }\n")
    return ext

def launch(p,profile,ext=None):
    args=["--disable-background-networking","--no-first-run"]
    if ext:args.extend([f"--disable-extensions-except={ext}",f"--load-extension={ext}"])
    else:args.append("--disable-extensions")
    opts={"headless":True,"channel":"chromium","args":args}
    if os.environ.get("CHROMIUM_PATH"):opts["executable_path"]=os.environ["CHROMIUM_PATH"]
    ctx=p.chromium.launch_persistent_context(profile,**opts)
    blocked=[]
    def route(r):
        url=r.request.url
        if url==URL:r.fulfill(status=200,content_type="text/html",body=HTML)
        elif url==URL+"favicon.ico":r.fulfill(status=204,body="")
        elif url.startswith("chrome-extension://"):r.continue_()
        else:blocked.append(url);r.abort()
    ctx.route("**/*",route)
    page=ctx.pages[0] if ctx.pages else ctx.new_page()
    page.goto(URL)
    page.bring_to_front()
    cdp=ctx.new_cdp_session(page)
    version=cdp.send("Browser.getVersion")["product"]
    if os.environ.get("EXPECTED_CHROME_VERSION"):
        assert version.endswith("/"+os.environ["EXPECTED_CHROME_VERSION"]),version
    if ext:
        page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-ms') === '0'")
        assert page.evaluate(STATUS)["installed"]
    else:assert page.evaluate(STATUS) is None
    return ctx,page,cdp,version,blocked

def smoke(ctx,page):
    extension_id=page.locator("html").get_attribute("data-test-extension-id")
    assert extension_id and len(extension_id)==32,extension_id
    popup=ctx.new_page();popup.goto("chrome-extension://"+extension_id+"/popup.html")
    popup.wait_for_function("!document.getElementById('interval').disabled")
    popup.locator("#interval").select_option("250")
    page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-ms')==='250'")
    popup.wait_for_function("!document.getElementById('layout').disabled")
    popup.locator("#layout").check()
    page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-layout')==='on'")
    assert page.locator("#thread").evaluate("(e)=>getComputedStyle(e).containerType")=="normal"
    page.bring_to_front()
    result=popup.evaluate(DIAGNOSTIC)
    assert result and result["interval"]==250 and result["layout"] is True,result
    assert page.evaluate(CANCEL)==1
    page.evaluate(MODE,{"ms":500,"layout":True})
    assert page.evaluate(RELEASE)==2
    popup.bring_to_front()
    popup.wait_for_function("!document.getElementById('layout').disabled")
    popup.locator("#layout").uncheck()
    popup.wait_for_function("!document.getElementById('interval').disabled")
    popup.locator("#interval").select_option("0")
    page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-ms')==='0' && document.documentElement.getAttribute('data-butter-lite-layout')==='off'")
    assert page.locator("#thread").evaluate("(e)=>getComputedStyle(e).containerType")=="inline-size"
    popup.close();page.bring_to_front()
    return {"popup":True,"storage":True,"diagnostic_bridge":True,"layout_reversible":True,"cancellation":True,"native_release":True}

def snapshot(cdp):return {x["name"]:x["value"] for x in cdp.send("Performance.getMetrics")["metrics"]}

def sample(page,cdp,mode,rate,rows,history):
    page.reload();page.bring_to_front()
    if mode!="uninstalled":
        page.wait_for_function("document.documentElement.hasAttribute('data-butter-lite-ms')")
        settings={"native":(0,False),"smooth":(100,False),"balanced":(250,False),"performance":(500,False),"layout":(0,True),"combined":(250,True)}
        ms,layout=settings[mode];page.evaluate(MODE,{"ms":ms,"layout":layout})
    cdp.send("Emulation.setCPUThrottlingRate",{"rate":rate})
    page.evaluate(BUILD_HISTORY,history)
    cdp.send("Performance.enable");before=snapshot(cdp)
    data=page.evaluate(WORKLOAD,{"duration":1200,"rows":rows})
    after=snapshot(cdp)
    for key in METRICS:
        if key in before and key in after:
            name=key+"Ms" if key.endswith("Duration") else key
            data[name]=round((after[key]-before[key])*(1000 if key.endswith("Duration") else 1),3)
    cdp.send("Performance.disable")
    cdp.send("Emulation.setCPUThrottlingRate",{"rate":1})
    assert data["complete"] and data["finalRows"]==rows,data
    if mode!="uninstalled":
        status=page.evaluate(STATUS);assert status["pending"]==0,status
        if mode in ("smooth","balanced","performance","combined"):
            assert status["matched"]>0 and status["published"]>0,status
        data["diagnostics"]=status
    data.update(mode=mode,cpuThrottle=rate)
    return data

def run():
    parser=argparse.ArgumentParser()
    parser.add_argument("--benchmark",action="store_true")
    parser.add_argument("--output",default="benchmark.json")
    args=parser.parse_args()
    with sync_playwright() as p,tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as fixture,tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as profile,tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as plain_profile:
        ext=make_fixture(fixture)
        ctx,page,cdp,version,blocked=launch(p,profile,ext)
        tests=smoke(ctx,page)
        results=[]
        if args.benchmark:
            plain,plain_page,plain_cdp,_,plain_blocked=launch(p,plain_profile)
            # Separate clean browser profile: not even the Lite hook is installed.
            cases=[(rate,mode) for rate in (1,4,6) for mode in ("uninstalled","native","smooth","balanced","performance","layout","combined")]
            rng=random.Random(6300)
            for _ in range(3):
                rng.shuffle(cases)
                for rate,mode in cases:
                    # Do not benchmark two visible renderers at once.
                    target,session=(plain_page,plain_cdp) if mode=="uninstalled" else (page,cdp)
                    results.append(sample(target,session,mode,rate,120,160))
            assert not plain_blocked,plain_blocked
            plain.close()
        else:
            for mode in ("native","balanced","combined"):
                results.append(sample(page,cdp,mode,1,25,10))
            native,balanced,_=results
            assert native["publishes"]>balanced["publishes"]>=2,(native,balanced)
            assert balanced["frames"]>balanced["publishes"],balanced
        assert not blocked,blocked
        ctx.close()
    keys=("publishes","frames","longTasks","blockingMs","frameGapP95","elapsedMs","TaskDurationMs","ScriptDurationMs","LayoutDurationMs","RecalcStyleDurationMs","LayoutCount","RecalcStyleCount")
    summary={}
    for rate in sorted({x["cpuThrottle"] for x in results}):
        summary[str(rate)]={}
        for mode in sorted({x["mode"] for x in results if x["cpuThrottle"]==rate}):
            group=[x for x in results if x["cpuThrottle"]==rate and x["mode"]==mode]
            summary[str(rate)][mode]={k:round(statistics.median(x[k] for x in group),3) for k in keys if all(k in x for x in group)}
    report={"synthetic":True,"browser":version,"channel":os.environ.get("BROWSER_LABEL","bundled-chromium"),"tests":tests,"runs":results,"medians":summary}
    print(json.dumps({k:v for k,v in report.items() if k!="runs"},indent=2))
    Path(args.output).write_text(json.dumps(report,indent=2)+"\n")

if __name__=="__main__":run()
