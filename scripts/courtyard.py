"""Twin wing-rib pavement: weathered hammered tines in a laid limestone mosaic.
Decorative geometry is an inlaid pair of stylized wings, not an animal model.
"""
import bpy, math, random
from mathutils import Vector
from mathutils.geometry import tessellate_polygon

def build_courtyard():
    rng=random.Random(52871)
    mat=[]
    for name,rgb,rough,metal in [
      ('Mosaic lead joints',(.038,.041,.044),.87,0),
      ('Mosaic hearth slate',(.054,.068,.081),.84,0),
      ('Mosaic deep limestone',(.188,.223,.232),.66,0),
      ('Mosaic pale limestone',(.46,.49,.49),.71,0),
      ('Mosaic oxidised silver pins',(.40,.43,.44),.49,.42),
      ('Mosaic cold scale stone',(.315,.377,.405),.69,0),
      ('Mosaic limestone washed',(.28,.314,.32),.81,0)
    ]:
        m=bpy.data.materials.new(name); m.diffuse_color=(*rgb,1);m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF');p.inputs['Base Color'].default_value=(*rgb,1)
        p.inputs['Roughness'].default_value=rough;p.inputs['Metallic'].default_value=metal
        mat.append(m)
    verts=[]; polys=[]; ids=[]
    def face(points,z,i):
        vv=[Vector((x+6.2,y+5.4,z)) for x,y in points]
        start=len(verts); verts.extend(vv)
        for tri in tessellate_polygon([vv]):
            relative=[p if isinstance(p,int) else vv.index(p) for p in tri]
            a,b,c=(vv[j] for j in relative)
            idx=[start+j for j in relative]
            if (b-a).cross(c-a).z < 0: idx.reverse()
            polys.append(idx);ids.append(i)
    def strip(x0,y0,x1,y1,w,z,i):
        d=math.hypot(x1-x0,y1-y0)
        if d<1e-8:return
        v=-(y1-y0)*w/2/d;u=(x1-x0)*w/2/d
        face([(x0-v,y0-u),(x1-v,y1-u),(x1+v,y1+u),(x0+v,y0+u)],z,i)
    def ellipse(r0,r1,sy,z,i,segments=96):
        for k in range(segments):
            a=k*math.tau/segments+.004;b=(k+1)*math.tau/segments-.004
            face([(math.cos(t)*rr,math.sin(t)*rr*sy) for t,rr in ((a,r0),(a,r1),(b,r1),(b,r0))],z,i if k%7 else max(0,i-1))
    z=8.018
    sy=.625
    for k in range(40):
        a=k*math.tau/40;b=(k+1)*math.tau/40
        inner=2.80
        face([(0,0),(math.cos(a)*inner,math.sin(a)*inner*sy),(math.cos(b)*inner,math.sin(b)*inner*sy)],z-.002,1)
    ellipse(2.79,2.84,sy,z+.002,0)
    ellipse(2.88,2.98,sy,z,2)
    ellipse(2.98,3.035,sy,z+.003,4)
    ellipse(3.05,3.17,sy,z+.001,3)
    for side in (-1,1):
        def m(points,e,i):face([(side*x,y) for x,y in points],e,i)
        # The wing outline terminates in a separate pin, rather than a body.
        outline=[(.16,-.87),(.38,.43),(.78,.93),(1.39,1.13),(2.1,1.09),(2.68,.68),
           (2.51,.51),(2.12,.38),(1.93,-.30),(1.59,-.08),(1.26,-.34),(1.12,-.68),(.85,-.56),(.59,-.76),(.45,-.93)]
        m(outline,z+.003,0)
        m([(.23,-.76),(.45,.40),(.81,.88),(1.40,1.06),(2.10,1.02),(2.57,.66),(2.09,.43),(1.88,-.20),
           (1.58,-.00),(1.22,-.27),(1.07,-.59),(.83,-.49),(.58,-.69),(.45,-.86)],z+.006,5)
        # Pavement stones divide the membrane into radial panels.
        anchor=(.51,.12)
        sweep=[(2.56,.65),(2.12,.33),(1.88,-.15),(1.58,-.015),(1.07,-.56),(.59,-.68),(.28,-.75)]
        for k,(a,b) in enumerate(zip(sweep,sweep[1:])):
            mx=(a[0]+b[0])*.5;my=(a[1]+b[1])*.5
            aa=(a[0]*.955+mx*.045,a[1]*.955+my*.045)
            bb=(b[0]*.955+mx*.045,b[1]*.955+my*.045)
            m([anchor,aa,(mx,my+.04),bb],z+.008,(2,5,6,5,2,6)[k])
            qx=(anchor[0]+a[0])*.52;qy=(anchor[1]+a[1])*.52-.035
            strip(side*anchor[0],anchor[1],side*qx,qy,.059,z+.013,4)
            strip(side*qx,qy,side*a[0],a[1],.036,z+.013,3)
        for a,b in zip(outline[:6],outline[1:7]):
            strip(side*a[0],a[1],side*b[0],b[1],.049,z+.012,3)
        for k in range(9):
            for j in range(4):
                if rng.random()<.28:continue
                x=.73+.162*k+.047*(j%2);y=.19+.145*j-.023*k
                w=.049+rng.random()*.025;h=.067
                m([(x-w,y),(x-w*.50,y+h),(x+w*.68,y+h*.89),(x+w,y),(x,y-h*.55)],z+.016,6 if k%3 else 3)
    for y in (-1.13,1.30):
        for x in (-.27,.27):
            face([(x-.10,y),(x,y+.14),(x+.10,y),(x,y-.14)],z+.012,4)
    me=bpy.data.meshes.new('Courtyard Wing-Rib Inlay');me.from_pydata(verts,[],polys);me.update()
    for m in mat:me.materials.append(m)
    for p,i in zip(me.polygons,ids):p.material_index=i
    obj=bpy.data.objects.new('Court | twin wings inlaid in paving',me)
    bpy.context.scene.collection.objects.link(obj)
    obj['architectural_component']='Weathered inlaid wing ribs, not a freestanding dragon'
    return obj
