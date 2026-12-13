"""Frostscale Keep offline verification. Run in scene root: python scripts/verify.py
Needs Python Playwright, Pillow, local Chrome/Edge or Playwright Chromium, and Blender.
Outputs review/verification/. Does not save over .blend, GLB or the HTML.

Mandatory visual checks (NOT asserted by this script):
  1. Inspect bridge/gate below, at deck level and from the side. Look for gaps.
  2. From the rear inspect four planted feet, two attached wings, tail, jaw and eye.
  3. Orbit 360 degrees. Check that dragon, castle and gorge are actual volumes.
  4. Inspect close and distant shadows, horizon seams and water contacts in motion.
  5. Review screenshots for stale frame, clipped controls or overexposure.
  6. Repeat on target GPU and actual touchscreen before making performance claims.
Timings are observed startup and short static requestAnimationFrame samples,
not a GPU timer or a tour benchmark. A matching triangle count is not visual parity.
"""
import argparse, hashlib, io, json, math, os, shutil, statistics, subprocess, sys, tempfile
from pathlib import Path
from urllib.parse import urlsplit

def save(p, data):
    p.write_text(json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False), encoding='utf-8')

def check(ok, reason):
    if not ok:
        raise RuntimeError(reason)

def digest(p):
    with p.open('rb') as f:
        h = hashlib.sha256()
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
        return h.hexdigest()

def blender_check(args):
    import bpy
    blend, glb, report = map(Path, args)
    details = {'blender':bpy.app.version_string}
    def inspect():
        meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH']
        missing = [im.name for im in bpy.data.images if im.source == 'FILE' and im.users
                   and not im.packed_file and not Path(bpy.path.abspath(im.filepath)).is_file()]
        loose = [im.name for im in bpy.data.images if im.users and im.source == 'FILE' and not im.packed_file]
        tri = sum(sum(len(p.vertices)-2 for p in o.data.polygons) for o in meshes)
        check(tri > 0 and len(meshes)>0, 'No mesh geometry in stage')
        check(all(math.isfinite(c) for o in meshes for row in o.matrix_world for c in row),
              'Nonfinite transforms')
        check(all(math.isfinite(c) for o in {o.data for o in meshes} for v in o.vertices for c in v.co),
              'Nonfinite vertex coordinates')
        check(not missing, 'Missing images: '+str(missing))
        return dict(objects=len(meshes), raw_mesh_triangles=tri, materials=len(bpy.data.materials),
                    loose_images=loose, linked_libraries=[lib.name for lib in bpy.data.libraries],
                    packed_images=sum(1 for im in bpy.data.images if im.packed_file),
                    collections=[c.name for c in bpy.data.collections][:100])
    def read_glb(p):
        bpy.ops.wm.read_factory_settings(use_empty=True)
        check('FINISHED' in bpy.ops.import_scene.gltf(filepath=str(p)), 'GLB could not be imported')
        return inspect()
    bpy.ops.wm.open_mainfile(filepath=str(blend), load_ui=False, use_scripts=False)
    details['source'] = inspect()
    with tempfile.TemporaryDirectory(dir=str(report.parent)) as temp:
        test = Path(temp)/'roundtrip.glb'
        check('FINISHED' in bpy.ops.export_scene.gltf(filepath=str(test), export_format='GLB',
                                                         export_cameras=False, export_lights=False), 'Export failed')
        details['reexport'] = read_glb(test)
    details['delivered'] = read_glb(glb)
    details['same_imported_triangles'] = details['reexport']['raw_mesh_triangles']==details['delivered']['raw_mesh_triangles']
    details['attention'] = []
    if not details['same_imported_triangles']:
        details['attention'].append('Check export selection, LOD or merged mesh differences.')
    if details['source']['loose_images'] or details['source']['linked_libraries']:
        details['attention'].append('Source uses external data. Verify portability separately.')
    save(report, details)

