"""Frostscale Keep: layered gneiss cliffs, snow, timberline and an animated glacial sound.
Blender metres Z up; the approach is from -Y. Call build_landscape() once.
The exposed ridge, talus, saddle, caldera and fir stands are independently editable.
"""
import bpy
from math import sin, cos, pi, exp, sqrt, atan2, tau
from random import Random

def build_landscape():
    rng = Random(7819)
    U = rng.uniform
    col = bpy.data.collections.new('Frostscale | Fjord')
    bpy.context.scene.collection.children.link(col)
    made = []
    mats = {}
    # Linear-light albedos; small-scale spatial variation is baked into mesh colours.
    def blend(a,b,w): return tuple(x+(y-x)*w for x,y in zip(a,b))
    def tone(c,q): return tuple(min(1.,max(0.,i*q)) for i in c)
    def mat(name,rgb,grain=.86,paint=True):
        m=bpy.data.materials.new(name)
        m.use_nodes=True
        tree=m.node_tree
        bs=next(n for n in tree.nodes if n.type=='BSDF_PRINCIPLED')
        bs.inputs['Roughness'].default_value=grain
        m.diffuse_color=(*rgb,1.)
        bs.inputs['Base Color'].default_value=(*rgb,1.)
        if paint:
            a=tree.nodes.new("ShaderNodeVertexColor")
            a.layer_name="Tint"; a.location=(-360,280)
            tree.links.new(a.outputs['Color'],bs.inputs['Base Color'])
        mats[name]=m
        return m
    slate=(.105,.137,.171)
    quartz=(.238,.275,.308)
    snow=(.72,.82,.91)
    dark=(.030,.047,.064)
    spruce=(.018,.067,.069)
    drift=(.495,.631,.68)
    rock_mat=mat('Gneiss | iron seams',slate)
    fir_mat=mat('Spruce | winter canopy',spruce)
    far_mat=mat('Massif | glacial cirques',quartz)
    ice_mat=mat('Pack ice | wind blown',drift,.46)
    class Batch:
        def __init__(self):
            self.v=[]; self.c=[]; self.f=[]
        def point(self,p,c):
            self.v.append(p); self.c.append((*c,1.))
            return len(self.v)-1
        def fan(self,r,i,top=True):
            for j,a in enumerate(r):
                b=r[(j+1)%len(r)]
                self.f.append((a,b,i) if top else (b,a,i))
        def join(self,lo,hi):
            for j,a in enumerate(lo):
                k=(j+1)%len(lo)
                self.f.extend([(a,lo[k],hi[k]), (a,hi[k],hi[j])])
        def finish(self,name,m,paint=True,smooth=False):
            me=bpy.data.meshes.new(name)
            me.from_pydata(self.v,[],self.f)
            me.update(calc_edges=True)
            ob=bpy.data.objects.new(name,me); col.objects.link(ob)
            ob.data.materials.append(m)
            if paint:
                a=me.color_attributes.new(name='Tint',type='BYTE_COLOR',domain='POINT')
                a.data.foreach_set("color",[x for c in self.c for x in c])
                me.color_attributes.active_color_index=0
            if smooth: me.polygons.foreach_set('use_smooth',[True]*len(self.f))
            if m in (rock_mat,far_mat):
                tiles=7.85 if m==rock_mat else 24.
                tex=me.uv_layers.new(name='Schist UV')
                coords=[]
                for f in me.polygons:
                    n=f.normal
                    sel=2 if abs(n.z)>.72 else 1 if abs(n.y)>abs(n.x) else 0
                    for loop in f.loop_indices:
                        x,y,z=self.v[me.loops[loop].vertex_index]
                        u,v=((x,y) if sel==2 else (x,z+.144*x) if sel==1 else (y,z-.079*y))
                        coords.extend((u/tiles,v/tiles))
                tex.data.foreach_set('uv',coords)
            made.append(ob)
            return ob
    # Packed tangent-space relief. This is real glTF PBR data, not a procedural
    # Blender-only shader. Periodic fields wrap exactly at the texture boundary.
    import numpy as np
    N=384; Y,X=np.mgrid[0:N,0:N]/N
    field=np.random.default_rng(19878)
    def periodic(x,y,nx,ny):
        tab=field.uniform(-1,1,(ny,nx))
        u=x*nx; v=y*ny
        i=np.floor(u).astype('i'); j=np.floor(v).astype('i')
        u-=i; v-=j; u=u*u*(3-2*u); v=v*v*(3-2*v)
        a=tab[j%ny,i%nx]*(1-u)+tab[j%ny,(i+1)%nx]*u
        b=tab[(j+1)%ny,i%nx]*(1-u)+tab[(j+1)%ny,(i+1)%nx]*u
        return a+(b-a)*v
    bend=.042*periodic(X,Y,3,3)+.012*periodic(X,Y,9,6)+.004*periodic(X,Y,20,15)
    D=Y+bend
    ht=sum(amp*periodic(X,D,nx,ny) for nx,ny,amp in [(7,17,2.3),(12,39,1.8),(34,92,1.1),(94,162,.57),(218,246,.26)])
    ht-=1.3*np.exp(-abs(periodic(X,D,9,24))*20)+.89*np.exp(-abs(periodic(X,D,21,7))*22)
    ht+=field.standard_normal((N,N))*.077
    dx=(np.roll(ht,1,axis=1)-np.roll(ht,-1,axis=1))*.36
    dy=(np.roll(ht,1,axis=0)-np.roll(ht,-1,axis=0))*.36
    nrm=np.sqrt(1+dx**2+dy**2)
    rgba=np.stack([.5+.5*dx/nrm,.5+.5*dy/nrm,.5+.5/nrm,np.ones_like(dx)],axis=-1)
    img=bpy.data.images.new('Frostscale_Schist_Microrelief',width=N,height=N,alpha=False)
    img.colorspace_settings.name='Non-Color'
    img.pixels.foreach_set(rgba.astype('f').ravel())
    img.update(); img.pack()
    for material,strength in ((rock_mat,.77),(far_mat,.26)):
        nodes=material.node_tree.nodes; link=material.node_tree.links.new
        tn=nodes.new('ShaderNodeTexImage');tn.image=img; tn.location=(-820,-110)
        nm=nodes.new('ShaderNodeNormalMap'); nm.inputs['Strength'].default_value=strength; nm.location=(-510,-110)
        link(tn.outputs[0],nm.inputs['Color'])
        link(nm.outputs[0],next(n for n in nodes if n.type=='BSDF_PRINCIPLED').inputs['Normal'])
    # Dimensionless terrain noise, deterministic across rebuilds.
    from math import floor
    R0=Random(2913); table=[R0.uniform(-1,1) for _ in range(65536)]
    def M(q): return min(1.,max(0.,q))
    def S(q):
        t=M(q)
        return t*t*(3-2*t)
    def noise(x,y):
        i=floor(x); j=floor(y); a=S(x-i); b=S(y-j)
        k=(i&255)+256*(j&255); j1=(k+256)&65535
        return ((1-a)*table[k]+a*table[(k+1)&65535])*(1-b)+((1-a)*table[j1]+a*table[(j1+1)&65535])*b
    def warp(x,y):
        return 1.8*noise(x*.173,y*.174)+.86*noise(x*.43,y*.46)+.28*noise(x*1.5,y*1.5)
    def geom(x,y):
        a=warp(x,y); b=warp(.64*x-1.34,1.17*y+14.1)
        # Keep wall buttresses have stone below them; scour out the bridge channel.
        coast=max(-x-15.85,x-14.67,-y-10.6,y-15.56)
        shoulder=max(0.,coast)
        erosion=max(0,shoulder-(.97+.81*a+.46*b)*S(shoulder/1.6))
        ramp=7.98-erosion*1.96-2.75*S((erosion-1.1)/.85)
        if abs(x)<4.45 and y<-10.75: ramp=min(ramp,7.98+(y+10.75)*4.)
        # A tapering bed of dark slate runs out from beneath the east terrace.
        # Its strike bends along the flooded channel; hard seams make short
        # asymmetric ribs rather than a flat-topped projection above the walls.
        u=x-16.64
        v=y-6.+.22*u
        reach=max(0.,u)
        end=max(0.,abs(v)-3.80-.16*reach)
        d=reach+.85*end
        edge=.75*a+.58*b+.47*noise(.19*x,.25*y)
        slope=.78*d+.12*max(0.,reach-4.)**1.27
        bench=1.52*S((d-.82+.24*b)/1.62)+1.07*S((d-6.2+.44*a)/1.9)
        ridge=7.98-slope-bench+S(d/1.48)*edge
        # Two subordinate spurs break the waterline to the north and south.
        spur=5.34-.72*abs(u+1.)-.98*abs(y+1.8+.43*u)+.85*a+.43*b
        spur2=4.2-.60*abs(u)-1.17*abs(y-13.45+.09*u)+.66*b+.59*a
        crest=max(ridge,spur,spur2) if x>=11 else -11.
        if x>16.25: crest=min(7.98-.58*reach,crest)
        if x<16.72 and x>=12. and 3.25<y<9.75: ramp=7.98
        # The coping and walk belong to castle.py, 2 cm above this foundation.
        out=max(crest,ramp)
        out+=M((7.93-out)*1.69)*(.23*noise(x*1.62,y*1.34)+.09*b)
        if x<16.72 and -15.36<x and -9.95<=y<=15.12:
            if x<14.34 or 3.25<y<9.75: out=7.98
        return max(-8.1,min(out,7.98))
    def shade(x,y,z,nz):
        # Snow settles in pockets, on inclined shelves and on the windward side
        # of the crest. The undercuts and the splash zone stay dark.
        n1=noise(.37*x+.23*z,.43*y-.25*z); n2=noise(x*1.3,y*1.3)
        t=z+.164*x-.09*y+.29*n1
        layers=.66+.25*noise(.21*x+.13*y,t*1.82)+.17*noise(.98*x,t*5.14)
        layers*=.73+.27*nz+.20*noise(.84*x,.87*y)
        c=tone(blend(slate,(.235,.198,.182),.36+.23*n2),layers*(.57+.57*S((z+4)/4.1)))
        ice=S((nz-.44)*2.3+n1*.98+n2*.37-.23)
        return blend(c,tone(snow,.71+.18*n1+.105*n2+.04*nz),ice)
    b=Batch()
    # A single welded irregular sample grid. Remove the submerged skirts and
    # invisible plateau core, keeping a live rim underneath the stone apron.
    nx,ny=147,112; grid={}; heights={}
    for j in range(ny+1):
        for i in range(nx+1):
            x=-26+i*.5+U(-.138,.138); y=-20+j*.5+U(-.138,.138)
            heights[i,j]=(x,y,geom(x,y))
    for (i,j),(x,y,z) in heights.items():
        if (i==0 or i==nx or j==0 or j==ny): z=min(-7.5,z)
        dzx=heights.get((i+1,j),(0,0,z))[2]-heights.get((i-1,j),(0,0,z))[2]
        dzy=heights.get((i,j+1),(0,0,z))[2]-heights.get((i,j-1),(0,0,z))[2]
        nz=1/sqrt(1+dzx*dzx+dzy*dzy)
        grid[i,j]=b.point((x,y,z),shade(x,y,z,nz))
        if i and j:
            a,b1,c,d=grid[i-1,j-1],grid[i,j-1],grid[i,j],grid[i-1,j]
            if max(b.v[k][2] for k in (a,b1,c,d)) < -5.8: continue
            if abs(b.v[a][2]-z)<abs(b.v[b1][2]-b.v[d][2]): b.f.extend(((a,b1,c),(a,c,d)))
            else:b.f.extend(((a,b1,d),(b1,c,d)))
    ridge=b.finish('FjordBedrock',rock_mat,smooth=True)
    ridge['foundation']='East walk | 7.98 m, weathered slate descending to the sound'
    # The path approaches over a cut in the southern mountainside.
    b=Batch()
    def southern(x,y):
        m=warp(x,y)
        ledge=max(0.,y+27.03,abs(x)-8.6-m*.78)
        a=7.98-ledge*(2.03+S((4.48-abs(x))/2)*1.48)
        if y<-34: a+=S((-34-y)/12.)*(.8*m-.56)
        if y<-49: a-=(-49-y)*1.44
        if y<-28: a+=S((abs(x)-2.65)/2.98)*(.56*m+.17*noise(x,y))
        return max(-8,a)
    nx=68
    for j in range(77):
        for i in range(nx+1):
            x=(i-34)*.48+U(-.08,.08); y=-57+j*.50+U(-.07,.07)
            z=southern(x,y)
            c=shade(x,y,z,M(1.-max(0,z-8.5)))
            c=blend((.235,.214,.195),c,S((abs(x)-1.76+noise(x*.78,y)*.76)/1.4))
            a=b.point((x,y,z),c)
            if i and j: b.f.extend([(a-nx-2,a-nx-1,a),(a-nx-2,a,a-1)])
    b.finish('SouthApproach',rock_mat,smooth=True)
    # Stratified plate outcrops with broken, tilted edges and snow drift lips.
    b=Batch()
    def strata(x,y,z,r,d,h,a,cap):
        u,v=cos(a),sin(a)
        pts=[(-.88,-.65),(-.31,-1.),(.74,-.86),(1.,-.43),(.92,.54),(.37,.86),(-.52,1.),(-1.,.22)]
        pts=[(dx*r*U(.84,1.18),dy*d*U(.81,1.24)) for dx,dy in pts]
        c=blend(slate,(.186,.156,.142),U(.13,.73)); prev=None
        kx,ky=U(-.2,.28)*r,U(-.27,.28)*d
        for j,(s,q,k) in enumerate(((1.16,0.,.36),(1.,.61,.78),(.91,.81,1.01),(.75,1.,1.24))):
            ring=[]
            for p,l in pts:
                xx=x+(u*p-v*l)*s+kx*q
                yy=y+(v*p+u*l)*s+ky*q
                zz=z+h*q+min(.28*h,max(-.24*h,.18*p+.07*l))*q
                cc=tone(c,k*U(.74,1.23))
                if j==3 and cap: cc=blend(cc,snow,U(.35,.88))
                ring.append(b.point((xx,yy,zz),cc))
            if prev:b.join(prev,ring)
            else:b.fan(ring,b.point((x,y,z),dark),False)
            prev=ring
        b.fan(prev,b.point((x+kx,y+ky,z+h*1.023),snow if cap else tone(c,1.1)))
    for attempt in range(800):
        x=U(-23,38); y=U(-16,25)
        if (x<16.9 and x>-15.78 and -10.5<y<15.4) or (abs(x)<5 and y<-9):continue
        if x<18.8 and 1.65<y<11.75 and x>11: continue
        z=geom(x,y)
        if z<-4.15 or z>7.42:continue
        l=U(.31,1.52); w=l*U(.36,.84); h=U(.45,1.29)*l
        # Exposed boulders cluster along strata; fewer protruding pieces on the near wall.
        # Bury most blocks in the parent rock so they read as breaks, not attached pebbles.
        band=sin(x*.866+y*.57)+.62*sin(y*1.53-x*.26)
        if x>13 and y<9:
            if band<.08 or rng.random()<.30: continue
            l*=1.08; w*=.80; h*=.83
        if x<13 and y<3 and rng.random()<.15: l*=1.28
        strata(x,y,z-.69*h,l,w,h,U(.15,.43),band>.47 and rng.random()<.50)
    # A broken low tideline extends the last strata into the channel.
    for i in range(46):
        y=U(-5.,17.); x=U(19.1,27.5)
        z=geom(x,y)
        if not -4.2<z<1.55:continue
        w=U(.16,.67)
        strata(x,y,z-w*.48,w,.55*w,w*.89,.26,rng.random()<.32)
    b.finish('SplitLedges',rock_mat,smooth=False)
    # Sculpted cirques; moving the ridgeline as it rises breaks radial corrugation.
    b=Batch(); m=304
    steps=[(34,-8),(43,-5),(48,-2.5),(53,-.2),(56,1.9),(61,3.6),(65,4.5),(72,5.5),(78,8.7),(86,13),(96,21),(104,16),(115,12),(125,23),(142,34),(155,46),(169,33),(187,27),(211,46),(233,61),(254,39),(279,-6)]
    prev=None; pine_bases=[]
    for j,(rad,h) in enumerate(steps):
        loop=[]
        for i in range(m):
            a=i*tau/m; u,v=cos(a),sin(a)
            mask=1.-.68*exp(-6.5*abs((a-1.5+pi)%tau-pi)**2)
            dist=rad+6*noise(3.26*u,3.26*v)+1.4*noise(11*u,11*v)+.04*rad*noise(5*u-rad*.018,5*v)
            x,y=dist*u,dist*v
            ca,cb=u*3.+rad*.003,v*3.05
            ridge=1.-abs(noise(ca,cb))
            t=.55+.38*ridge+.32*noise(7.4*u+.01*rad,7.4*v)-.22*abs(noise(16*u,16*v+.013*rad))+.12*noise(33*u+rad*.012,33*v)+.05*noise(65*u,65*v)
            z=h*t*mask*(.76+.13*noise(x*.05,y*.05)) if h>0 else h
            z+=.69*noise(x*.23,y*.18)+.29*noise(x*1.28,y*1.22)
            c=blend((.044,.083,.098),(.214,.27,.33),min(.97,.28+.17*noise(x*.084,y*.085)+.019*z))
            frost=S(.48+.37*noise(x*.168,y*.17)+.20*noise(x*.67,y*.67)+.42*noise(x*.036,y*.036))
            c=blend(c,snow,min(.96,S((z-1.56)/22.)*.44+S((z-.15)/7.3)*frost*.66))
            if j in (4,5,6,7) and noise(x*.125,y*.118)>.04 and i%2==j%2 and (y>0 or abs(x)>15):
                pine_bases.append((x,y,z-.24,U(2.,6.3)))
            loop.append(b.point((x,y,z),tone(c,U(.94,1.08))))
        if prev: b.join(loop,prev)
        prev=loop
    b.finish('SilverspineRange',far_mat,smooth=True)
    # Drooping sprays from the trunk, built from tapering folded sheets.
    b=Batch()
    def fir(x,y,z,h,close):
        a=U(0,tau); lean=U(-.046,.046)*h; r=U(.127,.19)*h
        bark=(.072,.048,.038)
        def trunk(f,t):
            return [b.point((x+lean*f+cos(i*tau/5)*t*h,y+sin(i*tau/5)*t*h,z+f*h),bark) for i in range(5)]
        b.join(trunk(-.08,.017),trunk(.96,.004))
        if close:
            for k in range(51):
                f=k/51.; a+=2.40+U(-.33,.33)
                H=.23+.74*f; L=r*(1.-.85*f)*U(.66,1.32)
                u,v=cos(a),sin(a)
                drop=U(.28,.62); snowc=U(.18,.83)
                def p(t,s,d,c):
                    return b.point((x+lean*H+L*(t*u-s*v),y+L*(t*v+s*u),z+h*H+L*(d-drop*t)),c)
                root=p(-.06,0,.0,spruce); mid=p(.43,.01,.062,blend(spruce,snow,snowc))
                end=p(1.,0,-.012,blend(spruce,snow,snowc*.28))
                for sign in (-1,1):
                    wing=p(.41,.31*sign,-.18,tone(spruce,U(.55,1.4)))
                    tip=p(.86,.13*sign,-.18,tone(spruce,U(.41,.90)))
                    tris=((root,mid,wing),(mid,tip,wing),(mid,end,tip))
                    b.f.extend(tris if sign>0 else (q[::-1] for q in tris))
                    for j in range(3):
                        t=.19+j*.23; s=.12-.035*j
                        s1=p(t,.058*sign,.024,blend(spruce,snow,snowc*.86))
                        s2=p(t+.20,.047*sign,-.02,blend(spruce,snow,snowc*.21))
                        s3=p(t+.37,(s+.24-.054*j)*sign,-.31,tone(spruce,.87))
                        b.f.append((s1,s2,s3) if sign>0 else (s1,s3,s2))
        else:
            for j in range(3):
                a+=1.15
                tier=.17+j*.24
                apex=b.point((x+lean*(tier+.33),y,z+h*min(1,tier+.42)),blend(spruce,snow,U(.32,.95)))
                ring=[]
                for i in range(12):
                    u=a+tau*i/12
                    l=r*(1-.29*j)*U(.72,1.22)*(1 if i%2 else .48)
                    ring.append(b.point((x+lean*tier+cos(u)*l,y+sin(u)*l,z+h*(tier+U(-.11,.055))),tone(spruce,U(.42,1.23))))
                b.fan(ring,apex)
    for x,y,z,h in pine_bases: fir(x,y,z,h,False)
    for x,y,h in [(-8.2,-34.9,6.3),(-6.8,-31.1,3.9),(-5.25,-32,2.9),(-7.0,-39,3.6),(-6.1,-42,5.8),(7.1,-33.55,5.45),(8.9,-35.9,4.3),(6.6,-36.45,2.4),(8.8,-40.2,6.25),(5.7,-40.8,4.15),(5.4,-30.5,2.3),(-15,-4,4.25),(-15.38,-5.33,2.65),(-15.35,1.35,5.75),(14.25,-5.7,2.8),(14.1,-4.5,4.52)]:
        z=southern(x,y) if y<-19 else geom(x,y)
        fir(x,y,z-.06,h,True)
    for i in range(114):
        x,y=U(-23,37),U(-15.5,22.5)
        if (-15.6<x<15.9 and -10.2<y<15.3) or (11.5<x<18.9 and 2.2<y<10.8) or abs(x)<5:continue
        z=geom(x,y)
        if -2.5<z<7.5 and noise(x*.22,y*.24)>.08:
            fir(x,y,z-.20,U(1.48,3.15 if x>14 else 4.86),True)
    b.finish('RimeSpruces',fir_mat,smooth=True)
    # Thin ice fragments collect near the shores of the sound.
    b=Batch()
    def stone(x,y,z,wx,wy,h,capped,stony=True):
        n=rng.randrange(5,9)
        a0=U(-.4,.4)
        ed=[(cos(a0+tau*i/n)*wx*U(.76,1.2),sin(a0+tau*i/n)*wy*U(.76,1.2)) for i in range(n)]
        kx,ky=U(-.32,.32)*wx,U(-.3,.3)*wy
        sx,sy=U(-.17,.17),U(-.17,.17)
        C=blend(slate,quartz,U(-.13,.67)) if stony else drift
        cap=blend(drift,snow,U(.36,1)) if capped else tone(C,1.18)
        r0=None
        for t,scale,colour in [(0.,1.14,tone(C,.38)),(.67,.97,tone(C,.8)),(.93,.89,tone(C,1.01)),(1.,.74,cap)]:
            r1=[]
            for dx,dy in ed:
                zz=z+h*t+max(-.17*h,min(.17*h,dx*sx+dy*sy))*t
                r1.append(b.point((x+dx*scale+kx*t,y+dy*scale+ky*t,zz),tone(colour,U(.84,1.1))))
            if r0: b.join(r0,r1)
            else: b.fan(r1,b.point((x,y,z),dark),False)
            r0=r1
        b.fan(r0,b.point((x+kx,y+ky,z+h*1.013),cap))
    for i in range(58):
        a=U(0,tau); r=U(26,43); x,y=r*cos(a),r*sin(a)
        if abs(x)<13 and y<0 or x>15 and -4<y<20: continue
        stone(x,y,-4.44,U(.42,2.05),U(.29,1.15),U(.53,.76),True,False)
    b.finish('DriftIce',ice_mat)
    # Nonuniform spacing puts most wave vertices close to the bridge.
    b=Batch(); n=80
    def wave(x,y,t):
        return -4+.050*sin(x*.56+y*.27+t)+.037*sin(y*.87-x*.36-2*t)+.018*cos(x*1.32+y*.55-3*t)
    def axis(i):
        w=i/n*2-1
        return 41*w+59*w**5
    for j in range(n+1):
        y=axis(j)
        for i in range(n+1):
            x=axis(i); b.point((x,y,wave(x,y,0)),slate)
            if i and j:
                a=j*(n+1)+i
                b.f.extend([(a-n-2,a-n-1,a),(a-n-2,a,a-1)])
    water=b.finish('GlacierWater',mat('GlacierWater',(.024,.114,.147),.23,False),False,True)
    m=water.data; uv=m.uv_layers.new(name='FjordFlow')
    uv.data.foreach_set("uv",[(b.v[l.vertex_index][k]+100.)/200. for l in m.loops for k in (0,1)])
    water.shape_key_add(name="Basis",from_mix=False)
    for k in range(8):
        key=water.shape_key_add(name='Tide_%02d'%k,from_mix=False)
        key.data.foreach_set('co',[v for x,y,z in b.v for v in (x,y,wave(x,y,tau*k/8))])
    water['phase_period_seconds']=12.0
    water['motion']='Tide_00..07 cyclic. Adjacent targets interpolate with weights 1-frac and frac at time*8/12.'
    return made



