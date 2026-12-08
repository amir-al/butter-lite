"""Synthetic Chromium integration / benchmark. Never logs into or contacts ChatGPT."""
import argparse, json, os, statistics, tempfile, shutil
from pathlib import Path
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
URL = 'http://127.0.0.1:8765/'
HTML = '<html><body><main id="output"></main></body></html>'
WORKLOAD = '''async (ms) => {
  document.documentElement.setAttribute('data-butter-lite-ms', String(ms));
  const output = document.getElementById('output'); output.replaceChildren();
  const duration = 1250;
  const start = performance.now();
  let frames = 0, publishes = 0;
  const longTasks = [];
  const observer = new PerformanceObserver(list => longTasks.push(...list.getEntries().map(e => e.duration)));
  observer.observe({entryTypes:['longtask']});
  const obj = {frame: undefined, schedule(){this.frame=requestAnimationFrame(()=>{this.frame=void 0,this.publish()})},
    publish(){publishes++; const fragment=document.createDocumentFragment(); for(let i=0;i<180;i++){const p=document.createElement('p');p.textContent='Synthetic line '+i+' '+publishes;fragment.append(p)} output.replaceChildren(fragment); void output.offsetHeight; if(performance.now()-start<duration)this.schedule();}};
  const nativeFrame = () => { frames++; if(performance.now()-start<duration) requestAnimationFrame(nativeFrame); };
  requestAnimationFrame(nativeFrame); obj.schedule();
  await new Promise(resolve=>setTimeout(resolve,duration+1100)); observer.disconnect();
  return {publishes,frames,longTasks:longTasks.length,blockingMs:longTasks.reduce((s,n)=>s+Math.max(0,n-50),0)};
}'''

def run():
    parser=argparse.ArgumentParser(); parser.add_argument('--benchmark',action='store_true'); parser.add_argument('--output',default='benchmark.json'); args=parser.parse_args()
    with sync_playwright() as p, tempfile.TemporaryDirectory() as profile, tempfile.TemporaryDirectory() as fixture:
        # Only the test copy may run on loopback. The distributed extension remains ChatGPT-only.
        ext=str(Path(fixture)/'extension'); shutil.copytree(ROOT/'extension',ext)
        manifest_path=Path(ext)/'manifest.json'
        manifest=json.loads(manifest_path.read_text())
        for script in manifest['content_scripts']: script['matches']=['http://127.0.0.1/*']
        manifest_path.write_text(json.dumps(manifest))
        opts={'headless':True,'args':[f'--disable-extensions-except={ext}',f'--load-extension={ext}','--no-sandbox','--disable-background-networking']}
        if os.environ.get('CHROMIUM_PATH'): opts['executable_path']=os.environ['CHROMIUM_PATH']
        else: opts['channel']='chromium'
        context=p.chromium.launch_persistent_context(profile,**opts)
        seen=[]
        def route(r):
            seen.append(r.request.url)
            if r.request.url==URL: r.fulfill(status=200,content_type='text/html',body=HTML)
            else: r.abort()
        context.route('**/*',route)
        page=context.new_page(); page.goto(URL)
        page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-ms') === '0'")
        status=page.evaluate('''() => {let status;document.addEventListener('butter-lite-status-response',e=>status=JSON.parse(e.detail),{once:true});document.dispatchEvent(new Event('butter-lite-status-request'));return status}''')
        assert status and status['installed'] and status['interval']==0,status
        cancel=page.evaluate('''async () => {document.documentElement.setAttribute('data-butter-lite-ms','250');let count=0;const o={frame:0,publish(){count++},schedule(){return requestAnimationFrame(()=>{this.frame=void 0,this.publish()})}};let id=o.schedule();cancelAnimationFrame(id);await new Promise(r=>setTimeout(r,350));o.schedule();await new Promise(r=>setTimeout(r,40));id=o.schedule();await new Promise(r=>setTimeout(r,40));cancelAnimationFrame(id);await new Promise(r=>setTimeout(r,350));return count}''')
        assert cancel==1,cancel
        results=[]
        for ms in ([0,100,250,500]*3 if args.benchmark else [0,250]):
            page.reload(); page.wait_for_function("document.documentElement.getAttribute('data-butter-lite-ms') === '0'")
            data=page.evaluate(WORKLOAD,ms); data['interval']=ms;results.append(data)
        baseline=next(x for x in results if x['interval']==0); throttled=next(x for x in results if x['interval']==250)
        assert baseline['publishes']>throttled['publishes']>=3,(baseline,throttled)
        assert throttled['frames']>throttled['publishes'],throttled
        assert all(u==URL or u==URL+'favicon.ico' for u in seen),seen
        context.close()
    summary={str(ms):{k:statistics.median(x[k] for x in results if x['interval']==ms) for k in ('publishes','frames','longTasks','blockingMs')} for ms in sorted({x['interval'] for x in results})}
    report={'synthetic':True,'runs':results,'medians':summary}
    print(json.dumps(report,indent=2)); Path(args.output).write_text(json.dumps(report,indent=2)+'\n')

if __name__=='__main__': run()
