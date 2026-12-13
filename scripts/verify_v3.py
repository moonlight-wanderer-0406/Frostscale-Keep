"""Read-only castle verification. Does not change the original scene.
Usage (from scene root):
  python scripts/verify_v3.py --output ../check --baseline ../previous --full-tour
Dependencies: Python 3.10+, Pillow, Playwright, Blender and Chromium.
  --browser PATH selects an installed Chromium executable.
  --blender PATH selects an installed Blender executable.
  --software requests software rendering under Chromium (not a GPU benchmark).
  --sha SHA256 rejects a changed index; --baseline adds exact-mesh regression checks.
  --full-tour waits for completion as well as testing interruption.
An old-mesh fingerprint tests exact reuse, not geometry edited, joined or remeshed.
Numbers of triangles/calls reflect rendered views, not the whole asset.
"""
from pathlib import Path
import argparse,sys,os,hashlib,json,base64,io,math,struct,subprocess,time,re

def sha(data): return hashlib.sha256(data).hexdigest()
def filehash(p):
    h=hashlib.sha256()
    with p.open('rb') as f:
        while block:=f.read(2097152):h.update(block)
    return h.hexdigest()
def dump(p,o): p.write_text(json.dumps(o,ensure_ascii=False,indent=2),encoding='utf-8')
def obsolete(s):
    s=re.sub(r'[\s_\-.]+','',s.casefold())
    return bool(re.search(r'silverdragon|silverguardian|guardianfullsilhouette|^dragon(body|eyes|front[lr]|rear[lr]|head|scales|wing[lr])(?:\d+)?$|^guardian(wing|hide)',s))
def flagged(data):
    return {k:[n for n in v if obsolete(n)] for k,v in data.items() if any(obsolete(n) for n in v)}
def blend_inspect():
    import bpy,array
    paths=sys.argv[sys.argv.index('--')+1:]
    def read(p,base):
        bpy.ops.wm.open_mainfile(filepath=str(p),load_ui=False,use_scripts=False)
        objs=bpy.data.objects
        model=objs.get('SilverDragon') if base else None
        if base and not model: raise ValueError('Baseline does not contain expected root')
        names={k:[x.name for x in getattr(bpy.data,k)] for k in ('collections','objects','meshes','materials','images','actions','armatures','shape_keys','texts','scenes','node_groups','cameras','curves')}
        names['master_collections']=[s.collection.name for s in bpy.data.scenes]
        def digest(m):
            coords=array.array('f',[0])*(len(m.vertices)*3)
            m.vertices.foreach_get('co',coords)
            return sha(coords)
        meshes=[o.data for o in model.children_recursive if o.type=='MESH'] if base else list(bpy.data.meshes)
        signatures={m.name:digest(m) for m in meshes if len(m.vertices)}
        evidence=dict(counts={k:len(v) for k,v in names.items()},collections=names['collections'],objects=names['objects'],flagged=flagged(names),external_libraries=[x.name for x in bpy.data.libraries],hidden_objects=[x.name for x in objs if x.hide_viewport or x.hide_render or x.hide_get()],orphan_meshes=[x.name for x in meshes if not x.users])
        def web_pos(v):return [v.x,v.z,-v.y]
        from mathutils import Vector
        evidence['cameras']=[dict(name=obj.name,position=web_pos(obj.matrix_world.translation),direction=web_pos(obj.matrix_world.to_quaternion()@Vector((0,0,-1))),fov=math.degrees(obj.data.angle_y)) for obj in sorted(objs,key=lambda o:o.name) if obj.type=='CAMERA']
        return signatures,evidence
    old=read(paths[0],True)[0] if paths[0]!='-' else {}
    new,r=read(paths[1],False)
    r['old_meshes_tested']=len(old)
    r['exact_matches']=[n for n,h in new.items() if h in old.values()]
    r['ok']=not(r['exact_matches'] or any(k!='images' for k in r['flagged']) or r['external_libraries'])
    dump(Path(paths[2]),r)

