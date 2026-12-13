"""Frostscale: an original, self-contained silver guardian for Blender 4.3/5.2.
Use: from dragon_v2 import build_dragon; root = build_dragon((23, 8, 14)).
All locations in metres, Blender Z up. No operators, no scene reset.
"""
from math import sin, cos, pi, atan2, sqrt
from mathutils import Vector
import bpy

def build_dragon(origin=(23,8,14)):
    V=Vector
    X,Y,Z=V((1,0,0)),V((0,1,0)),V((0,0,1))
    col=bpy.data.collections.new("Frostscale • Silver Guardian")
    bpy.context.scene.collection.children.link(col)
    root=bpy.data.objects.new("SilverDragon",None)
    col.objects.link(root)
    root.location=origin
    root.empty_display_type='PLAIN_AXES'
    root["authoring"]="Frostscale | four paws, two sail wings, silver lamellar mantle"
    mats={}
    def material(k,c,met,rough,glow=0):
        m=bpy.data.materials.new('Dragon_'+k)
        m.diffuse_color=(*c,1)
        m.metallic=met
        m.roughness=rough
        m.use_nodes=True
        b=m.node_tree.nodes.get('Principled BSDF')
        b.inputs['Base Color'].default_value=(*c,1)
        b.inputs['Metallic'].default_value=met
        b.inputs['Roughness'].default_value=rough
        if glow:
            b.inputs['Emission Color'].default_value=(*c,1)
            b.inputs['Emission Strength'].default_value=glow
        m.use_backface_culling=k!='Sail'
        mats[k]=m
    # Packed, seamless tangent-space detail maps. All colour data is authored in
    # scene-linear space. A single tiled skin set is shared by all silver scutes.
    import numpy as np
    rng=np.random.default_rng(150742)
    def packed(name,rgb,data=True):
        w,h=rgb.shape[1],rgb.shape[0]
        im=bpy.data.images.new('Guardian_'+name,width=w,height=h,alpha=False)
        if data:im.colorspace_settings.name='Non-Color'
        a=np.ones((h,w,4),np.float32)
        a[:,:,:3]=np.clip(rgb if data else (1.055*np.maximum(rgb,0)**(1/2.4)-.055),.001,.999)
        im.pixels.foreach_set(a.ravel());im.update()
        im.file_format='PNG';im.pack()
        return im
    def pattern(size,sail):
        y,x=np.mgrid[:size,:size].astype(np.float32)/size
        def noise(n,m=None):
            m=m or n
            values=rng.uniform(-1,1,(m,n)).astype(np.float32)
            u=x*n;v=y*m
            a=u.astype(int);b=v.astype(int)
            u-=a;v-=b;u=u*u*(3-2*u);v=v*v*(3-2*v)
            def row(i):return values[i%m,a%n]*(1-u)+values[i%m,(a+1)%n]*u
            return row(b)*(1-v)+row(b+1)*v
        low=noise(6);mids=noise(19);fine=noise(74)
        grain=noise(size//2);frost=noise(34,6)
        if sail:
            # Thin areas catch cold blue light; darker scallops, irregular
            # capillaries and radiating drag folds run between the fingers.
            warp=.017*low+.009*mids+.002*fine
            u=x+warp*np.sin(np.pi*x)
            flex=np.sin(np.pi*x)**.7
            radial=np.sin(2*pi*(9*u+.31*low+.24*y))*.5+frost*.6
            veins=np.zeros_like(x)
            for j in range(6):
                core=(j+.5)/6+.045*np.sin(7*y+j*3)*y
                track=core+.8*warp
                dist=np.abs(x-track)
                vein=np.exp(-dist*235)
                for k in range(2):
                    branch=y-(.32+.21*k+.08*sin(3.2*j))
                    vein+=.5*np.exp(-300*np.abs(x-track-(-1)**(k+j)*branch*.28))*np.exp(-5*np.abs(branch))*(branch>0)
                veins+=vein
            dat=(.48+.50*flex+.18*low+.12*mids+.091*radial+.046*fine+.04*grain-.344*veins)
            col=np.stack((dat*.061,dat*.090,dat*.114),axis=-1)
            shade=packed('Wing_Pigment',col,False)
            height=.63*radial+.34*low+.18*fine+.24*veins+.082*grain
            rough=.564+.097*low+.062*fine+.035*grain-.08*veins
            metal=.024
        else:
            # Fine, flexing scalelets between the larger modelled lamellae.
            xs=16*x+.17*low+.04*mids;ys=16*y+.12*low+.047*fine
            a=(xs+.5*np.floor(ys))%1-.5;b=ys%1-.5
            pad=np.maximum(0,1-(a/.535)**2-(b/.495)**2)
            height=.64*pad**.46+.155*mids+.168*fine+.099*grain+.091*frost
            rough=.49+.082*low+.077*mids+.072*grain-.10*pad
            metal=.247
            shade=None
        dx=np.roll(height,1,1)-np.roll(height,-1,1)
        dy=np.roll(height,1,0)-np.roll(height,-1,0)
        n=np.stack((dx,dy,np.ones_like(x)*(2.45 if sail else 1.49)),axis=-1)
        n=.5+.5*n/np.linalg.norm(n,axis=-1,keepdims=True)
        orm=np.stack((x*0+1,rough,metal*(1+.21*low+.25*fine)),axis=-1)
        name='Wing' if sail else 'Hide'
        return packed(name+'_Normal',n),packed(name+'_ORM',orm),shade
    hide=pattern(256,False);sails=pattern(384,True)
    def texture(m,pattern):
        norm,orm,col=pattern
        nodes=m.node_tree.nodes;wire=m.node_tree.links.new
        b=nodes.get('Principled BSDF')
        def tex(im,y):
            t=nodes.new('ShaderNodeTexImage');t.image=im;t.location=(-750,y)
            return t.outputs['Color']
        n=nodes.new('ShaderNodeNormalMap');n.location=(-400,-370)
        wire(tex(norm,-360),n.inputs['Color']);wire(n.outputs['Normal'],b.inputs['Normal'])
        spl=nodes.new('ShaderNodeSeparateColor');spl.location=(-400,10)
        wire(tex(orm,15),spl.inputs[0])
        wire(spl.outputs[1],b.inputs['Roughness']);wire(spl.outputs[2],b.inputs['Metallic'])
        if col:wire(tex(col,407),b.inputs['Base Color'])
    material('Mantle',(.195,.243,.274),.12,.58)
    material('Argent',(.43,.493,.52),.26,.41)
    material('Frost',(.626,.673,.672),.22,.45)
    material('Steel',(.278,.343,.387),.19,.49)
    material('Horn',(.067,.094,.112),.08,.418)
    material('Ivory',(.50,.455,.364),.025,.43)
    material('Sail',(.095,.113,.162),.006,.56)
    material('Ink',(.008,.009,.011),.015,.25)
    material('Amber',(.96,.294,.024),.025,.22,.61)
    for matname in ['Argent','Frost','Steel','Mantle']:
        texture(mats[matname],hide)
    texture(mats['Sail'],sails)
    class Part:
        def __init__(self,name,pivot=(0,0,0)):
            self.name=name
            self.p=V(pivot)
            self.verts=[]
            self.faces=[]
            self.slots=[]
            self.which=[]
            self.smooth=[];self.wing_uv={}
        def v(self,p):
            self.verts.append(tuple(V(p)-self.p))
            return len(self.verts)-1
        def f(self,ids,m,sm=True):
            if m not in self.slots:self.slots.append(m)
            self.faces.append(tuple(ids));self.which.append(self.slots.index(m))
            self.smooth.append(sm)
        def end(self):
            mesh=bpy.data.meshes.new(self.name)
            mesh.from_pydata(self.verts,[],self.faces)
            for k in self.slots:mesh.materials.append(mats[k])
            mesh.polygons.foreach_set('material_index',self.which)
            mesh.polygons.foreach_set('use_smooth',self.smooth)
            mesh.update()
            # Seam-free paired wing panels use native finger coordinates; the
            # smaller leather plates get metrically tiled, dominant-axis UVs.
            uv=mesh.uv_layers.new(name='ScaleUV')
            vertices=np.asarray(self.verts,np.float32)
            idx=np.zeros(len(mesh.loops),np.int32)
            mesh.loops.foreach_get('vertex_index',idx)
            ns=np.zeros(len(mesh.polygons)*3,np.float32)
            mesh.polygons.foreach_get('normal',ns)
            cs=np.zeros(len(mesh.polygons),np.int32)
            mesh.polygons.foreach_get('loop_total',cs)
            ax=np.repeat(np.argmax(np.abs(ns.reshape(-1,3)),axis=1),cs)
            pts=vertices[idx]
            tex=np.stack((np.where(ax==0,pts[:,1],pts[:,0]),np.where(ax==2,pts[:,1],pts[:,2])),axis=-1)
            tex*=1.17 if self.name=='Dragon_Head' else .776
            if self.wing_uv:
                special=np.zeros((len(vertices),2),np.float32)
                mask=np.zeros(len(vertices),bool)
                for vi,pair in self.wing_uv.items():mask[vi]=True;special[vi]=pair
                tex[mask[idx]]=special[idx[mask[idx]]]
            uv.data.foreach_set('uv',tex.astype(np.float32).ravel())
            mesh.update()
            o=bpy.data.objects.new(self.name,mesh)
            col.objects.link(o)
            o.parent=root
            o.location=self.p
            return o
    def bridge(b,a,c,m,sm=True):
        for j in range(len(a)):
            k=(j+1)%len(a)
            b.f((a[j],a[k],c[k],c[j]),m,sm)
    def orb(b,m,p,r,n=12,q=7,axes=(X,Y,Z)):
        p=V(p);u,v,w=axes
        lo=b.v(p-w*r[2]);hi=b.v(p+w*r[2])
        for i in range(1,q):
            a=pi*(i/q-.5)
            ring=[b.v(p+w*(r[2]*sin(a))+cos(a)*(u*(r[0]*cos(2*pi*j/n))+v*(r[1]*sin(2*pi*j/n)))) for j in range(n)]
            if i==1:
                for j in range(n):b.f((lo,ring[(j+1)%n],ring[j]),m)
            else:bridge(b,prev,ring,m)
            prev=ring
        for j in range(n):b.f((hi,prev[j],prev[(j+1)%n]),m)
    def samples(points,sub):
        # Each key is x,y,z, lateral radius, optional dorsal radius.
        p=[tuple(k[:4])+(k[4] if len(k)>4 else k[3],) for k in points]
        out=[]
        for i in range(len(p)-1):
            A,B,C,D=p[max(0,i-1)],p[i],p[i+1],p[min(len(p)-1,i+2)]
            for j in range(sub):
                t=j/sub
                row=[b+.5*t*((c-a)+t*((2*a-5*b+4*c-d)+t*(3*b-a-3*c+d))) for a,b,c,d in zip(A,B,C,D)]
                out.append((V(row[:3]),max(.003,row[3]),max(.003,row[4])))
        out.append((V(p[-1][:3]),p[-1][3],p[-1][4]))
        return out
    def strand(b,m,keys,n=10,sub=2,width=None,flat=False):
        seq=samples(keys,sub);info=[]
        for i,(p,r,h) in enumerate(seq):
            t=(seq[min(i+1,len(seq)-1)][0]-seq[max(i-1,0)][0]).normalized()
            if width is None:
                if i==0:l=Z.cross(t) if abs(t.z)<.95 else X.cross(t)
                l=(l-l.dot(t)*t).normalized()
            elif width=='up':
                l=Z.cross(t).normalized()
            else:l=(width-width.dot(t)*t).normalized()
            d=t.cross(l).normalized()
            info.append((p,l,d,t,r,h))
            ring=[b.v(p+r*cos(2*pi*j/n)*l+h*sin(2*pi*j/n)*d) for j in range(n)]
            if i:bridge(b,prev,ring,m,not flat)
            else:b.f(reversed(ring),m,False)
            prev=ring
        b.f(prev,m,False)
        return info
    def horn(b,m,base,mid,end,r,n=8):
        strand(b,m,[(*base,r),(*mid,r*.55),(*end,max(.003,r*.026))],n,2)
    def shield(b,m,p,across,aft,normal,w,h,rise):
        # Overlapping nacre scutes: bevel ring, long keel, rounded shoulder.
        if across.cross(aft).dot(normal)<0:across=-across
        normal=normal.normalized()
        outer=[(-.99,-.09,-.24),(-.57,-.70,-.48),(.57,-.70,-.48),(.99,-.09,-.24),(.71,.51,.07),(0,1.07,.21),(-.71,.51,.07)]
        vertices=[p+x*w*across+y*h*aft+z*rise*normal for x,y,z in outer]
        ids=[b.v(v) for v in vertices]
        tip=p+.932*rise*normal+.28*h*aft
        top=b.v(tip);low=b.v(p-.78*rise*normal)
        if w>.087:
            crown=[b.v(v.lerp(tip,.26)+normal*(rise*(.29 if i!=5 else .12))) for i,v in enumerate(vertices)]
            bridge(b,ids,crown,m,True)
        else:crown=ids
        for j,u in enumerate(ids):
            k=(j+1)%len(ids)
            b.f((crown[j],crown[k],top),m,True)
            b.f((ids[k],u,low),m,False)
    body=Part('Dragon_Body')
    line=[(6.15,3.0,2.96,.025),(6.47,3.85,2.27,.14),(6.62,5.46,1.48,.22),(6.20,6.75,1.04,.305),(4.96,7.71,.96,.38),(3.28,7.87,.98,.47),(1.68,7.16,1.05,.57),(.66,5.95,1.14,.65),(.24,4.46,1.62,.79),(.04,3.16,2.02,1.04,.88),(0,1.94,2.32,1.29,1.16),(0,.63,2.32,1.34,1.23),(.0,-.55,2.54,1.52,1.45),(.0,-1.42,2.80,1.37,1.36),(-.14,-2.11,3.20,1.05,1.07),(-.12,-2.68,3.95,.88,.97),(-.02,-2.91,4.82,.743,.839),(-.14,-3.05,5.61,.685,.765),(-.52,-3.38,6.15,.625,.72),(-1.05,-3.86,6.35,.612,.623),(-1.52,-4.31,6.32,.535,.53)]
    spine=strand(body,'Mantle',line,24,6,'up')
    armor=Part('Dragon_Scales')
    for i in range(3,len(spine)-2,2):
        p,l,d,t,r,h=spine[i]
        unit=(spine[i+1][0]-spine[i-1][0]).length
        N=10 if r<.32 else 14 if r<.82 else 20
        for j in range(N):
            a=2*pi*(j+(.51 if i%4==1 else 0))/N
            n=(l*cos(a)/r+d*sin(a)/h).normalized()
            tang=(-l*r*sin(a)+d*h*cos(a))
            loc=p+l*r*cos(a)+d*h*sin(a)
            m='Frost' if sin(a)<-.62 else (('Argent','Steel','Argent','Argent')[(j+i//2)%4])
            shield(armor,m,loc,tang.normalized(),-t,n,(4.0+.14*sin(i+j))*tang.length/N,unit*(.925+.055*cos(11*i+3*j)),.084*r+.007)
    for i in range(4,len(spine)-4,4):
        p,l,d,t,r,h=spine[i]
        loc=p+d*(h*.98)
        length=(.26+.39*r+(.49 if i>80 else 0))*(.95+.152*sin(i*1.75))
        horn(armor,'Horn',loc,loc+length*(.57*d-.33*t),loc+length*(.89*d-.98*t),.155*r+.032)
        if i<50 or i>80:
            for s in (-1,1):
                v=.69*d+.72*s*l
                a=p+d*h*.69+l*r*.72*s
                horn(armor,'Frost',a,a+length*(v*.29-.32*t),a+length*(v*.42-.86*t),.122*r+.02)
    body.end();armor.end()
    # Embossed cheek shields and swept paired horns. Local head frame +Y is aft.
    O=V((-1.57,-4.31,6.31))
    F=V((-.67,-.73,-.106)).normalized()
    R=Z.cross(F).normalized(); U=F.cross(R)
    def headpos(x,f,h):
        return O+R*x+F*f+U*h
    def hr(b,m,keys,n=14,sub=3):
        return strand(b,m,[(*headpos(x,f,h),*rs) for x,f,h,*rs in keys],n,sub,R)
    head=Part('Dragon_Head',O)
    hr(head,'Argent',[(0,-.64,.01,.34,.37),(0,-.28,.04,.74,.66),(0,.26,.04,.84,.72),(0,.77,.03,.735,.52),(0,1.12,-.009,.613,.398),(0,1.63,-.061,.566,.358),(0,1.93,-.033,.50,.34),(0,2.102,-.102,.38,.254),(0,2.208,-.139,.178,.157),(0,2.231,-.149,.052,.062)],20)
    hr(head,'Ink',[(0,.24,-.32,.56,.161),(0,.67,-.323,.667,.149),(0,.996,-.397,.599,.119),(0,1.51,-.416,.526,.088),(0,1.93,-.354,.476,.064),(0,2.107,-.347,.31,.041),(0,2.164,-.329,.114,.026)])
    hr(head,'Steel',[(0,-.141,-.314,.52,.266),(0,.34,-.444,.732,.402),(0,.856,-.557,.624,.305),(0,1.298,-.574,.571,.192),(0,1.714,-.57,.518,.185),(0,2.037,-.487,.386,.136),(0,2.129,-.439,.19,.09),(0,2.166,-.416,.081,.045)],18)
    hr(head,'Frost',[(0,.517,-.72,.462,.16),(0,1.077,-.772,.397,.146),(0,1.47,-.717,.291,.134),(0,1.961,-.584,.224,.119),(0,2.113,-.511,.096,.058)])
    hr(head,'Frost',[(0,-.28,.59,.26,.15),(0,.34,.68,.27,.135),(0,.87,.475,.19,.115),(0,1.49,.18,.114,.069),(0,1.84,.179,.053,.022)])
    eyes=Part('Dragon_Eyes',O)
    for s in (-1,1):
        def hh(m,keys,n=12,sub=3):
            return hr(head,m,[(x*s,f,h,*r) for x,f,h,*r in keys],n,sub)
        # Inclined brow, nose, cheekbones and paired naris.
        hh('Steel',[(.54,-.51,.15,.18,.14),(.735,-.05,.09,.192,.26),(.71,.46,.02,.17,.235),(.53,.95,-.01,.129,.091)])
        hh('Frost',[(.83,-.55,.57,.03),(.67,.04,.51,.145),(.664,.435,.338,.218),(.684,.765,.202,.15),(.539,1.27,.128,.074)])
        hh('Argent',[(.56,.86,-.208,.098),(.773,.3,-.205,.233),(.87,-.29,-.06,.154),(1.165,-1.445,.39,.006)])
        hh('Horn',[(.408,-.018,.455,.259),(.579,-.43,.77,.235),(.765,-.976,.937,.156),(.879,-1.4,1.146,.083),(.921,-1.74,1.55,.005)],12,4)
        hh('Ivory',[(.869,-1.38,1.143,.092),(.903,-1.58,1.332,.081),(.922,-1.75,1.566,.007)])
        hh('Steel',[(.42,-.23,.443,.296),(.553,-.408,.706,.246),(.60,-.507,.818,.202)])
        for i in range(4):
            off=.15*i
            hh('Frost',[(.64,.042,-.064-off,.132),(.96,-.34,-.084-off*1.16,.112),(1.214-.096*i,-.95+.10*i,.075-off*1.48,.004)],9)
        hh('Horn',[(.317,1.17,-.76,.102),(.318,.97,-1.014,.064),(.259,.649,-1.258,.004)],8)
        hh('Frost',[(.49,1.759,-.464,.075),(.562,1.256,-.534,.095),(.646,.726,-.539,.121),(.779,.213,-.425,.178),(.855,-.61,-.431,.011)],9)
        hh('Argent',[(.437,2.011,-.192,.077),(.547,1.693,-.149,.098),(.552,1.348,-.057,.101),(.644,1.033,.006,.067)],9)
        for j in range(5):
            p=headpos(s*(.805-.034*j),.261-.11*j,.189-.124*j)
            shield(head,['Argent','Steel','Frost'][j%3],p,U,-F+.286*s*R,s*R,.129,.412,.098)
        for j in range(5):
            pt=headpos(s*(.178+.065*sin(2*j)),.07+j*.205,.683-.036*j-.008*j*j)
            shield(head,'Argent',pt,R,-F+.3*s*R,U,.147,.213,.081)
        for j in range(5):
            ff=1.011+j*.207; q=.578-.025*j
            z=-.341+.024*max(0,j-2)
            hh('Ivory',[(q,ff,z,.033),(q-.021,ff-.01,z-.082,.024),(q-.035,ff-.036,z-.123-.022*cos(j*2.),.003)],7,1)
        # Orient the eyelids to face outward and forward; pupil is a real slit.
        normal=(s*R*.83+F*.55+.134*U).normalized()
        side=U.cross(normal).normalized()
        v=normal.cross(side)
        ep=headpos(s*.726,.717,.087)
        for k,w,deep,h,dist in [('Ink',.248,.076,.138,.018),('Amber',.132,.057,.085,.061),('Ink',.023,.014,.084,.115)]:
            orb(eyes,k,ep+normal*dist,(w,h,deep),14,8,(side,v,normal))
        orb(eyes,'Frost',ep+normal*.109+v*.044+side*.038,(.013,.013,.013),8,5)
        # Raised eyelid rim and lower orbital fold, shielding the pupil.
        for hsign in (-1,1):
            rim=[]
            for k in range(9):
                r=k/4-1
                loc=ep+side*.201*r+v*(hsign*(.029+.065*(1-r*r))-.033*s*r)+normal*(.115-.075*r*r)
                rim.append((*loc,.022+.013*(1-r*r)))
            strand(head,'Steel' if hsign<0 else 'Mantle',rim,7,1)
        naris=headpos(s*.35,1.942,.178)
        n=(s*R*.62+F*.34+U*.73).normalized();a=U.cross(n).normalized()
        orb(head,'Steel',naris,(.163,.106,.064),12,6,(a,n.cross(a),n))
        orb(head,'Ink',naris+n*.061,(.105,.058,.017),12,6,(a,n.cross(a),n))
        hh('Ivory',[(.396,1.705,.149,.091),(.389,1.723,.339,.064),(.367,1.596,.452,.005)],8)
    for i in range(4):
        base=headpos(0,.25-i*.27,.60-i*.018)
        horn(head,'Frost',base,base-.19*F+.24*U,base-.456*F+(.33+.055*i)*U,.143,9)
    head.end();eyes.end()
    # Front limbs: back-set elbows and weight-bearing wrists; hind hocks bend the other way.
    for s in (-1,1):
        for fore in (True,False):
            tag=('Front' if fore else 'Rear')+('_L' if s<0 else '_R')
            b=Part('Dragon_'+tag)
            if fore:
                bones=[(.88,-1.18,2.89,.59),(1.29,-1.24,2.52,.591),(1.60,-.862,1.81,.427),(1.65,-1.4,1.4,.411),(1.71,-2.19,.71,.262),(1.78,-2.31,.382,.273)]
            else:
                bones=[(.69,1.73,2.33,.71),(1.31,1.75,2.05,.82),(1.74,1.02,1.58,.58),(1.999,1.654,1.18,.45),(2.05,2.50,.757,.308),(2.17,2.059,.32,.266)]
            off=.19*s
            pts=[(s*x,y+off,z-(.07 if fore else .008)*max(0,j-3)/2,r) for j,(x,y,z,r) in enumerate(bones)]
            strand(b,'Argent',pts,14,3)
            for j in (1,2,4):
                p=V(pts[j][:3]);r=pts[j][-1];out=s*X*.83-Y*.28+Z*.35
                shield(b,'Frost',p+r*out,Y,-Z,s*X,.93*r,.99*r,.26*r)
                if j in (2,4):
                    horn(b,'Horn',p+.40*r*Y,p+1.2*r*Y+.16*Z,p+1.78*r*Y+.55*Z,.34*r)
            for j in range(4):
                a=V(pts[2][:3]);c=V(pts[4][:3]);p=a.lerp(c,j/4)
                p+=V((s*.23,-.26,.03))
                shield(b,('Steel','Frost')[j%2],p,X,(c-a).normalized(),V((s*.36,-.94,.05)),.31,.28,.114)
            paw=V(pts[-1][:3])+V((0,-.238,-.045))
            orb(b,'Steel',paw,(.571,.59,.267),14)
            for k in range(3):
                p=paw+V((s*.066,-.06-.138*k,.228-.023*k))
                shield(b,'Argent',p,X,-Y,Z,.364-k*.037,.159,.072)
            for j in (-1.5,-.5,.5,1.5):
                p=paw+V((j*.191,-.191,-.065))
                v=V((.214*j+s*.115,-1,0)).normalized()
                length=.748-.122*abs(j)
                strand(b,'Argent',[(*p,.186),(*(p+.251*v+.036*Z),.182),(*(p+.421*v-.009*Z),.164),(*(p+length*v-Z*.019),.133)],9,2)
                # Compressed digital pad takes the load; the curved talon clears the ground.
                pad=p+.392*v-.085*Z
                orb(b,'Mantle',pad,(.147,.231,.117),8,5,(v.cross(Z),v,Z))
                for k in range(2):
                    shield(b,'Frost',p+v*(.275+.169*k)+Z*.144,X,v,Z,.136,.14,.046)
                horn(b,'Horn',p+length*v-.002*Z,p+v*(length+.193)-.051*Z,p+v*(length+.363)-.194*Z,.129)
            # Broad footprint on the perch, not a single vertex contact.
            b.verts=[(x,y,max(0,z-.014*max(0.,1-z/.13))) for x,y,z in b.verts]
            b.end()
    # Hand-shaped wings with a vaulted membrane, edge piping and radiating veins.
    for s in (-1,1):
        W=V((s*5.04,-.84,8.22+s*.31))
        base=V((s*1,-.92,3.28))
        b=Part("Dragon_Wing_"+('L' if s<0 else 'R'),base)
        def wp(x,y,z):
            return V((x*s,y+s*(x*.04),z+s*x*.055))
        elbow=wp(2.91,1.22,5.09)
        strand(b,'Steel',[(*base,.55),(*wp(1.97,-.18,4.01),.47),(*elbow,.35),(*wp(3.68,.307,6.46),.274),(*W,.229)],13,4)
        for k in range(7):
            a=elbow.lerp(W,.085+.127*k)
            shield(b,'Frost',a+V((-.109*s,-.205,.038)),V((.65*s,0,-.50)),(elbow-W).normalized(),-Y,.33-.015*k,.411,.15)
        horn(b,'Ivory',W,W+V((-.13*s,-.29,.58)),W+V((-.49*s,-.63,.977)),.194)
        fingers=[(wp(8.32,-.58,8.37),wp(10.77,1.36,6.76)),
                 (wp(7.54,1.64,7.18),wp(9.84,4.02,4.02)),
                 (wp(6.01,2.19,5.83),wp(7.62,5.67,2.61)),
                 (wp(4.58,2.77,5.04),wp(5.12,5.25,1.67)),
                 (wp(3.41,2.64,4.61),wp(2.93,4.29,1.49)),
                 (elbow,wp(.84,1.91,2.43))]
        def ray(k,t):
            c,E=fingers[k]
            if k==5:
                if t<.55:return W.lerp(c,t/.55)
                return c.lerp(E,(t-.55)/.45)
            return W*(1-t)**2+2*t*(1-t)*c+E*t*t
        def wing(k,t,u):
            arch=sin(pi*u)
            frac=t*(1-.119*arch*t**4*(1+.12*sin(4*k+u*4.1)))
            p=ray(k,frac).lerp(ray(k+1,frac),u)
            return p+(arch*(.36+.077*cos(k))*sin(pi*frac)+(.083*sin(3*pi*u)+.021*sin(6*pi*u)*sin(7*frac))*frac)*V((s*.28,-.52,-.69))
        for k in range(5):
            # Fan apex plus quads: no collapsed ring at the wrist.
            first=b.v(W);b.wing_uv[first]=(.5,0.)
            for a in range(1,17):
                ring=[b.v(wing(k,a/16,c/10)) for c in range(11)]
                for c,vi in enumerate(ring):b.wing_uv[vi]=(c/10 if k%2==0 else 1-c/10,a/16)
                for c in range(10):
                    ids=(first,ring[c],ring[c+1]) if a==1 else (prev[c],ring[c],ring[c+1],prev[c+1])
                    b.f(ids if s>0 else reversed(ids),'Sail')
                prev=ring
            strand(b,'Steel',[(*wing(k,1,j/12),.031) for j in range(13)],7,1)
            for u in (.31,.67):
                strand(b,'Mantle',[(*wing(k,t/10,u+.022*sin(k*1.272+t*.41)),.005+(10-t)*.0009) for t in range(3,11)],5,1)
        for k,(_,end) in enumerate(fingers):
            strand(b,'Steel' if k>0 else 'Argent',[(*ray(k,j/20),(.139 if k==0 else .071)*(1-j/23)+.025) for j in range(21)],9,1)
            if k<5:
                out=(end-ray(k,.9)).normalized()
                horn(b,'Ivory',end-out*.09,end+.22*out,end+.35*out-.12*Z,.058)
        for j in range(5):
            p=ray(0,.12+.13*j)
            horn(b,'Frost',p,p+V((.113*s,.025,.25)),p+V((.34*s,.164,.46-.041*j)),.09)
        b.end()
    return root