def browser_check(a, entry, out, data):
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageStat
    from time import perf_counter
    data.update(errors=[], external=[], other_files=[], failures=[], frames=[], presets=[], captures={})
    def check_frame(p, tag):
        screenshot=p.screenshot(path=str(out/(tag+'.png')), timeout=80000)
        image=Image.open(io.BytesIO(screenshot)).convert('L')
        w,h=image.size
        contrast=ImageStat.Stat(image.crop((w//6,h//5,w*5//6,h*4//5))).stddev[0]
        data['captures'][tag]={'central_luma_sd':round(contrast,2)}
        check(contrast>1.5, 'Blank or very low contrast render: '+tag)
    def state(p):
        return p.evaluate('window.frostscale.state()')
    def moved(pre,post):
        return max(math.dist(pre[k],post[k]) for k in ('position','target'))>0.001
    def settle(p,n=3):
        p.wait_for_function('v=>window.frostscale.state().frames>=v',arg=state(p)['frames']+n,timeout=60000)
    def known_requests(req):
        url=req.url
        if urlsplit(url).scheme in ('https','http','ws','wss','ftp'):
            data['external'].append(url.split('?')[0][:250])
        elif urlsplit(url).scheme=='file' and req.resource_type!='document':
            data['other_files'].append(url.split('/')[-1][:160])
    with sync_playwright() as pw:
        launch={'headless':True}
        if a.browser:
            launch['executable_path']=str(Path(a.browser).resolve())
        elif a.channel:
            launch['channel']=a.channel
        elif os.name=='nt':
            for base in ['PROGRAMFILES','PROGRAMFILES(X86)','LOCALAPPDATA']:
                for tail in ('Google/Chrome/Application/chrome.exe','Microsoft/Edge/Application/msedge.exe'):
                    candidate=Path(os.getenv(base,''))/tail
                    if candidate.is_file():
                        launch['executable_path']=str(candidate)
                        break
                if 'executable_path' in launch: break
        if a.software:
            launch['args']=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
        b=pw.chromium.launch(**launch)
        context=b.new_context(viewport={'width':a.width,'height':a.height}, device_scale_factor=1,
                              offline=True, service_workers='block')
        data.update(browser=b.version,viewport=[a.width,a.height],entry='dist/index.html (file://)',offline=True)
        context.on('request', known_requests)
        context.on('requestfailed',lambda req:data['failures'].append([req.url[:180],req.failure]))
        p=context.new_page()
        p.on('websocket',lambda ws:data['external'].append(ws.url.split('?')[0][:250]))
        p.on('pageerror',lambda error:data['errors'].append(str(error)[:600]))
        p.on('crash',lambda *_:data['errors'].append('Chromium page crash'))
        p.on('console',lambda msg:data['errors'].append(msg.text[:600]) if msg.type=='error' else None)
        p.add_init_script("document.addEventListener('webglcontextlost',()=>console.error('WebGL context lost'),true)")
        t0=perf_counter()
        p.goto(entry.as_uri(), wait_until='domcontentloaded', timeout=120000)
        p.wait_for_function("document.documentElement.dataset.ready==='true' && window.frostscale?.state",timeout=120000)
        data['time_to_ready_observed_s']=round(perf_counter()-t0,3)
        settle(p)
        data['graphics']=p.evaluate("""() => {const f=window.frostscale,gl=f.renderer.getContext(),
        ext=gl.getExtension('WEBGL_debug_renderer_info');return {renderer:ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER),
        gl_version:gl.getParameter(gl.VERSION),lost:gl.isContextLost(),width:gl.drawingBufferWidth,height:gl.drawingBufferHeight,
        calls:f.renderer.info.render.calls,triangles:f.renderer.info.render.triangles,loaded:!!f.model}}""")
        g=data['graphics']
        check(g['loaded'] and not g['lost'] and g['width'] and g['height'] and g['triangles']>0,'Inactive WebGL or empty frame')
        data['home']=home=state(p)
        check_frame(p,'home')
        for i in range(4):
            button=p.locator('[data-preset="'+str(i)+'"]').first
            label=button.inner_text()
            button.click(timeout=10000)
            settle(p)
            s=state(p)
            check(s['preset']==i,'Wrong preset: '+str(i))
            check(all(moved(s,v['state']) for v in data['presets']), 'Duplicate camera')
            data['presets'].append({'index':i,'label':label,'state':s})
            check_frame(p,'view-'+str(i))
        p.keyboard.press('r')
        settle(p,6)
        check(not moved(home,state(p)), 'Home reset failed')
        pre=state(p)
        x,y=a.width//2,a.height//2
        p.mouse.move(x,y);p.mouse.down()
        p.mouse.move(x+int(a.width*.16),y+int(a.height*.07),steps=9)
        p.mouse.up();settle(p,6)
        data['after_drag']=post=state(p)
        check(moved(pre, post), 'Drag did not change camera')
        p.mouse.wheel(0,-200);settle(p,6)
        data['after_wheel']=zoom=state(p)
        check(abs(math.dist(zoom['position'],zoom['target'])-math.dist(post['position'],post['target']))>0.001,
              'Wheel did not change orbit distance')
        p.keyboard.press('r');settle(p)
        p.keyboard.press('x');settle(p)
        pre=state(p)
        check(pre['mode']=='flight','Flight not entered')
        p.keyboard.down('w');p.wait_for_timeout(400);settle(p,3);p.keyboard.up('w');settle(p)
        data['after_w']=post=state(p)
        check(moved(pre,post), 'W did not move camera')
        p.keyboard.press('r');settle(p,6)
        check(not moved(home,state(p)),'Second reset failed')
        p.keyboard.press('h');settle(p,2);check_frame(p,'clean-home')
        p.keyboard.press('h');settle(p,2)
        for i in (0,2):
            p.keyboard.press(str(i+1));settle(p,4)
            check(state(p)['preset']==i,'Keyboard camera preset failed')
            sample=p.evaluate("""ms=>new Promise(resolve=>{
                let start=performance.now(),a=[],f=window.frostscale.state().frames,last=null;const timer=setTimeout(()=>resolve({intervals:[],frames:0}),ms+15000);
                function update(t){if(last!==null)a.push(t-last);last=t;
                if(performance.now()-start<ms)requestAnimationFrame(update);
                else {clearTimeout(timer);resolve({intervals:a,frames:window.frostscale.state().frames-f});}}
                requestAnimationFrame(update)})""",a.sample_ms)
            v=sorted(sample['intervals'])
            check(len(v)>1 and sample['frames']>1,'Too few frames for sample')
            data['frames'].append(dict(preset=i,samples=len(v),rendered_frames=sample['frames'],
                                   median_ms=round(statistics.median(v),2),p95_ms=round(v[math.ceil(.95*len(v))-1],2),
                                   mean_raf_fps=round(len(v)*1000/sum(v),2)))
        p.wait_for_timeout(250)
        for k in ('external','other_files','errors','failures'):
            check(not data[k], k+': '+str(data[k])[:500])
        context.close();b.close()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root',type=Path,default=Path.cwd())
    parser.add_argument('--browser', help='Explicit Chromium executable')
    parser.add_argument('--channel',help='Playwright browser channel')
    parser.add_argument('--software',action='store_true',help='Request SwiftShader (smoke test, not device speed)')
    parser.add_argument('--blender',default=shutil.which('blender') or 'C:/Program Files/Blender Foundation/Blender 5.2/blender.exe')
    parser.add_argument('--only',choices=['browser','blender','both'],default='both')
    parser.add_argument('--width',type=int,default=1280)
    parser.add_argument('--height',type=int,default=720)
    parser.add_argument('--sample-ms',type=int,default=3800)
    a=parser.parse_args()
    root=a.root.resolve()
    out=root/'review'/'verification'
    out.mkdir(parents=True,exist_ok=True)
    blend,glb,entry=(root/name for name in ('art/Frostscale.blend','art/frostscale.glb','dist/index.html'))
    status={}
    if a.only!='browser':
        try:
            check(blend.is_file() and glb.is_file(), 'Missing art/Frostscale.blend or art/frostscale.glb')
            report=out/'blender.json'
            cmd=[a.blender,'--background','--factory-startup','--disable-autoexec','--python-exit-code','1',
                '--python',str(Path(__file__).resolve()),'--','blender',str(blend),str(glb),str(report)]
            with (out/'blender.log').open('wb') as log:
                subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=900)
            snapshot=json.loads(report.read_text(encoding='utf-8'))
            status['blender']={'result':'review' if snapshot['attention'] else 'ok','attention':snapshot['attention'],
                               'sha256':{p.name:digest(p) for p in (blend,glb)}}
        except Exception as e:
            status['blender']={'result':'failed','cause':str(e)[:400],'log':'blender.log'}
    if a.only!='blender':
        data={}
        try:
            check(entry.is_file(), 'Missing dist/index.html')
            data['html_sha256']=digest(entry)
            browser_check(a,entry,out,data)
            status['browser']={'result':'ok','renderer':data['graphics']['renderer']}
        except Exception as e:
            status['browser']={'result':'failed','cause':str(e)[:1000]}
        data['status']=status['browser']
        save(out/'browser.json',data)
    save(out/'status.json',status)
    print(json.dumps(status,indent=2,ensure_ascii=False))
    if any(x['result']=='failed' for x in status.values()): raise SystemExit(1)
    if any(x['result']=='review' for x in status.values()): raise SystemExit(2)

if __name__=='__main__':
    if '--' in sys.argv and sys.argv[sys.argv.index('--')+1:][:1]==['blender']:
        blender_check(sys.argv[sys.argv.index('--')+2:])
    else:
        main()

