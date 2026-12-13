"""Check authored browser tour in Blender coordinates (sweep a small camera envelope)."""
import bpy, json, sys
from pathlib import Path
from mathutils import Vector
root=Path(__file__).resolve().parents[1]
bpy.ops.wm.open_mainfile(filepath=str(root/'art/Frostscale.blend'),use_scripts=False)
scene=bpy.context.scene
graph=bpy.context.evaluated_depsgraph_get()
marks=json.loads((root/'src/reveal.json').read_text())['marks']
def sample(t,key='p'):
    i=next((i for i in range(len(marks)-1) if t<marks[i+1]['t']),len(marks)-2)
    a,b,pre,post=marks[i],marks[i+1],marks[max(0,i-1)],marks[min(len(marks)-1,i+2)]
    span=b['t']-a['t'];v=max(0,min(1,(t-a['t'])/span));v2=v*v;v3=v2*v
    p,q,m,n=[x[key] for x in (a,b,pre,post)]
    l=span/(b['t']-pre['t']);r=span/(post['t']-a['t'])
    v=[(2*v3-3*v2+1)*x+(v3-2*v2+v)*(q[j]-m[j])*l+(-2*v3+3*v2)*q[j]+(v3-v2)*(n[j]-x)*r for j,x in enumerate(p)]
    return Vector((v[0],-v[2],v[1]))
intervals=288
envelope=[Vector((x,0,z)) for x in (0.,-.23,.23) for z in (0.,-.14,.14)]
points=[sample(i/intervals) for i in range(intervals+1)]
collisions=[]; floors=[]
for i,(a,b) in enumerate(zip(points,points[1:])):
    v=b-a
    for off in envelope:
        ok,hit,_,_,obj,_=scene.ray_cast(graph,a+off,v.normalized(),distance=v.length)
        if ok: collisions.append({'t':round(i/intervals,4),'mesh':obj.name,'xyz':list(hit)})
    ok,base,_,_,obj,_=scene.ray_cast(graph,a,Vector((0,0,-1)),distance=4)
    floors.append(round(a.z-base.z,3) if ok else None)
source=(root/'art/Frostscale.blend').stat().st_size
report={'sweeps':intervals*len(envelope),'collisions':collisions,'no_floor_within_4m':floors.count(None),
   'floor_clearance_m':[min(x for x in floors if x is not None),max(x for x in floors if x is not None)],
   'source_bytes':source}
out=root/'review';out.mkdir(exist_ok=True)
(out/'reveal-route.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps(report)[:3000])
if collisions: sys.exit(3)