def glb_read(p,base=False):
    raw=p.read_bytes()
    if struct.unpack_from('<4sII',raw)!=(b'glTF',2,len(raw)): raise ValueError('Bad GLB header')
    size,typ=struct.unpack_from('<I4s',raw,12)
    assert typ==b'JSON'
    j=json.loads(raw[20:20+size])
    assert raw[24+size:28+size]==b'BIN\0'
    start=28+size; buf=memoryview(raw)[start:]
    def get_pos(acc_num):
        a=j['accessors'][acc_num];v=j['bufferViews'][a['bufferView']]
        assert a['type']=='VEC3' and a['componentType']==5126 and 'sparse' not in a
        offset=v.get('byteOffset',0)+a.get('byteOffset',0)
        length=a['count']; stride=v.get('byteStride',12)
        assert offset+(length-1)*stride+12<=len(buf)
        if stride==12:return buf[offset:offset+12*length]
        return b''.join(buf[i:i+12] for i in range(offset,offset+stride*length,stride))
    def key(m):
        return sha(''.join(sorted(sha(get_pos(a['attributes']['POSITION'])) for a in m['primitives'])).encode())
    if base:
        root=next(n for n in j['nodes'] if n.get('name')=='SilverDragon')
        def descend(n):
            if 'mesh' in n:yield n['mesh']
            for i in n.get('children',[]):yield from descend(j['nodes'][i])
        idx=sorted(set(descend(root)))
    else: idx=range(len(j['meshes']))
    sigs={str(i)+'/'+j['meshes'][i].get('name',''):key(j['meshes'][i]) for i in idx}
    names={k:[n.get('name','') for n in j.get(k,[])] for k in ('nodes','meshes','materials','scenes','images','animations','skins','textures')}
    refs=[v['uri'][:100] for k in ('buffers','images') for v in j.get(k,[]) if v.get('uri') and not v['uri'].startswith('data:')]
    return sigs,dict(counts={k:len(v) for k,v in names.items()},nodes=names['nodes'],flagged=flagged(names),external_refs=refs)

def assets(a):
    root=a.root; out=a.output
    entry=root/'dist/index.html';model=root/'art/frostscale.glb';blend=root/'art/Frostscale.blend'
    hashes={k:filehash(k) for k in (entry,model,blend)}
    if a.sha and hashes[entry]!=a.sha:raise ValueError('Source is not the requested version')
    old=glb_read(a.baseline/'art/frostscale.glb',True)[0] if a.baseline else {}
    new,r=glb_read(model)
    r.update(sha256=hashes[model],bytes=model.stat().st_size,old_meshes_tested=len(old),exact_matches=[n for n,h in new.items() if h in old.values()])
    html=entry.read_bytes()
    marker=b'data:model/gltf-binary;base64,'
    r['embedding_count']=html.count(marker)
    r['embedded_exact']=r['embedding_count']==1 and marker+base64.b64encode(model.read_bytes()) in html
    r['ok']=not(r['exact_matches'] or any(k!='images' for k in r['flagged']) or r['external_refs']) and r['embedded_exact']
    dump(out/'glb.json',r)
    print('GLB',r['ok'],'tested',len(old),'matches',r['exact_matches'],'flagged',r['flagged'],'embedded',r['embedded_exact'],flush=True)
    baseline=str(a.baseline/'art/Frostscale.blend') if a.baseline else '-'
    cmd=[a.blender,'-b','--factory-startup','--disable-autoexec','-t','2','--python-exit-code','3','--python',str(Path(__file__).resolve()),'--',baseline,str(blend),str(out/'blend.json')]
    result=subprocess.run(cmd,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=75)
    if result.returncode:print(result.stdout[-2000:].decode(errors='replace'));result.check_returncode()
    b=json.loads((out/'blend.json').read_text(encoding='utf-8'))
    b.update(sha256=hashes[blend],bytes=blend.stat().st_size)
    dump(out/'blend.json',b)
    print('BLEND',b['ok'],'tested',b['old_meshes_tested'],'matches',b['exact_matches'],'flagged',b['flagged'],'collections',b['collections'],flush=True)
    assert all(filehash(k)==h for k,h in hashes.items()),'Assets changed during inspection'
    return r['ok'] and b['ok']

