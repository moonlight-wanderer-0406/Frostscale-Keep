"""Frostscale keep. All distances in metres, Z-up, local approach from the south.
Call build_castle() in a Blender process. No file writes and no scene clearing.
The procedural repeatable maps are painted into and packed in the .blend.
"""
import math
from math import pi,sin,cos,hypot
import random
import bpy
import numpy as np

def _paint(style):
    """Periodically displaced individual joints, pale ice and wet relief.
    Paint GLTF-friendly tangent normals directly, without Blender procedural nodes.
    """
    n={'wall':768,'granite':384,'roof':512,'paver':512}[style]
    seed={'wall':13,'roof':14,'paver':15,'granite':16}[style]
    g=np.random.default_rng(seed)
    Y,X=(np.indices((n,n),dtype='f')+.5)/n
    def field(k,h=None):
        h=h or k
        a=g.normal(size=(h,k)).astype('f')
        x=X*k;y=Y*h;i=x.astype('i');j=y.astype('i')
        u=x-i;v=y-j;u=u*u*(3-2*u);v=v*v*(3-2*v)
        def row(b):return a[b%h,i]*(1-u)+a[b%h,(i+1)%k]*u
        return (row(j)*(1-v)+row(j+1)*v).astype('f')
    clip=lambda v:np.clip(v,0,1)
    coarse=field(5);mottled=field(18);rough=field(60);chisel=field(n//4)
    fleck=g.normal(size=X.shape).astype('f')
    runoff=field(42,6)
    grain=coarse*.37+mottled*.48+rough*.4+chisel*.26+fleck*.21
    stone=style in ['wall','paver']
    h,w={'wall':(17,9),'paver':(11,8),'roof':(15,10),'granite':(1,1)}[style]
    # Non-periodic joint rhythm within each repeat; all joints wrap.
    dy=.045*grain+.026*field(29)
    dx=.04*field(31)+.018*chisel
    arr=np.r_[0,g.uniform(.71,1.29,h)].cumsum()
    arr/=arr[-1]
    yy=(Y+(dy/h if stone else 0))%1
    j=(np.searchsorted(arr,yy,'right')-1).clip(0,h-1)
    v=(yy-arr[j])/(arr[j+1]-arr[j])
    shift=(g.random(h) if stone else np.arange(h)%2*.5/w)
    xx=(X+shift[j]+(dx/w if stone else 0))%1
    i=np.zeros_like(j);u=np.zeros_like(X)
    for k in range(h):
        ids=j==k
        edges=np.r_[0,g.uniform(.55,1.52,w) if stone else np.ones(w)].cumsum()
        edges/=edges[-1]
        col=(np.searchsorted(edges,xx[ids],'right')-1).clip(0,w-1)
        u[ids]=(xx[ids]-edges[col])/(edges[col+1]-edges[col])
        i[ids]=col
    z=g.normal(size=(h,w))[j,i]
    warm=g.normal(size=(h,w))[j,i]
    d1=np.minimum(u,1-u)*h/w
    d2=np.minimum(v,1-v)
    d=np.minimum(np.minimum(d1,d2),(d1+d2)*.69)
    b=np.array({'wall':(108,107,105),'roof':(42,55,65),'paver':(107,106,107),'granite':(145,141,134)}[style])
    val=grain*18+runoff*5
    relief=coarse*.56+mottled*.28+rough*.20+chisel*.087+fleck*.042
    if stone:
        joint=clip((d-.0045)*13)
        highlights=clip(1-abs(d-.082)*29)*np.sign(.5-v)
        val+=z*12+joint*49-39+highlights*7+clip(coarse*.52+grain-.77)*16
        relief+=joint*(2.0+.19*z)+np.sin(np.pi*u)*np.sin(np.pi*v)*.62
    if style=='roof':
        val+=-.8+z*6+(v-.5)*31-24*clip(1-d1*23)-30*clip(1-v*15)
        val+=clip(.61*coarse+grain*.34+.45*v-.68)*151
        relief+=(v-.5)*1.35-.47*clip(1-d1*32)
    if style=='paver':
        val+=clip((coarse+.4*rough+chisel*.16-1.1)*1.7+clip(1-d*11)*.55)*95
    rgb=(val[:,:,None]+b)
    rgb[:,:,0]+=warm*4+grain*4
    rgb[:,:,2]-=warm*3+grain*3
    def image(s,array,is_data=False):
        im=bpy.data.images.new('FS_'+style+s,n,n,alpha=False)
        im.colorspace_settings.name='Non-Color' if is_data else 'sRGB'
        pixels=np.ones((n,n,4),dtype='f')
        pixels[:,:,:3]=array
        im.pixels.foreach_set(pixels.ravel());im.update();im.pack()
        return im
    albedo=image('_Color',np.clip(rgb/255,.028,.95))
    bias=.60 if style=='granite' else .93
    def grad(ax): return (np.roll(relief,1,axis=ax)-np.roll(relief,-1,axis=ax))*bias*.55
    normal=np.stack([grad(1),grad(0),np.ones_like(X)],axis=-1)
    normal/=np.sqrt(np.sum(normal*normal,axis=-1,keepdims=True))
    return albedo,image('_Normal',normal*.5+.5,True)

def _mat(name, color, metal=0., rough=.82, emit=0.):
    m=bpy.data.materials.new('FS_'+name)
    m.use_nodes=True
    bs=m.node_tree.nodes.get('Principled BSDF')
    if isinstance(color,str):
        tex=m.node_tree.nodes.new('ShaderNodeTexImage')
        tex.image,nmap=_paint(color)
        bump=m.node_tree.nodes.new('ShaderNodeTexImage')
        bump.image=nmap;bump.location=(-690,-30)
        normal=m.node_tree.nodes.new('ShaderNodeNormalMap')
        normal.location=(-380,-30)
        normal.inputs['Strength'].default_value=.93
        m.node_tree.links.new(bump.outputs['Color'],normal.inputs['Color'])
        m.node_tree.links.new(normal.outputs['Normal'],bs.inputs['Normal'])
        tex.location=(-400,350)
        m.node_tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        m.diffuse_color=(.23,.25,.27,1)
    else:
        m.diffuse_color=(*color,1)
        bs.inputs['Base Color'].default_value=(*color,1)
        if emit:
            em=bs.inputs.get('Emission Color')
            if em is None: em=bs.inputs['Emission']
            em.default_value=(*color,1)
            bs.inputs['Emission Strength'].default_value=emit
    bs.inputs['Metallic'].default_value=metal
    bs.inputs['Roughness'].default_value=rough
    return m

def build_castle():
    from mathutils import Vector
    g=random.Random(36021)
    mat={
      'W':_mat('Coursed_Gneiss','wall'),'R':_mat('Frost_Slate','roof',.14,.55),
      'C':_mat('Limestone_Dress','granite'),'P':_mat('Wet_Flags','paver',.04,.64),
      'S':_mat('Snow',(0.72,.79,.85)),'M':_mat('Brushed_Orichalcum',(.46,.24,.073),.64,.38),
      'D':_mat('Dark_Oak',(.078,.044,.033)),'B':_mat('Wrought_Iron',(.035,.046,.055),.55,.52),
      'L':_mat('Windows_Amber',(1,.34,.065),0,.3,2.3),
      'A':_mat('Recess',(.013,.019,.025)),'F':_mat('Flag_Stormblue',(.022,.052,.080)),
      'I':_mat('Pale_Silver',(.69,.71,.69),.46,.39),
      'O':_mat('Oak_wet',(.114,.066,.039),0,.81),
      'J':_mat('Aged_Silver',(.333,.389,.437),.53,.45),
      'E':_mat('Engraved_Niello',(.058,.092,.106),.43,.52),
      'V':_mat('Cold_Scale',(.118,.165,.213),.40,.47),
      'Y':_mat('Sunstone_Eyes',(.84,.28,.04),.26,.19,.18)}
    collection=bpy.data.collections.new('Frostscale • Architecture')
    bpy.context.scene.collection.children.link(collection)
    done=[]
    V=[]; F=[]; K=[]; T=[]
    def flush(name):
        mesh=bpy.data.meshes.new('FS_'+name)
        mesh.from_pydata(V,[],F)
        slots=list(dict.fromkeys(K))
        for s in slots: mesh.materials.append(mat[s])
        mesh.polygons.foreach_set('material_index',np.array([slots.index(c) for c in K],dtype=np.int32))
        layer=mesh.uv_layers.new(name='Masonry')
        layer.data.foreach_set('uv',np.array(T,dtype='f').ravel())
        mesh.update()
        obj=bpy.data.objects.new('FS_'+name,mesh)
        collection.objects.link(obj)
        done.append(obj)
        V.clear();F.clear();K.clear();T.clear()
    def part(verts,faces,key,duv=None):
        off=len(V);V.extend(verts)
        size={'P':4.0,'R':3.45,'C':2.6}.get(key,5.1)
        for i,f in enumerate(faces):
            F.append(tuple(q+off for q in f))
            K.append(key)
            if duv and i in duv:
                T.extend((a/size,b/size) for a,b in duv[i]); continue
            p,q,r=(verts[a] for a in f[:3])
            dx,dy,dz=[q[j]-p[j] for j in range(3)]
            u,v,w=[r[j]-p[j] for j in range(3)]
            nx,ny,nz=dy*w-dz*v,dz*u-dx*w,dx*v-dy*u
            if abs(nz)>max(abs(nx),abs(ny)): ii,jj=0,1
            elif abs(nx)>abs(ny): ii,jj=1,2
            else: ii,jj=0,2
            T.extend((verts[a][ii]/size,verts[a][jj]/size) for a in f)
    def shape(x,y,t,points,d,key,oy=0):
        # Counter-clockwise profile in local x,z. Extrude along local +y.
        c,s=cos(t),sin(t)
        verts=[(x+a*c-b*s,y+a*s+b*c,z) for b in (oy-d/2,oy+d/2) for a,z in points]
        n=len(points)
        faces=[tuple(range(n)),tuple(reversed(range(n,2*n)))]
        for i in range(n):
            k=(i+1)%n
            faces.append((i,i+n,k+n,k))
        part(verts,faces,key)
    def box(x,y,z,w,d,h,key='W',t=0):
        a,b=w/2,h/2
        shape(x,y,t,[(-a,z-b),(a,z-b),(a,z+b),(-a,z+b)],d,key)
    def spindle(x,y,z,h,a,b,key,n=16,t=0):
        ang=[2*pi*i/n+t for i in range(n)]
        vs=[(x+rad*cos(u),y+rad*sin(u),zz) for zz,rad in ((z,a),(z+h,b)) for u in ang]
        fs=[];uv={}
        width=2*pi*(a+b)/2/n
        for i in range(n):
            k=(i+1)%n
            fs.append((i,k,k+n,i+n))
            uv[i]=[(i*width,z),((i+1)*width,z),((i+1)*width,z+h),(i*width,z+h)]
        fs.extend([tuple(reversed(range(n))),tuple(range(n,2*n))])
        part(vs,fs,key,uv)
    def ring(x,y,z,a,b,h,key,n=16):
        spindle(x,y,z,h,a,b,key,n)
    def window(x,y,z,t,w=0.56,h=1.85,lit=True):
        # Recess shadow, raised stone hood, lancet glass and staggered frame.
        def win(b,H,off,th,k):
            bottom=z+(.09 if k!='C' else 0)
            shoulder=z+h-w*.63
            shape(x,y,t,[(-b,bottom),(b,bottom),(b,shoulder),
                (.69*b,shoulder+.55*(H-shoulder)),(0,H),(-.69*b,shoulder+.55*(H-shoulder)),(-b,shoulder)],th,k,off)
        win(w*.7,z+h+.14,-.045,.26,'C')
        win(w*.51,z+h,-.144,.09,'A')
        if lit: win(w*.34,z+h-.11,-.183,.04,'L')
        def out(o):return (x+sin(t)*o,y-cos(t)*o)
        box(*out(.14),z-.012,w*1.65,.45,.13,'C',t)
        box(*out(.208),z+.58*h,.82*w,.047,.066,'B',t)
        if w>.535:
            box(*out(.21),z+.45*h,.046,.045,h*.81,'B',t)
            box(*out(.21),z+.28*h,.82*w,.047,.043,'B',t)
    def roof(x,y,z,r,h,n=16):
        # Bell eaves and raised seams. Snow is heaviest on horizontal fillets.
        spindle(x,y,z,.13,r*.94,r,'D',n)
        spindle(x,y,z+.13,h*.16,r,r*.73,'R',n)
        spindle(x,y,z+.20,.09,r*.995,r*.968,'S',n)
        spindle(x,y,z+.12+h*.16,h*.84,r*.751,.042,'R',n)
        for f in (.43,.72):
            b=r*.749*(1-f)/.84+.045*f
            spindle(x,y,z+.10+h*f,.068,b+.043,b+.038,'B',n)
        spindle(x,y,z+h+.04,.68,.049,.028,'M',8)
        spindle(x,y,z+h+.20,.135,.135,.08,'M',8)
    def merlons(x,y,z,width,t,count=None):
        count=count or max(1,int(width/1.45))
        for i in range(count):
            off=(i+.5-count*.5)*width/count
            xx=x+cos(t)*off;yy=y+sin(t)*off
            a=width/count*.59
            box(xx,yy,z+.38,a,.78,.76,'W',t)
            box(xx,yy,z+.795,a+.09,.86,.10,'C',t)
            box(xx,yy,z+.857,a+.08,.83,.036+g.random()*.058,'S',t)
    def standard(x,y,z,t=0,w=.9,h=2.25):
        """Three silver scales inlaid on the slate-blue standard."""
        def flag(pts,k,o):
            # All XY logos are wound to face the exterior.
            area=sum(a*d-b*c for (a,b),(c,d) in zip(pts,pts[1:]+pts[:1]))
            if area<0:pts=pts[::-1]
            shape(x,y,t,[(a*w,z+b*h) for a,b in pts],.012,k,-o)
        flag([(-.5,-.74),(-.27,-.89),(-.17,-.82),(0,-1),(.19,-.84),(.3,-.90),(.5,-.74),(.5,0),(-.5,0)],'F',.105)
        # Three stamped scales. Heraldry is abstract; no complete creature.
        for j in range(3):
            top=-.103-.184*j
            flag([(-.365,top),(-.349,top-.08),(0,top-.199),(.349,top-.08),(.365,top),(.18,top-.043),(0,top-.114),(-.18,top-.043)],'I',.123)
        for s in (-1,1):
            flag([(s*.459,-.027),(s*.46,-.712),(s*.431,-.727),(s*.431,-.027)],'M',.123)
        box(x,y,z,w*1.30,.31,.085,'M',t)
        box(x+.10*sin(t),y-.10*cos(t),z-.069,w,.039,.035,'M',t)
        for s in (-.43,-.21,0,.21,.43):
            box(x+s*w*cos(t)+.12*sin(t),y+s*w*sin(t)-.12*cos(t),z,.06,.07,.178,'D',t)
    def slab(x,y,z,half,hh,t,thick,k='C'):
        # Protruding individual quoin with clipped/chipped corners.
        cut=min(half,hh)*g.uniform(.14,.36)
        b,h=half,hh
        pp=[(-b+cut,-h),(b-cut,-h),(b,-h+cut),(b,h-cut),(b-cut,h),(-b+cut,h),(-b,h-cut),(-b,-h+cut)]
        shape(x,y,t,[(a+g.uniform(-.009,.009),z+b+g.uniform(-.007,.007)) for a,b in pp],thick,k)
    def gable(x,y,w,d,z,eave,rise,corner=True):
        """An actual slate double-pitch, eave soffit, ridge and soot-dark chimney."""
        a=w*.5;b=d*.5
        shape(x,y,0,[(-a,z),(a,z),(a,eave),(0,eave+rise),(-a,eave)],d,'W')
        k=(a+.36)/a
        for s in (-1,1):
            xe=s*(a+.36);ey=eave-(k-1)*rise
            profile=[(0,eave+rise),(xe,ey),(xe,ey+.20),(0,eave+rise+.20)]
            shape(x,y,0,profile if s==1 else profile[::-1],d+.61,'R')
            box(x+xe,y,ey-.007,.14,d+.72,.153,'D')
            box(x+xe,y,ey+.16,.156,d+.70,.065,'S')
            for cy in range(round(d*1.65)):
                u=y-b+(cy+.5)*d/round(d*1.65)
                box(x+s*(a+.17),u,ey-.06,.49,.126,.157,'D')
            for end in (-1,1):
                c=y+end*(b+.32)
                shape(x,c,0,profile if s==1 else profile[::-1],.09,'C')
        box(x,y,eave+rise+.207,.19,d+.79,.15,'B')
        box(x,y,eave+rise+.31,.173,d+.75,.093,'S')
        # Tower chimney with small snow cap and open black lip.
        xx=x+.28*w; yy=y+.22*d
        bottom=eave+.20*rise;top=eave+rise+.70
        box(xx,yy,(bottom+top)/2,.71,.8,top-bottom,'W')
        for dz,dx,dy,th,key in [(0,.91,.99,.16,'C'),(.125,.68,.75,.18,'D'),(.29,.88,.99,.16,'C'),(.38,.56,.69,.06,'A')]:
            box(xx,yy,top+dz,dx,dy,th,key)
        # Double side clerestories, clustered gable lights.
        for end in (-1,1):
            rot=0 if end<0 else pi
            for p in (-.72,0,.72):
                window(x+p,y+end*b,eave-2.37,rot,.48,1.78,p!=0 or end<0)
            window(x,y+end*b,eave+.20,rot,.4,1.33,False)
            for i in range(3):
                window(x+end*a,y+d*(i-1)*.297,eave-2.45,end*pi/2,.51,1.65,g.random()<.68)
        if corner:
            for i in range(int((eave-z)/.51)):
                for sx in (-1,1):
                    for sy in (-1,1):
                        box(x+(a-.151)*sx,y+(b-.125)*sy,z+(i+.48)*.51,.42 if i%2 else .61,.61 if i%2 else .39,.49,'C')
    def tower(x,y,r,z,top,style,lit=.58):
        n=20; rr=r*cos(pi/n)
        spindle(x,y,z,top-z,r,r,'W',n)
        for dz,h,ar,br,key in [(0,.85,1.14,1.08,'W'),(.82,.21,1.10,1,'C')]:
            spindle(x,y,z+dz,h,r*ar,r*br,key,n)
        for k in (11.68,15.68,19.68,23.68):
            if z+.7<k<top-.86:
                spindle(x,y,k,.16,r+.075,r+.06,'C',n)
        for k in (9.37,12.76,16.82,20.79):
            if k<z+.45 or k+1.95>top-.3: continue
            for j in range(0,20,4):
                if abs(y+9)<.1 and abs(x)<5.0 and ((j in (12,16) and 12<k<15) or (j==0 and x<0) or (j==8 and x>0)): continue
                a=(j+.5)*2*pi/n
                window(x+rr*cos(a),y+rr*sin(a),k,a+pi/2,.43 if r<1.45 else .64,1.68,g.random()<lit)
        for i in range(12):
            a=i*pi/6
            box(x+r*cos(a),y+r*sin(a),top-.65,.36,.45,.72,'C',a+pi/2)
        spindle(x,y,top-.56,.49,r+.04,r+.25,'C',n)
        spindle(x,y,top-.08,.15,r+.25,r+.25,'D' if style else 'W',n)
        if abs(y+9)<.1 and abs(x)<5.0:
            spindle(x,y,top+.06,.19,r+.25,r+.24,'E',n)
        elif style: roof(x,y,top+.07,r+.44,style,n)
        else:
            spindle(x,y,top+.06,.12,r+.25,r+.24,'S',n)
            for i in range(11):
                a=2*pi*i/11
                merlons(x+r*cos(a),y+r*sin(a),top+.14,1.22,a+pi/2,1)
    def arch(x,y,t,base,spring,r,span,depth,top,band,n=17):
        # Actual open voussoirs run the full depth. Spandrels meet the deck.
        for side in (-1,1):
            ox=(span*.5+r)*.5*side
            xx=x+ox*cos(t);yy=y+ox*sin(t)
            box(xx,yy,(base+top)/2,span/2-r,depth,top-base,'W',t)
            for i in range(max(1,round((spring-base)/.43))):
                cnt=max(1,round((spring-base)/.43))
                a=(spring-base)/cnt
                b=(r+band*.45)*side
                box(x+b*cos(t),y+b*sin(t),base+a*(i+.5),band*.95,depth+.13,a-.014,'C',t)
            b=(r+band*.5)*side
            box(x+b*cos(t),y+b*sin(t),spring,band*1.28,depth+.30,.18,'C',t)
        for i in range(n):
            a=i*pi/n;b=(i+1)*pi/n
            def p(s,l):
                return (l*cos(s),spring+l*sin(s))
            left,right=p(b,r),p(a,r)
            shape(x,y,t,[left,right,(right[0],top),(left[0],top)],depth,'W')
            key=i==n//2
            bb=r+band*(1.35 if key else 1.)
            shape(x,y,t,[p(a+.0017,r-.013),p(a+.0017,bb),p(b-.0017,bb),p(b-.0017,r-.013)],depth+(.28 if key else .17),'C')
    def lamp(x,y,z):
        spindle(x,y,z,.10,.23,.16,'B',6)
        spindle(x,y,z+.10,.45,.13,.18,'L',6)
        spindle(x,y,z+.55,.24,.236,.024,'B',6)
        spindle(x,y,z+.079,.038,.175,.175,'M',6)
        spindle(x,y,z+.523,.047,.207,.207,'B',6)
        spindle(x,y,z+.772,.082,.052,.016,'M',6)
        for i in range(6):
            a=i*pi/3
            box(x+.145*cos(a),y+.145*sin(a),z+.32,.035,.029,.48,'B',a)
    # One continuous approach; -28 to -10. Triple bridge vaults and cutwaters.
    for i in range(3):
        arch(0,-25+i*6,pi/2,-6.2,4.35,2.40,6.,5.05,7.70,.34)
    box(0,-19,7.72,5.34,18,.22,'C')
    box(0,-19,7.91,5.31,18,.18,'P')
    for side in (-1,1):
        xx=side*2.43
        box(xx,-19,8.32,.39,18,.76,'W')
        for i in range(15):
            y=-27.4+1.2*i
            box(xx,y,8.73,.51,1.182,.148,'C')
            box(xx,y,8.82,.46,1.174,.055,'S')
        for i in range(4):
            y=-28+i*6
            x=side*2.47
            spindle(x,y,-6.3,11.48,.84,.73,'W',8)
            spindle(x,y,5.18,1.11,.75,.27,'C',8)
            post_x=xx if i<3 else side*2.72
            box(post_x,y,8.47,.68,.68,1.02,'C')
            box(post_x,y,9,.78,.78,.15,'C')
            if i<3: lamp(xx,y,9.08)
        for j in range(2):
            # Distinct mortared parapet courses readable at eye height.
            slabs=22+j
            for i in range(slabs):
                y=-28+(i+.5)*18/slabs
                for face in (-1,1):
                    slab(xx+.192*face,y,8.14+j*.326,9/slabs-.013,.149,pi/2,g.uniform(.050,.117),'C' if g.random()<.39 else 'W')
    flush('Pilgrim_Bridge')
    # Terrace podium. Hallmark inlay supplied by separate courtyard module. No stair lip at the transition.
    box(-.50,2.50,7.56,29.,25.,.88,'P')
    for x,y,t,l in [(-15,2.5,pi/2,25),(14,2.5,pi/2,25),(-.50,15,0,29),(-8.9,-10,0,12.2),(8.4,-10,0,11.2)]:
        box(x,y,7.55,l,.54,.88,'C',t)
        box(x,y,6.26,l,.45,1.8,'W',t)
    flush('Courtyard')
    # Gate width 4.5, clear height 5.25. Meridian aligned with the causeway.
    arch(0,-9,0,6,11,2.25,8.45,3.60,15.32,.40,19)
    for y,ang in [(-10.8,0),(-7.2,pi)]:
        for x in ((-1.26,0,1.26) if ang else ()):
            window(x,y,13.985,ang,.39,.69,x!=0)
        for x in (-2.89,2.89):
            xx=x*.96886
            yy=y-.57*cos(ang)
            box(xx,y-.24*cos(ang),10.23,.32,.79,.125,'B',ang)
            box(xx,yy,10.26,.44,.44,.11,'M',ang)
            box(xx,y-.20*cos(ang),10.22,.37,.12,.69,'B',ang)
            lamp(xx,yy,10.3)
        box(0,y,14.85,6.03,.52,.16,'C')
    for yy in (-10.44,-7.58):
        box(0,yy,12.70,2.64,.19,.13,'B')
        for j in range(-4,5):
            x=j*.285; z=12.24+.19*cos(j*.3)
            box(x,yy,(13.37+z)/2,.096,.105,13.37-z,'D')
    for x in (-4.35,4.35):
        tower(x,-9,2.14,5.5,16.63,0)
        standard(x,-11.22,15.79,0,1.26,2.85)
        # Two staggered bands of roughly cut base blocks on each abutment.
        for j in range(6):
            cnt=19 if j%2 else 18
            for k in range(cnt):
                a=(k+.5*j)*2*pi/cnt
                if sin(a)>-.22 or abs(x+2.17*cos(a))<2.44:continue
                slab(x+2.115*cos(a),-9+2.115*sin(a),8.27+j*.412,6.72/cnt-.014,.190,a+pi/2,g.uniform(.126,.219),'C' if g.random()<.27 else 'W')
    # Leaded slate roof of the winch room, visible between its two drums.
    shape(0,-9,pi/2,[(-1.78,15.17),(1.78,15.17),(0,17.17)],5.28,'W')
    for side in (-1,1):
        pp=[(0,17.15),(side*2.11,14.79),(side*2.11,15.05),(0,17.41)]
        shape(0,-9,pi/2,pp if side>0 else pp[::-1],5.4,'R')
        box(0,-9+side*2.09,14.91,5.44,.16,.24,'D')
        box(0,-9+side*2.09,15.065,5.44,.184,.089,'S')
    box(0,-9,17.41,5.52,.236,.17,'B')
    box(0,-9,17.524,5.46,.219,.072,'S')
    # Secondary segmented arch, massive keyed extrados and central bronze boss.
    for i in range(19):
        a=(i+.026)*pi/19;b=(i+.974)*pi/19
        def arch_pt(t,r):return (r*cos(t),11+r*sin(t))
        r1=2.244+g.uniform(-.012,.006);r2=2.651+g.uniform(-.032,.061)
        if i==9:r2=2.87;r1=2.19
        pp=[arch_pt(a,r1),arch_pt(a,r2),arch_pt(b,r2),arch_pt(b,r1)]
        shape(0,-10.91,0,pp,.24 if i==9 else g.uniform(.084,.19),'C' if i%4!=1 else 'W')
        shape(0,-10.906,0,[arch_pt(a,2.73),arch_pt(a,2.87),arch_pt(b,2.87),arch_pt(b,2.73)],.102,'W')
    for height,depth,key in [(.218,.19,'B'),(.181,.207,'M'),(.113,.219,'F')]:
        shape(0,-10.873,0,[(-height,13.562),(0,13.562-height*1.27),(height,13.562),(0,13.562+height*1.27)],.025,key,-depth)
    for s in (-1,1):
        for j in range(7):
            slab(s*2.429,-10.903,8.216+j*.425,.182,.2,0,g.uniform(.144,.203),'C' if j%4!=3 else 'W')
        # Timber gates in the open position. Clear central lane is over 3.9 m.
        xx=s*2.155
        for k in range(10):
            y=-10.385+(k+.50)*.215
            high=11.12+1.78*math.sqrt(1-(k/10)**2)
            box(xx,y,(8.078+high)*.5,.156,.207,high-8.078,'O' if k%3 else 'D')
        for z in (8.39,9.65,10.91):
            box(2.04*s,-9.32,z,.115,2.16,.13,'B')
            for j in range(5):box(1.966*s,-10.15+j*.42,z,.043,.06,.054,'M')
        box(2.056*s,-10.36,9.8,.15,.19,3.55,'B')
        for z in (8.39,9.65,10.91):spindle(2.056*s,-10.36,z-.125,.25,.14,.14,'B',8)
    spindle(0,-9.16,12.66,.64,.043,.043,'B',6)
    lamp(0,-9.16,11.90)
    flush('Silver_Gate')
    # Structural silver. All relief is live mesh, without reference planes.
    def loft(rings,k,flip=False,closed=True):
        count=len(rings[0]);verts=[tuple(q) for a in rings for q in a];faces=[]
        for j in range(len(rings)-1):
            for i in range(count):
                a=count*j+i;b=count*j+(i+1)%count
                faces.append((a,b,b+count,a+count))
        if closed:
            faces+=[tuple(reversed(range(count))),tuple(range(len(verts)-count,len(verts)))]
        if flip:faces=[q[::-1] for q in faces]
        part(verts,faces,k)
    def rib(seq,radii,key,n=8):
        p=[Vector(q) for q in seq];rings=[];e=None
        for j,m in enumerate(p):
            axis=(p[min(len(p)-1,j+1)]-p[max(0,j-1)]).normalized()
            if e is None:e=Vector((0,1,0)) if abs(axis.y)<.86 else Vector((1,0,0))
            e=(e-axis*e.dot(axis)).normalized()
            v=axis.cross(e);r=radii[j]
            rings.append([m+r*(e*cos((i+.5)*2*pi/n)+v*sin((i+.5)*2*pi/n)) for i in range(n)])
        loft(rings,key)
    def hdr(x,z,d):
        # Tilt the metalwork down the bridge axis for an eye-level approach.
        return Vector((x,-11.21-.947*d-.321*z,15.34+.947*z-.321*d))
    def esc(points,k,d,edge=.038,repousse=.055):
        # Raised central chamfer, sloping perimeter. Outward faces front (-Y).
        if sum(a*e-b*c for (a,b),(c,e) in zip(points,points[1:]+points[:1]))<0:
            points=points[::-1]
        x=sum(a for a,b in points)/len(points);z=sum(b for a,b in points)/len(points)
        rings=[[hdr(a,b,d-edge) for a,b in points],[hdr(a,b,d) for a,b in points],
               [hdr(x+(a-x)*.76,z+(b-z)*.76,d+repousse) for a,b in points]]
        loft(rings,k)
    # Vaulted stone tympanum seated on the crown courses of the great arch.
    cc=[(-1.46,14.27),(-.62,13.72),(.62,13.72),(1.46,14.27),(1.53,15.83),(.93,16.53),(0,16.98),(-.93,16.53),(-1.53,15.83)]
    shape(0,-10.877,0,cc,.80,'W')
    shape(0,-11.275,0,[(x*.98,15+(z-15)*.95) for x,z in cc],.11,'C')
    esc([(-1.25,.81),(-1.30,-.05),(-.9,-.92),(0,-1.48),(.9,-.92),(1.30,-.05),(1.25,.81),(0,1.54)],'E',.278,.37,.107)
    # Forged architraves and overlaid shoulder scales grip the stone voussoirs.
    for s in (-1,1):
        pts=[(s*x,z) for x,z in [(0.27,14.12),(1.02,13.85),(1.74,13.49),(2.22,13.08),(2.03,13.79),(1.67,14.22),(.84,14.68)]]
        shape(0,-11.07,0,pts if s==1 else pts[::-1],.45,'E')
        for j in range(5):
            ang=.148+j*.153
            uv=[Vector((s*r*sin(t),-11.362+j*.018,11+r*cos(t))) for t,r in [(ang,3.041),(ang+.082,2.95),(ang+.21,2.974),(ang+.152,3.165),(ang+.162,3.428),(ang+.073,3.583),(ang,3.492)]]
            if s<0:uv.reverse()
            center=sum(uv,Vector())/len(uv)
            inset=[center+(p-center)*.79-Vector((0,.049,0)) for p in uv]
            loft([[p+Vector((0,.188,0)) for p in uv],uv,inset],'J')
            loft([inset,[center+(p-center)*.72-Vector((0,.053,0)) for p in uv]],'V')
            rib([center-Vector((0,.053,0)),center-Vector((0,.094,0))],[.04,.026],'I',8)
        # Swept horns emerge from the crown. Collared bases and dark growth rings.
        horn=[(.53,.61,.51),(.78,.90,.47),(1.09,1.20,.39),(1.36,1.43,.31),(1.55,1.81,.19),(1.68,2.18,.04),(1.66,2.54,-.17)]
        hp=[hdr(s*x,z,d) for x,z,d in horn];rw=[.275,.243,.205,.161,.118,.063,.012]
        rib(hp,rw,'J',12)
        for i in range(5):
            a=hp[i].lerp(hp[i+1],.12);b=hp[i].lerp(hp[i+1],.29)
            rib([a,b],[rw[i]+.021,rw[i]+.008],'I' if i<=1 else 'V',12)
        for j in range(3):
            esc([(s*a,b-.38*j) for a,b in [(.65,.39),(.96,.60),(1.83-.112*j,.97),(1.48-.11*j,.46),(1.11,.17),(.61,-.178)]],
                ('I','J','V')[j],.46-.045*j,.152,.107)
            rib([hdr(s*.80,.34-.38*j,.566),hdr(s*1.32,.54-.38*j,.547),hdr(s*(1.82-.112*j),.97-.38*j,.44)],[.055,.036,.006],'I',7)
    # Hammered, tapered three-dimensional head. Width, nasal depth and jaw
    # angle are independent, rather than a flat crest or a decorative sphere.
    rings=[]
    for dep,z,rx,rz in [(.11,.045,1.01,.948),(.44,.06,1.07,1.05),(.65,.01,.94,.94),(.83,-.106,.72,.76),(.95,-.19,.545,.60),(1.09,-.454,.480,.418),(1.24,-.609,.526,.314),(1.38,-.635,.404,.264)]:
        rings.append([hdr(rx*math.copysign(abs(cos(i*pi/8))**.81,cos(i*pi/8)),z+rz*sin(i*pi/8),dep) for i in range(16)])
    loft(rings,'J')
    # Chin and overlapping triangular crest scales.
    esc([(-.46,-.73),(.46,-.73),(.35,-.979),(0,-1.138),(-.35,-.979)],'E',1.091,.26,.054)
    esc([(-.404,-.807),(.404,-.807),(.314,-1.006),(0,-1.14),(-.314,-1.006)],'J',1.16,.08,.066)
    for j in range(4):
        z=1.376-j*.375;w=.442-.061*j;d=.647+j*.152
        esc([(-w,z),(-w*.69,z+.075),(0,z+.25),(w*.69,z+.075),(w,z),(0,z-.562)],'E',d-.04,.25,.045)
        esc([(-w*.93,z),(-w*.65,z+.05),(0,z+.183),(w*.65,z+.05),(w*.93,z),(0,z-.488)],'I',d,.097,.097)
    for s in (-1,1):
        def sideplate(pts,k,d,e=.067,r=.068):esc([(s*a,b) for a,b in pts],k,d,e,r)
        sideplate([(.42,-.158),(.81,-.037),(1.0,.10),(.91,-.24),(.66,-.526),(.43,-.622)],'V',.853,.216)
        sideplate([(.24,.35),(.80,.591),(.909,.25),(.725,-.040),(.344,-.136)],'E',.964,.34)
        sideplate([(.36,.086),(.715,.286),(.653,.086),(.456,.012)],'Y',1.043,.043,.022)
        sideplate([(.53,.054),(.563,.158),(.58,.205),(.573,.079)],'A',1.073,.025,.006)
        sideplate([(.21,.275),(.362,.568),(.795,.699),(1.171,.968),(.941,.559),(.69,.35),(.275,.139)],'I',1.065,.476,.082)
        sideplate([(.225,.205),(.30,.065),(.424,-.233),(.545,-.421),(.447,-.648),(.205,-.4)],'J',1.155,.184,.060)
        sideplate([(.13,-.54),(.33,-.373),(.465,-.51),(.468,-.768),(.194,-.866),(.06,-.778)],'I',1.372,.155,.055)
        sideplate([(.18,-.65),(.309,-.493),(.382,-.579),(.325,-.687),(.177,-.73)],'E',1.435,.045,.011)
        rib([hdr(s*.335,-.817,1.295),hdr(s*.333,-.954,1.278),hdr(s*.301,-1.05,1.245)],[.043,.029,.006],'I',7)
    esc([(-.202,-.245),(0,.126),(.202,-.245),(.154,-.45),(0,-.621),(-.154,-.45)],'I',1.29,.252,.086)
    esc([(-.089,-.62),(0,-.521),(.089,-.62),(0,-.778)],'J',1.392,.199,.039)
    flush('Gate_Dragon_Mascaron')
    # Two genuinely open ribbed ranges, carried by tower drums and stone
    # flying buttresses. Each rib terminates at the gutter like a wing-finger.
    # Most of the cladding is dark slate; only one course is silver flashing.
    for s in (-1,1):
        for dx in (8.18,10.48):
            foot=11.73 if s>0 else 12.33
            for yy in (-9.79,-8.14):
                box(s*dx,yy,foot-.308,.75,.608,1.28,'W')
                box(s*dx,yy,foot+.30,.916,.73,.171,'C')
                top=14.47 if dx<9 else 13.64
                box(s*dx,yy,(top+foot+.33)/2,.48,.49,top-foot-.33,'W')
                box(s*dx,yy,top,.85,.73,.238,'C')
                box(s*dx,yy,top+.20,.71,.57,.154,'E')
        # Intrados of two flying buttresses over each open wall walk.
        for yy in (-9.79,-8.14):
            pts=[(s*u,yy,z) for u,z in [(6.20,15.66),(6.56,15.95),(7.30,16.04),(7.88,15.68),(8.18,14.66),(8.67,15.13),(9.32,15.25),(10.06,14.99),(10.48,13.72)]]
            for a,b in ((0,5),(4,9)):
                rib(pts[a:b],[.25,.235,.215,.222,.25],'C',8)
            # Structural rafter from capstone to crown, seated at both ends.
            for q0,q1,q2 in [(pts[4],(s*7.2,yy,16.24),(s*5.27,-9.,19.49)),(pts[-1],(s*9.47,yy,15.14),(s*8.72,-9.,17.07))]:
                rib([q0,q1,q2],[.166,.174,.195],'D')
        # Crown springer and tracery on each existing gate drum.
        spindle(s*4.35,-9,16.76,.382,2.29,2.27,'W',20)
        for i in range(8):
            a=pi*(i+.5)/4
            xx=s*(4.55+1.21*cos(a));yy=-9+1.24*sin(a)
            spindle(xx,yy,17.14,.33,.113,.098,'D',8)
            rib([(xx,yy,17.37),(s*5.35,-9,19.95)],[.102,.15],'D')
        spindle(s*4.65,-9,17.028,1.8,.733,.267,'W',16)
        # Canopy interpolation: radial folds, high ridge and convex gutters.
        ridge=[(2.92,17.18),(4.23,19.28),(5.35,20.24),(6.44,19.38),(7.79,18.31),(9.13,17.56),(10.55,16.33)]
        eaves=[(2.21,16.49,1.35),(3.29,17.03,2.47),(4.77,17.26,2.75),(6.14,16.27,2.38),(7.83,15.03,1.88),(9.60,14.76,1.66),(11.46,13.87,1.38)]
        for f in (-1,1):
            def canopy(i,u,v):
                # u=0..1 between struts, v=0..1 from the ridge to the gutter.
                def r(k):
                    a,h=ridge[k];b,z,m=eaves[k]
                    return Vector((s*(a+v*(b-a)), -9+f*m*v, h+v*(z-h)-.29*sin(pi*v)))
                return r(i)*(1-u)+r(i+1)*u+Vector((0,0,.386*4*u*(1-u)*v*v-.087*sin(pi*v)*sin(pi*u)))
            for i in range(6):
                for j in range(4):
                    for k in range(4):
                        q=[canopy(i,u/4,v/4) for u,v in [(j,k),(j+1,k),(j+1,k+1),(j,k+1)]]
                        if s*f<0:q.reverse()
                        def under(p):return p-Vector((0,0,.099))
                        # Split the slightly warped sheet explicitly. Closed edge returns.
                        part(q+[under(p) for p in q],[(0,1,2),(2,3,0),(4,6,5),(6,4,7),
                             (0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)],'R')
                # Scalloped, staggered fish-scale shingles. Every scale is geometry,
                # including its folded lip. Dark courses predominate above the band.
                for k in range(5):
                    for j in range(4):
                        u=(j+.5)/4.;v=.391+k*.115
                        key='J' if k==3 else ('V' if (i*13+j*5+k*3)%7==0 else 'R')
                        profile=[(-.116,-.043),(.116,-.043),(.114,.033),(.085,.067),(0,.102),(-.085,.067),(-.114,.033)]
                        pts=[canopy(i,u+a,v+b)+Vector((0,0,.057+.231*b)) for a,b in profile]
                        if s*f<0:pts.reverse()
                        loft([[p-Vector((0,0,.041)) for p in pts],pts],key)
                for dv,width,key in [(0,.116,'E'),(.097,.066,'I')]:
                    rib([canopy(i,u/6,1)-Vector((0,0,dv)) for u in range(7)],[width]*7,key,6)
                if f==-1:
                    rib([canopy(i,0,0),canopy(i,1,0)],[.141,.139],'E',8)
                    rib([canopy(i,0,0)+Vector((0,0,.11)),canopy(i,1,0)+Vector((0,0,.11))],[.043,.043],'I',7)
            for k in range(7):
                i=min(5,k);u=1 if k==6 else 0
                arr=[canopy(i,u,t/8) for t in range(9)]
                arr.append(arr[-1].lerp(arr[-2],-.55))
                rib(arr,[.161-.008*t for t in range(9)]+[.031],'E',8)
                rib([p+Vector((0,0,.102-.004*k)) for k,p in enumerate(arr)],[.074]*9+[.014],'I',7)
        # Finial above each ridge; weathered lead on a narrow spine.
        spindle(s*5.35,-9,20.12,.44,.168,.099,'J',8)
        spindle(s*5.35,-9,20.55,.55,.127,.014,'I',8)
        flush('West_Wing_Vault' if s<0 else 'East_Wing_Vault')
    def curtain(x,y,t,l,h):
        box(x,y,(6+h)/2,l,1.19,h-6,'W',t)
        box(x,y,h-.35,l,1.32,.18,'C',t)
        box(x,y,h,l,1.48,.21,'C',t)
        box(x,y,h+.112,l,1.45,.047,'S',t)
        merlons(x,y,h+.11,l,t)
        for i in range(int(l/3)):
            off=((i+.5)/int(l/3)-.5)*l
            xx=x+cos(t)*off;yy=y+sin(t)*off
            box(xx,yy,(5.25+h)/2,.52,1.56,h-6,'W',t)
            box(xx,yy,h-.35,.65,1.67,.19,'C',t)
    curtain(-9.15,-8.9,0,9.55,12.4)
    curtain(8.65,-8.9,0,8.65,11.77)
    curtain(-13.62,2.5,pi/2,22.8,13.04)
    curtain(-5,13.65,0,17.65,12.86)
    curtain(12.68,-5.07,pi/2,7.65,11.0)
    tower(-13.63,-8.73,2.06,5.2,15.53,0)
    tower(12.69,-8.73,1.75,5.74,13.0,0)
    tower(-13.63,13.55,1.95,5.70,17.1,4.35)
    tower(3.73,13.55,1.59,6.,14.86,0)
    flush('Curtain_and_Watches')
    # Lower east overlook: quiet lookout above the fjord.
    box(14.87,6.50,7.53,1.74,5.42,.94,'P')
    box(15.37,6.50,6.96,.95,5.58,.28,'C')
    for y in (3.98,6.5,9.02):
        box(15.34,y,5.38,.87,.77,3.1,'W')
    for x,y,t,l in [(13.57,1.37,pi/2,5.24),(13.57,11.75,pi/2,5.46),(8.75,14.43,0,9.7),(15.53,6.50,pi/2,5.04),(14.55,3.98,0,1.96),(14.55,9.02,0,1.96)]:
        box(x,y,8.42,l,.37,.92,'W',t)
        box(x,y,8.91,l,.53,.15,'C',t)
        box(x,y,9.01,l,.49,.067,'S',t)
        count=max(1,round(l/3.2))
        for i in range(count+1):
            shift=(i/count-.5)*l
            if l<2:continue
            xx=x+cos(t)*shift;yy=y+sin(t)*shift
            box(xx,yy,8.57,.68,.68,1.14,'C')
            box(xx,yy,9.17,.8,.8,.17,'C')
            if (i==1 and x!=15.53) or (x==15.53 and i!=1): lamp(xx,yy,9.27)
    flush('East_Overlook')
    # Square ashlar keep with four stepped quoin stacks and raised crown.
    x,y=-7,7
    box(x,y,15.38,9.04,9.04,14.86,'W')
    for height,width,d in [(8.38,9.51,.74),(8.85,9.42,.19),(12.19,9.29,.2),(16.15,9.29,.2),(20.1,9.33,.22),(22.47,9.5,.38),(22.81,9.9,.27)]:
        box(x,y,height,width,width,d,'C')
        if height<22.68: box(x,y,height+d/2+.037,width-.02,width-.02,.075,'S')
    for j in range(4):
        angle=j*pi/2
        def pt(u,v):return (x+u*cos(angle)+v*sin(angle),y+u*sin(angle)-v*cos(angle))
        for k in (-2.96,-1.76,1.76,2.96):
            box(*pt(k,4.59),15.71,.32,.41,13.62,'C',angle)
        for u in (-2.37,-.52,.52,2.37):
            for z in (9.5,13.25,17.12,20.6):
                if j==0 and z<12: continue
                window(*pt(u,4.54),z,angle,.72,2.27 if z<20 else 1.39,g.random()<.57)
        if j==0:
            for p,w,offset,k in [(3.47,1.40,.09,'C'),(3.27,1.19,.19,'A'),(3.14,1.07,.29,'D')]:
                shape(*pt(0,4.51),angle,[(-w,8),(w,8),(w,10.04),(.77*w,10.58),(0,8+p),(-.77*w,10.58),(-w,10.04)],.19,k,-offset)
            for i in range(-4,5):
                h=3.12-abs(i)*.14
                box(*pt(i*.215,4.91),8+h/2,.036,.044,h,'B')
            for z in (8.32,9.82): box(*pt(0,4.94),z,2.13,.05,.087,'B')
            for u in (-2.37,2.37): standard(*pt(u,4.6),11.95,angle,1.13,2.85)
    # A heavy machicolated tower, not a roof balanced on another spire.
    box(x,y,23.067,9.98,9.98,.32,'W')
    box(x,y,23.235,9.83,9.83,.09,'S')
    for j in range(4):
        t=j*pi/2
        def loc(u,v):return (x+u*cos(t)+v*sin(t),y+u*sin(t)-v*cos(t))
        box(*loc(0,4.58),23.59,9.81,.74,.87,'W',t)
        box(*loc(0,4.58),23.985,9.92,.79,.17,'C',t)
        box(*loc(0,4.58),24.09,9.92,.74,.076,'S',t)
        for i in range(6):
            u=-3.64+1.46*i
            xx,yy=loc(u,4.56)
            box(xx,yy,24.66,.96,.78,1.16,'W',t)
            box(xx,yy,25.246,1.03,.85,.091,'C',t)
            box(xx,yy,25.338,1.015,.824,.106,'S',t)
        for i in range(8):
            u=-3.70+i*1.06
            box(*loc(u,4.7),22.12,.52,.569,.49,'W',t)
            box(*loc(u,4.579),21.78,.39,.36,.26,'C',t)
        for i in range(29):
            a=4.28 if i%2 else 4.37
            slab(*loc(a,4.495),8.99+i*.453,.29 if i%2 else .19,.214,t,.136,'C' if i%3 else 'W')
            slab(*loc(-a,4.495),8.99+i*.453,.29 if i%2 else .19,.214,t,.136,'C' if i%3 else 'W')
        box(*loc(4.53,4.53),24.67,.85,.85,1.22,'W')
        box(*loc(4.53,4.53),25.288,.93,.93,.127,'C')
        box(*loc(4.53,4.53),25.395,.90,.90,.109,'S')
    # Raised wooden hatch, pole socket, one hand-cut pennant with folded tail.
    box(x-.62,y+.91,23.48,2.49,1.76,.56,'D')
    box(x-.62,y+.91,23.801,2.59,1.88,.16,'R')
    box(x-2.08,y+2.12,23.90,.55,.55,1.4,'C')
    spindle(x-2.08,y+2.12,24.57,4.24,.09,.051,'D',8)
    spindle(x-2.08,y+2.12,28.78,.27,.12,.012,'M',8)
    shape(x-2.079,y+2.12,0,[(0,27.64),(2.12,27.54),(1.54,27.99),(2.8,28.4),(.64,28.46),(0,28.71)],.042,'F')
    flush('Highhall')
    # Inhabited slate-roofed ranges on either shoulder, with a clear forecourt.
    gable(-8.8,-1.29,6.35,7.7,7.95,15.41,3.1)
    gable(.43,11.0,5.87,5.73,7.95,13.66,2.62)
    flush('Chapel_and_Clerestory')
    return done


