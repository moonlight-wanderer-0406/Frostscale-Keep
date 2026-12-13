"""Compare v1 and v2 at the same time, camera matrices and 960 x 540 output.
Example: python scripts/compare_versions.py --baseline ../frostscale-keep/dist/index.html
Run from V2 root. Dependencies: Python 3.10+, Pillow and Playwright; Chrome, Edge or
Playwright Chromium. The --software option enables only headless SwiftShader.
All output is new and isolated. Original HTML is opened via file:// and never changed.
Camera-matched frames alter only the live page's public camera for one capture.
Comparisons are not pixel-identical replays (snow and materials can differ).
The tour test covers start, movement and cancellation only, not all route frames.
"""
from pathlib import Path
from PIL import Image,ImageStat
from playwright.sync_api import sync_playwright
import argparse,sys,os,time,json,hashlib,math,base64,io

ap=argparse.ArgumentParser(description=__doc__)
ap.add_argument('--baseline',type=Path,required=True,help='V1 standalone index.html')
ap.add_argument('--candidate',type=Path,default=Path('dist/index.html'))
ap.add_argument('--output',type=Path,default=Path('review')/time.strftime('comparison-%Y%m%d-%H%M%S'))
ap.add_argument('--browser',type=Path,help='Chrome/Edge/Chromium executable')
ap.add_argument('--software',action='store_true')
a=ap.parse_args()
root=a.output.resolve()
if a.baseline.resolve()==a.candidate.resolve():ap.error('Choose different HTML files')
for inp in (a.baseline,a.candidate):
    if not inp.is_file() or inp.suffix.lower() not in ('.htm','.html'):ap.error('Standalone HTML not found: '+str(inp))
opts=dict(headless=True)
if a.browser:opts['executable_path']=str(a.browser.resolve())
elif os.name=='nt':
    for base in ('LOCALAPPDATA','ProgramFiles','ProgramFiles(x86)'):
        for name in ('Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'):
            found=Path(os.environ.get(base,''))/name
            if found.is_file():opts['executable_path']=str(found);break
        if 'executable_path' in opts:break
if a.software:
    opts['args']=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