def browser_check(a):
    from playwright.sync_api import sync_playwright
    from PIL import Image, ImageStat
    start=time.perf_counter()
    entry=a.root/'dist/index.html';initial=filehash(entry);out=a.output
    if a.sha and initial!=a.sha:raise ValueError('HTML changed')
    report=dict(source='dist/index.html (file://)',sha=initial,network=[],other_files=[],errors=[],failures=[],views={},checks={},ok=False,offline=True)
    def elapsed():return round(time.perf_counter()-start,3)
    def sync():dump(out/'result.json',report)
    def watch(req):
        if req.url==entry.as_uri() or req.url.startswith(('blob:','data:')):return
        report['other_files' if req.url.startswith('file:') else 'network'].append(req.url[:200])
    def info(name,data):
        report['checks'][name]=data;sync()
        print(elapsed(),name,data,flush=True)
    opts={'headless':True}
    if a.browser:opts['executable_path']=str(a.browser)
    if a.software:opts['args']=['--use-gl=angle','--use-angle=swiftshader','--enable-unsafe-swiftshader','--disable-dev-shm-usage']
    with sync_playwright() as pw:
        b=pw.chromium.launch(**opts)
        ctx=b.new_context(viewport=dict(width=a.width,height=round(a.width*9/16)),device_scale_factor=1,offline=True,service_workers='block')
        ctx.on('request',watch)
        p=ctx.new_page()
        p.on('websocket',lambda x:report['network'].append(x.url[:150]))
        p.on('pageerror',lambda x:report['errors'].append(str(x)[:600]))
        p.on('requestfailed',lambda r:report['failures'].append(r.url[:140]))
        p.on('console',lambda m:report['errors'].append(m.text[:600]) if m.type=='error' else None)
        p.add_init_script("document.addEventListener('webglcontextlost',()=>console.error('WebGL context lost'),true)")
        try:
            clock=time.perf_counter()
            p.goto(entry.as_uri(),wait_until='domcontentloaded',timeout=100000)
            p.wait_for_function("document.documentElement.dataset.ready==='true' && window.frostscale?.guide",timeout=70000)
            report['tt_ready_s']=round(time.perf_counter()-clock,4)
            report['browser']=b.version
            report['gl']=p.evaluate("""()=>{const g=window.frostscale.renderer.getContext();return [g.getParameter(g.VERSION),g.getParameter(g.getExtension('WEBGL_debug_renderer_info')?.UNMASKED_RENDERER_WEBGL || g.RENDERER),g.drawingBufferWidth,g.drawingBufferHeight]}""")
            report['viewport']=p.viewport_size
            print(elapsed(),report['gl'],report['tt_ready_s'],flush=True)
            raw=p.evaluate("""()=>{const f=window.frostscale;
                let names=[];f.scene.traverse(n=>{if(n.name)names.push(n.name)});
                if(f.state().quality!=='high')document.querySelector('#fsk-quality').click();
                const ui=[...document.querySelectorAll('[data-preset]')];
                let shots=[];f.setPaused(true);f.setTime(2.25);
                for(const btn of ui){
                    let rect=btn.getBoundingClientRect();
                    let reachable=btn.contains(document.elementFromPoint(rect.left+rect.width*.5,rect.top+rect.height*.5));
                    btn.click();
                    f.renderer.render(f.scene,f.camera);
                    shots.push({...f.state(),label:btn.textContent.trim(),reachable,fov:f.camera.fov,png:f.renderer.domElement.toDataURL('image/png')});
                }
                f.setPaused(false);
                return {names,shots};
            }""")
            report['obsolete_runtime_nodes']=flagged(dict(scene=raw['names']))
            assert len(raw['shots'])==5
            for i,d in enumerate(raw['shots']):
                data=base64.b64decode(d.pop('png').split(',')[1])
                im=Image.open(io.BytesIO(data)).convert('L');w,h=im.size
                stats=ImageStat.Stat(im.crop((w//10,h//10,9*w//10,9*h//10)))
                d.update(resolution=[w,h],central_stdev=round(stats.stddev[0],3),image_sha=sha(data))
                tag='view-'+str(i)
                (out/(tag+'.png')).write_bytes(data)
                report['views'][tag]=d
                print(elapsed(),tag,d['label'],d['reachable'],d['resolution'],d['triangles'],d['calls'],d['central_stdev'],flush=True)
                sync()
                assert d['central_stdev']>3 and d['preset']==i and d['triangles']>100 and d['reachable']
            assert len(set(d['image_sha'] for d in raw['shots']))==5
            if (out/'blend.json').exists():
                cams=json.loads((out/'blend.json').read_text(encoding='utf-8'))['cameras']
                def cam_delta(cam,snap):
                    pos=snap['position'];target=snap['target'];length=math.dist(pos,target)
                    return dict(name=cam['name'],position_delta=math.dist(pos,cam['position']),fov_delta=abs(cam['fov']-snap['fov']),direction_delta=math.dist([(q-p)/length for p,q in zip(pos,target)],cam['direction']))
                report['reference_camera_check']=[cam_delta(c,s) for c,s in zip(cams,raw['shots'])]
            home=raw['shots'][0]['position']
            guide_expr="""()=>{const f=window.frostscale;return {...f.guide.state(),pos:f.camera.position.toArray(),target:f.controls.target.toArray(),enabled:f.controls.enabled,focus:document.activeElement?.id||document.activeElement?.tagName,pressed:document.querySelector('#fsk-guide').getAttribute('aria-pressed')}}"""
            def pos():return p.evaluate('frostscale.camera.position.toArray()')
            def guide():return p.evaluate(guide_expr)
            p.keyboard.press('t')
            g=guide();info('T',g)
            p.keyboard.press('r')
            h=guide();info('R',h)
            assert g['state']=='running' and h['state']=='cancelled' and h['enabled'] and math.dist(home,h['pos'])<.02
            if a.hud:p.screenshot(path=str(out/'home-ui.png'),timeout=70000)
            p.keyboard.press('x');mode=p.evaluate('frostscale.state().mode')
            last=pos();p.keyboard.press('w');delta=math.dist(last,pos())
            info('flight_W',dict(mode=mode,moved=delta)); assert mode=='flight' and delta>.002
            p.keyboard.press('5');assert p.evaluate('frostscale.state().preset')==4
            p.keyboard.press('r');r=math.dist(pos(),home);info('digit5_reset',r);assert r<.02
            box=p.locator('#fsk-guide').bounding_box();clock=time.perf_counter()
            p.mouse.click(box['x']+box['width']*.5,box['y']+box['height']*.5)
            first=guide();info('guide_click',first)
            assert first['state']=='running' and first['pressed']=='true' and not first['enabled']
            p.wait_for_function('t=>frostscale.guide.state().t>t+.04',arg=first['t'],timeout=30000)
            moving=guide();info('guide_moving',moving)
            assert math.dist(first['pos'],moving['pos'])>.1
            if a.full_tour:
                p.wait_for_function("frostscale.guide.state().state==='completed'",timeout=65000)
                end=guide();end['measured_wall_s']=round(time.perf_counter()-clock,3)
                info('guide_completed',end)
                assert end['state']=='completed' and end['t']==1 and end['enabled'] and end['pressed']=='false' and end['focus']!='fsk-guide'
                dest=p.evaluate("frostscale.guide.sample?.(1) || null")
                if dest:assert math.dist(end['pos'],dest[0])<.02 and math.dist(end['target'],dest[1])<.02
            else:
                p.keyboard.press('t');assert guide()['state']=='cancelled'
            p.keyboard.press('r');r=math.dist(pos(),home);info('final_reset',r)
            lost=p.evaluate("frostscale.renderer.getContext().isContextLost()");info('lost',lost)
            assert r<.02 and not lost and not report['obsolete_runtime_nodes']
            assert not any(report[k] for k in ('network','other_files','failures','errors'))
            report['latest_sha']=filehash(entry)
            assert report['latest_sha']==initial
            report['ok']=True
        except Exception as exc:
            report['exception']=repr(exc)
            raise
        finally:
            report['wall_s']=elapsed();sync()
            b.close()
    return report['ok']

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--root',type=Path,default=Path('.'))
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--browser',type=Path)
    ap.add_argument('--blender',default='blender')
    ap.add_argument('--baseline',type=Path)
    ap.add_argument('--sha')
    ap.add_argument('--software',action='store_true')
    ap.add_argument('--assets-only',action='store_true')
    ap.add_argument('--web-only',action='store_true')
    ap.add_argument('--full-tour',action='store_true')
    ap.add_argument('--hud',action='store_true')
    ap.add_argument('--width',type=int,default=960)
    a=ap.parse_args();a.root=a.root.resolve();a.output=a.output.resolve()
    if a.baseline:a.baseline=a.baseline.resolve()
    if a.assets_only and a.web_only:ap.error('Choose at least one pass')
    a.output.mkdir(exist_ok=False,parents=True)
    ok=a.web_only or assets(a)
    ran=a.assets_only or browser_check(a)
    print('Passed' if ok and ran else 'Issues detected',flush=True)
    if not(ok and ran):raise SystemExit(1)

if __name__=='__main__':
    if 'bpy' in sys.modules or '--python-exit-code' in sys.argv:blend_inspect()
    else:main()
