"""Offline one-click guide smoke; browser and frame rate are not hardware benchmarks."""
import argparse,json,math,time
from pathlib import Path
from playwright.sync_api import sync_playwright
parser=argparse.ArgumentParser();parser.add_argument('--browser');parser.add_argument('--software',action='store_true');parser.add_argument('--quick',action='store_true');a=parser.parse_args()
root=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    opts={'headless':True}
    if a.browser:opts['executable_path']=a.browser
    if a.software:opts['args']=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
    b=pw.chromium.launch(**opts)
    c=b.new_context(viewport={'width':640,'height':400},device_scale_factor=1,offline=True)
    p=c.new_page();errs=[];rem=[]
    p.on('pageerror',lambda exc:errs.append(str(exc)))
    p.on('console',lambda m:errs.append(m.text) if m.type=='error' else None)
    p.on('request',lambda r:rem.append(r.url) if r.url.startswith(('https:','http:','ws:','wss:')) else None)
    p.goto((root/'dist/index.html').as_uri(),wait_until='domcontentloaded',timeout=90000)
    p.wait_for_function("document.documentElement.dataset.ready==='true' && window.frostscale?.guide",timeout=90000)
    p.locator('#fsk-guide').click(timeout=30000)
    p.wait_for_function("window.frostscale.guide.state().state==='running' && window.frostscale.guide.state().t>.04",timeout=35000)
    start=p.evaluate("window.frostscale.camera.position.toArray()")
    if a.quick:
        p.keyboard.press('r')
        p.wait_for_function("window.frostscale.guide.state().state==='cancelled' && window.frostscale.state().preset===0",timeout=20000)
        outcome='R cancels and restores the overview'
    else:
        p.wait_for_function("window.frostscale.guide.state().state==='completed' && window.frostscale.guide.state().t===1",timeout=60000)
        end=p.evaluate("window.frostscale.camera.position.toArray()")
        assert math.dist(end,[11.8,9.82,-6.8])<.003,end
        assert math.dist(start,end)>16
        outcome='full route completes at the authored east viewing position'
    assert not errs and not rem,(errs,rem)
    data={'passed':True,'outcome':outcome,'browser':b.version,'viewport':[640,400],'errors':errs,'remote':rem}
    b.close()
if not a.quick:(root/'review/tour-browser.json').write_text(json.dumps(data,indent=2),encoding='utf-8')
print(json.dumps(data))