root.mkdir(exist_ok=False,parents=True)
for which in ('v1','v2'):
    v1=which=='v1';out=root/which
    out.mkdir()
    entry=(a.baseline if v1 else a.candidate).resolve()
    def digest():return hashlib.sha256(entry.read_bytes()).hexdigest()
    sha=digest()
    reference={} if v1 else json.loads((root/'v1'/'result.json').read_text())['shots']
    report=dict(sha=sha,version=which,source=entry.name+' (file://)',viewport=[960,540],network=[],other_files=[],failures=[],errors=[],shots={},checks={},labels=[])
    def flush():
        (out/'result.json').write_text(json.dumps(report,indent=2,ensure_ascii=False))
    def watch(req):
        if req.url==entry.as_uri() or req.url.startswith(('blob:','data:')):return
        report['other_files' if req.url.startswith('file:') else 'network'].append(req.url[:200])
    def state():
        return p.evaluate("window.frostscale.state()")
    def tick():p.evaluate("()=>new Promise(r=>requestAnimationFrame(()=>r(true)))")
    def capture(tag,matched=None):
        js="""async desired=>{
        let f=window.frostscale, c=f.camera, t=f.controls;
        if(desired){c.position.fromArray(desired.position);t.target.fromArray(desired.target);c.fov=desired.fov;
        c.near=desired.projection[14]/(desired.projection[10]-1);c.far=desired.projection[14]/(desired.projection[10]+1);
        c.updateProjectionMatrix();t.update()}
        f.setPaused(true);f.setTime(2.25);
        await new Promise(r=>requestAnimationFrame(r));
        return {...f.state(),fov:c.fov,view:Array.from(c.matrixWorld.elements),projection:Array.from(c.projectionMatrix.elements),png:f.renderer.domElement.toDataURL('image/png')}
        }"""
        now=p.evaluate(js,matched)
        src=base64.b64decode(now.pop('png').split(',')[1])
        im=Image.open(io.BytesIO(src)).convert('L')
        w,h=im.size; stats=ImageStat.Stat(im.crop((int(w*.1),int(h*.1),int(w*.9),int(h*.9))))
        now.update(resolution=[w,h],central_mean=stats.mean[0],central_stdev=stats.stddev[0])
        if stats.stddev[0]<2:
            raise RuntimeError('Blank canvas '+tag)
        (out/(tag+'.png')).write_bytes(src)
        print(tag,now['resolution'],now['triangles'],now['calls'],round(now['central_stdev'],2),flush=True)
        report['shots'][tag]=now
        flush()
        return now
    def delta(a,b):
        return max(abs(m-n) for k in ('view','projection') for m,n in zip(a[k],b[k]))
    def status(name,value):
        report['checks'][name]=value;flush()
        print('control',name,value,flush=True)
    with sync_playwright() as pw:
        browser=pw.chromium.launch(**opts)
        ctx=browser.new_context(viewport=dict(width=960,height=540),device_scale_factor=1,offline=True,service_workers='block',reduced_motion='reduce')
        ctx.on('request',watch)
        p=ctx.new_page()
        p.on('websocket',lambda x:report['network'].append(x.url[:150]))
        p.on('pageerror',lambda x:report['errors'].append(str(x)[:600]))
        p.on('requestfailed',lambda r:report['failures'].append(r.url[:140]))
        p.on('console',lambda m:report['errors'].append(m.text[:600]) if m.type=='error' else None)
        p.add_init_script("document.addEventListener('webglcontextlost',()=>console.error('WebGL context lost'),true)")
        try:
            start=time.perf_counter()
            p.goto(entry.as_uri(),wait_until='domcontentloaded',timeout=120000)
            p.wait_for_function("document.documentElement.dataset.ready==='true' && window.frostscale?.state",timeout=120000)
            report['tt_ready_s']=time.perf_counter()-start
            report['browser']=browser.version
            report['gl']=p.evaluate("""()=>{const g=window.frostscale.renderer.getContext();return [g.getParameter(g.VERSION),g.getParameter(g.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL || g.RENDERER),g.drawingBufferWidth,g.drawingBufferHeight]}""")
            report['labels']=p.locator('[data-preset]').all_inner_texts()
            print(report['tt_ready_s'],report['gl'],report['sha'],report['labels'],flush=True);flush()
            assert len(report['labels']) >= (4 if v1 else 5)
            home=state()['position']
            if state()['quality']!='high':
                p.locator('#fsk-quality').click(timeout=25000)
            report['quality']=state()['quality']
            report['ui_review']=p.evaluate("""()=>{let controls=[...document.querySelectorAll('#fsk button')].filter(b=>b.offsetWidth&&b.offsetHeight);
                return controls.map(b=>{let r=b.getBoundingClientRect();return {label:b.textContent.trim().slice(0,32),bounds:[r.left,r.top,r.width,r.height],fits:r.left>=-1&&r.right<=innerWidth+1&&r.top>=-1&&r.bottom<=innerHeight+1,clickable:b.contains(document.elementFromPoint(r.left+r.width*.5,r.top+r.height*.5))}})}""")
            flush()
            for i in ([0,1,2,3] if v1 else [0,4,2,1,3]):
                if i!=0:
                    index=p.locator('[data-preset="'+str(i)+'"]')
                    box=index.bounding_box()
                    p.mouse.click(box['x']+.5*box['width'],box['y']+.5*box['height'])
                snap=capture('view-'+str(i))
                assert snap['preset']==i
                if not v1 and i!=4:
                    base=reference['view-'+str(i)]
                    native=delta(snap,base)
                    actual=snap if native<1e-5 else capture('matched-'+str(i),base)
                    status('fixed-'+str(i),{'native_delta':native,'matched_delta':delta(actual,base),'equal_size':actual['resolution']==base['resolution']})
            if not v1:
                p.keyboard.press('r');tick();status('reset_1',math.dist(home,state()['position']))
                p.screenshot(path=str(out/'home-ui.png'),timeout=80000)
                p.mouse.move(420,234);p.mouse.down();p.mouse.move(526,280,steps=2);p.mouse.up();tick()
                last=state()['position'];status('drag',math.dist(last,home))
                p.mouse.wheel(0,-186);tick();tick();status('wheel',math.dist(state()['position'],last))
                p.keyboard.press('x');status('mode',state()['mode'])
                last=state()['position'];p.keyboard.press('w');tick();status('W',math.dist(last,state()['position']))
                p.keyboard.press('5');tick();status('digit5',state()['preset'])
                p.keyboard.press('r');tick();status('reset_2',math.dist(home,state()['position']))
                p.keyboard.press('Space');tick()
                before=state();tick();tick();after=state()
                status('clock_advance',after.get('time',0)-before.get('time',0))
                def guide_state():
                    return p.evaluate("""()=>{const f=window.frostscale;return {...f.guide.state(),pos:f.camera.position.toArray(),enabled:f.controls.enabled,fov:f.camera.fov,focus:document.activeElement?.id||document.activeElement?.tagName,pressed:document.querySelector('#fsk-guide').getAttribute('aria-pressed')}}""")
                guide=p.locator('#fsk-guide')
                assert guide.is_visible()
                box=guide.bounding_box()
                p.mouse.click(box['x']+box['width']/2,box['y']+box['height']/2)
                first=guide_state();status('guide_click',first)
                p.wait_for_function('t=>window.frostscale.guide.state().t>t+.025',arg=first['t'],timeout=30000)
                second=guide_state();status('guide_moved',second)
                p.keyboard.press('r');tick();status('guide_after_R',guide_state())
                p.keyboard.press('t');status('guide_T_start',guide_state())
                p.keyboard.press('t');tick();status('guide_T_stop',guide_state())
                p.keyboard.press('r');tick();status('guide_reset_home',math.dist(home,state()['position']))
                status('lost',p.evaluate("window.frostscale.renderer.getContext().isContextLost()"))
                d=report['checks']
                assert d['mode']=='flight' and d['digit5']==4
                assert max(d['reset_1'],d['reset_2'])<.01 and min(d['drag'],d['W'],d['wheel'])>.001
                assert d['guide_click']['state']=='running' and d['guide_click']['pressed']=='true' and not d['guide_click']['enabled']
                assert second['t']>first['t'] and math.dist(second['pos'],first['pos'])>.01
                assert d['guide_after_R']['state']=='cancelled' and d['guide_after_R']['enabled'] and d['guide_after_R']['focus']!='fsk-guide'
                assert math.dist(home,d['guide_after_R']['pos'])<.01 and d['guide_reset_home']<.01
                assert d['guide_T_start']['state']=='running' and d['guide_T_stop']['state']=='cancelled' and d['guide_T_stop']['enabled']
                assert not d['lost'] and d['clock_advance']>0
                assert all(d['fixed-'+str(i)]['matched_delta']<1e-5 and d['fixed-'+str(i)]['equal_size'] for i in range(4))
            assert not any(report[k] for k in ('network','other_files','failures','errors'))
            assert digest()==sha, 'Entry changed. Do not report this as the new version.'
            report['ok']=True
        except Exception as e:
            report['exception']=repr(e)
            raise
        finally:
            report['latest_sha']=digest();flush()
            browser.close()
    
