"""Original procedural botanical target, 3-D fracture and keyframed wet debris.
All meshes, materials and motion are generated here; no imported assets.
"""
import bpy, bmesh, math, random
from mathutils import Vector, Quaternion, Euler
from math import sin, cos, pi, sqrt

CENTER=Vector((15.6,0,-.02))
RAD=Vector((.41,.41,.42))
TABLE=-.44

def build_watermelon(H=None):
    rng=random.Random(846791)
    col=bpy.data.collections.new('09_Watermelon_Target_And_Chunks')
    bpy.context.scene.collection.children.link(col)
    def obj(name,mesh):
        o=bpy.data.objects.new(name,mesh); col.objects.link(o); return o
    def mat(name,color,rough=.3,coat=.0,sub=.0):
        m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
        p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1)
        p.inputs['Roughness'].default_value=rough;p.inputs['Coat Weight'].default_value=coat
        p.inputs['Subsurface Weight'].default_value=sub
        return m,p,m.node_tree.nodes,m.node_tree.links
    rind,p,n,l=mat('Mat_WatermelonOuterRind',(.23,.35,.03),.3,.35)
    uv=n.new('ShaderNodeUVMap');uv.uv_map='RindUV'
    sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs['UV'],sep.inputs[0])
    noise=n.new('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=9;noise.inputs['Detail'].default_value=3
    l.new(uv.outputs['UV'],noise.inputs[0])
    mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.016;l.new(noise.outputs['Fac'],mul.inputs[0])
    add=n.new('ShaderNodeMath');add.operation='ADD';l.new(sep.outputs['X'],add.inputs[0]);l.new(mul.outputs[0],add.inputs[1])
    wav=n.new('ShaderNodeMath');wav.operation='MULTIPLY';wav.inputs[1].default_value=14*2*pi;l.new(add.outputs[0],wav.inputs[0])
    sn=n.new('ShaderNodeMath');sn.operation='SINE';l.new(wav.outputs[0],sn.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i,(at,clr) in enumerate([(0,(.25,.39,.055,1)),(.50,(.32,.44,.072,1)),(.72,(.032,.1,.012,1)),(.90,(.012,.038,.006,1))]):
        e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(at);e.position=at;e.color=clr
    l.new(sn.outputs[0],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
    fine=n.new('ShaderNodeTexNoise');fine.inputs['Scale'].default_value=230;fine.inputs['Detail'].default_value=2
    l.new(uv.outputs['UV'],fine.inputs[0]);b=n.new('ShaderNodeBump');b.inputs['Strength'].default_value=.18;b.inputs['Distance'].default_value=.004
    l.new(fine.outputs['Fac'],b.inputs['Height']);l.new(b.outputs[0],p.inputs['Normal'])
    flesh,p,n,l=mat('Mat_WatermelonCutInterior',(.47,.009,.024),.22,.64,.1)
    p.inputs['Coat Roughness'].default_value=.08;p.inputs['Coat IOR'].default_value=1.34
    uv=n.new('ShaderNodeUVMap');uv.uv_map='MelonUV';sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs[0],sep.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements.remove(ramp.color_ramp.elements[1])
    for i,(at,clr) in enumerate([(0,(.19,.002,.008,1)),(.45,(.43,.009,.018,1)),(.83,(.34,.004,.012,1)),(.885,(.75,.24,.20,1)),(.935,(.85,.84,.51,1)),(.985,(.32,.48,.075,1)),(1,(.1,.2,.02,1))]):
        e=ramp.color_ramp.elements[0] if i==0 else ramp.color_ramp.elements.new(at);e.position=at;e.color=clr
    l.new(sep.outputs['Y'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Base Color'])
    tex=n.new('ShaderNodeTexVoronoi');tex.inputs['Scale'].default_value=118
    bump=n.new('ShaderNodeBump');bump.inputs['Strength'].default_value=.42;bump.inputs['Distance'].default_value=.009
    l.new(tex.outputs['Distance'],bump.inputs['Height']);l.new(bump.outputs[0],p.inputs['Normal'])
    pulp,pp,nn,ll=mat('Mat_WatermelonCrimsonFlesh',(.32,.003,.009),.22,.64,.1)
    tx=nn.new('ShaderNodeTexVoronoi');tx.inputs['Scale'].default_value=118
    bu=nn.new('ShaderNodeBump');bu.inputs['Strength'].default_value=.42;bu.inputs['Distance'].default_value=.012
    ll.new(tx.outputs['Distance'],bu.inputs['Height']);ll.new(bu.outputs[0],pp.inputs['Normal'])
    seedmat,_,_,_=mat('Mat_WatermelonSeed',(.007,.003,.0015),.19,.9)
    juice,jp,jn,jl=mat('Mat_WatermelonJuice',(.4,.005,.015),.15,.75)
    jp.inputs['Transmission Weight'].default_value=.22;jp.inputs['IOR'].default_value=1.34
    stemmat,_,_,_=mat('Mat_WatermelonStem',(.045,.095,.012),.47,.05)
    def warp_offset_3d(p):
        x,y,z=p
        return Vector((.015*sin(3*y+2*z)+.006*sin(7*z-3*y),.015*sin(3*z+2*x)+.006*sin(7*x-3*z),.015*sin(3*x+2*y)+.006*sin(7*y-3*x)))
    def warp_fwd_3d(p):return p+warp_offset_3d(p)
    def warp_inv_3d(q):
        p=q.copy()
        for _ in range(8):p=q-warp_offset_3d(p)
        return p
    def frac(p):return sqrt(sum((p[i]/RAD[i])**2 for i in range(3)))
    def mk_uv(mesh,global_coords):
        ru=mesh.uv_layers.new(name='RindUV');fu=mesh.uv_layers.new(name='MelonUV')
        for poly in mesh.polygons:
            us=[]
            for li in poly.loop_indices:
                p=global_coords[mesh.loops[li].vertex_index]
                a=math.atan2(p.y,p.x);u=(a/(2*pi)+.75)%1
                v=math.acos(max(-1,min(1,p.z/RAD.z)))/pi
                us.append((li,u,v,frac(p)))
            wrap=bool(us and max(t[1] for t in us)-min(t[1] for t in us)>.5)
            for li,u,v,r in us:
                if wrap and u<.5:u+=1
                ru.data[li].uv=(u,v);fu.data[li].uv=(u,r)
    # Closed botanical ellipsoid; ribs are continuous in physical coordinates.
    base=bmesh.new();bmesh.ops.create_uvsphere(base,u_segments=72,v_segments=40,radius=1)
    for v in base.verts:
        p=v.co.copy();a=math.atan2(p.y,p.x);rib=1+.009*cos(14*a)*(1-p.z*p.z)
        v.co=Vector((p.x*RAD.x*rib,p.y*RAD.y*rib,max(-.418,p.z*RAD.z-.008*math.exp(-((1-p.z)/.08)**2))))
    base.normal_update()
    me=bpy.data.meshes.new('Botanical intact ellipsoid mesh');base.to_mesh(me);me.materials.append(rind)
    physical=[v.co.copy() for v in me.vertices];mk_uv(me,physical)
    intact=obj('Melon_01_IntactRoot',me);intact.location=CENTER
    for p in me.polygons:p.use_smooth=True
    def visible(o,start,end=None):
        o.hide_render=True;o.hide_viewport=True
        for prop in ['hide_render','hide_viewport']:
            o.keyframe_insert(prop,frame=start-.16);setattr(o,prop,False);o.keyframe_insert(prop,frame=start+.16)
            if end is not None:setattr(o,prop,False);o.keyframe_insert(prop,frame=end-.16);setattr(o,prop,True);o.keyframe_insert(prop,frame=end+.16)
    intact.hide_render=False;intact.hide_viewport=False
    for prop in ['hide_render','hide_viewport']:
        intact.keyframe_insert(prop,frame=333.4);setattr(intact,prop,True);intact.keyframe_insert(prop,frame=333.6)
    def curve(name,pts,rad,material):
        c=bpy.data.curves.new(name,'CURVE');c.dimensions='3D';c.resolution_u=16;c.bevel_depth=rad;c.bevel_resolution=3
        s=c.splines.new('BEZIER');s.bezier_points.add(len(pts)-1)
        for p,co in zip(s.bezier_points,pts):p.co=co;p.handle_left_type='AUTO';p.handle_right_type='AUTO'
        o=obj(name,c);c.materials.append(material);return o
    stem_pts=[(0,0,.404),(.008,0,.455),(.043,.008,.487),(.073,.027,.477),(.08,.045,.461)]
    st=curve('Melon_Stem_Intact',stem_pts,.009,stemmat);st.parent=intact
    for prop in ['hide_render','hide_viewport']:
        setattr(st,prop,False);st.keyframe_insert(prop,frame=333.4);setattr(st,prop,True);st.keyframe_insert(prop,frame=333.6)
    # Sites: base cradle, compact entry splinters, exit shards, surface slabs and core.
    sites=[Vector((.0,.0,-.32))]
    for i in range(5):
        a=2*pi*i/5+.3;sites.append(Vector((-.355,.078*cos(a),.025+.078*sin(a))))
    for i in range(7):
        a=2*pi*i/7;sites.append(Vector((.315,.14*cos(a),.15*sin(a))))
    # Fibonacci sphere gives irregular collar slabs without radial wedge slicing.
    for i in range(17):
        z=-.78+1.65*(i+.5)/17;a=i*2.3999632297+.3
        r=sqrt(max(0,1-z*z));sites.append(Vector((.295*r*cos(a),.30*r*sin(a),.31*z)))
    for i in range(8):
        z=-.65+1.3*(i+.5)/8;a=i*2.3999632297+1.1;r=sqrt(1-z*z)
        sites.append(Vector((.16*r*cos(a),.16*r*sin(a),.17*z)))
    sites=[warp_fwd_3d(p+Vector((rng.uniform(-.016,.016),rng.uniform(-.012,.012),rng.uniform(-.012,.012)))) for p in sites]
    for v in base.verts:v.co=warp_fwd_3d(v.co)
    chunks=[];infos=[]
    for i,s in enumerate(sites):
        bm=base.copy()
        for j,t in enumerate(sites):
            if i==j:continue
            if not bm.verts:break
            nrm=(t-s).normalized();mid=(s+t)*.5
            cut=bmesh.ops.bisect_plane(bm,geom=list(bm.verts)+list(bm.edges)+list(bm.faces),dist=.000001,plane_co=mid,plane_no=nrm,clear_outer=True,clear_inner=False)
            boundary=[e for e in bm.edges if e.is_boundary]
            if boundary:
                cap=bmesh.ops.holes_fill(bm,edges=boundary,sides=0)
                for f in cap['faces']:f.material_index=1
        if not bm.faces:bm.free();continue
        caps=[f for f in bm.faces if f.material_index==1]
        if caps:
            bmesh.ops.triangulate(bm,faces=caps)
            capedges=list({e for f in bm.faces if f.material_index==1 for e in f.edges})
            if capedges:bmesh.ops.subdivide_edges(bm,edges=capedges,cuts=2,use_grid_fill=True)
        for v in bm.verts:
            p=warp_inv_3d(v.co);r=frac(p)
            if r<.986:
                amp=.0022*min(1,(.986-r)*22)
                p+=Vector((sin(p.y*88+p.z*33),sin(p.z*82+p.x*39),sin(p.x*91+p.y*31)))*amp
            v.co=p
        bm.normal_update()
        for edge in bm.edges:
            if len(edge.link_faces)==2 and edge.link_faces[0].material_index!=edge.link_faces[1].material_index:edge.smooth=False
        me=bpy.data.meshes.new('Warped Voronoi solid %02d'%i);bm.to_mesh(me);bm.free()
        me.materials.append(rind);me.materials.append(flesh)
        coords=[v.co.copy() for v in me.vertices];mk_uv(me,coords)
        centroid=sum(coords,Vector())/len(coords)
        for v in me.vertices:v.co-=centroid
        role='base_husk' if i==0 else ('entry_shard' if i<6 else ('exit_shard' if i<13 else ('rind_slab' if i<30 else 'core_heart')))
        o=obj('Melon_02_%02d_%s'%(i,role),me);o.location=CENTER+centroid
        for p in me.polygons:p.use_smooth=True
        split=o.modifiers.new('Split only rind from torn pulp','EDGE_SPLIT');split.use_edge_angle=False;split.use_edge_sharp=True
        o['fracture_method']='Closed 3D Voronoi in bijectively warped domain';o['role']=role
        visible(o,333.5);chunks.append(o)
        # Rest orientations minimize the height of the centre of mass.
        best=None
        local=[v.co.copy() for v in me.vertices]
        for k in range(52):
            q=Quaternion(Vector((rng.uniform(-1,1),rng.uniform(-1,1),rng.uniform(-1,1))).normalized(),rng.uniform(0,2*pi))
            low=min((q@v).z for v in local);height=-low
            if best is None or height<best[0]:best=(height,q)
        height,restq=best
        rad=max(.055,max(math.hypot((restq@v).x,(restq@v).y) for v in local)*.96)
        a=math.atan2(centroid.y,centroid.x)+rng.uniform(-.4,.4)
        dist=rng.uniform(.38,1.25)*(1.25 if i in range(6,13) else 1)
        tx=15.6+cos(a)*dist;ty=sin(a)*dist*.8
        if i==0:tx,ty=15.6,.03
        if i<6:tx=15.6-rng.uniform(.5,1.0);ty=rng.choice([-1,1])*rng.uniform(.2,.8)
        infos.append(dict(o=o,initial=CENTER+centroid,centroid=centroid,restq=restq,height=height,radius=rad,xy=Vector((tx,ty)),role=role,i=i,land=rng.randint(365,385)))
    base.free()
    # Sixteen-pass tabletop separation of the resting solids.
    for _ in range(16):
        for a in range(len(infos)):
            for b in range(a):
                aa,bb=infos[a],infos[b];d=aa['xy']-bb['xy'];length=d.length;want=(aa['radius']+bb['radius'])*1.02
                if length<want:
                    if length<1e-5:d=Vector((1,.3));length=d.length
                    move=d/length*(want-length)*.5
                    if aa['i']!=0:aa['xy']+=move
                    if bb['i']!=0:bb['xy']-=move
    def ktransform(o,f,loc=None,rot=None,scale=None):
        if loc is not None:o.location=loc;o.keyframe_insert('location',frame=f)
        if rot is not None:o.rotation_euler=rot;o.keyframe_insert('rotation_euler',frame=f)
        if scale is not None:o.scale=scale;o.keyframe_insert('scale',frame=f)
    for it in infos:
        o=it['o'];i=it['i'];p0=it['initial'];c=it['centroid'];entry=(0<i<6)
        if i in (6,7):it['xy']=Vector((17.55+(i-6)*.34,(-1 if i==6 else 1)*.3))
        land=it['land'];rest=Vector((it['xy'].x,it['xy'].y,(-2.32 if i in (6,7) else TABLE)+it['height']+.002))
        rot=it['restq'].to_euler('XYZ');spin=rng.choice([-1,1])*2*pi
        # Entry flakes peel away before full cavity rupture; later shards swell first.
        ktransform(o,333.6,p0,Euler((0,0,0)))
        if entry:
            radial=Vector((0,c.y,c.z-.02)).normalized()
            ktransform(o,338,p0+Vector((-.10,0,0))+radial*.26,Euler((.2,.15,.1)))
            take=334
        else:
            unit=c.normalized() if c.length else Vector((0,0,1))
            ktransform(o,340,p0+unit*.026,Euler((unit.y*.06,unit.x*.06,.02)))
            take=340
        if i==0:
            for f in (345,353,land):ktransform(o,f,p0,Euler((0,0,0)))
            # Base husk sits on its broad base; subsequent rounds knock it slightly.
            ktransform(o,392,p0,Euler((0,0,0)));rest=p0.copy();rot=Euler((0,0,0))
        else:
            for f in list(range(max(take,341),land+1,3))+[353,land]:
                t=max(0,min(1,(f-take)/(land-take)))
                # Deliberate time ramp: little travel in first macro frames, then real gravity.
                u=t*t*(3-2*t);pos=p0.lerp(rest,u)
                height=rng.uniform(.55,1.2) if False else (.6+(i%5)*.09)
                pos.z+=4*height*t*(1-t)
                if f<=353:
                    pos=p0.lerp(rest,u*.65);pos.z+=4*height*t*(1-t)*.75
                if entry and f<=353:pos+=radial*(.26*max(0,(353-f)/15))
                e=Euler((rot.x*u+spin*sin(pi*u)*.75,rot.y*u+spin*sin(pi*u)*.45,rot.z*u+spin*u),'XYZ')
                ktransform(o,f,pos,e)
            endrot=Euler((rot.x,rot.y,rot.z+spin))
            ktransform(o,land,rest,endrot)
            hop=rest+Vector((0,0,.018+(i%4)*.004));ktransform(o,land+2,hop,endrot)
            rest.x+=(rest.x-15.6)*.055;rest.y*=1.055
            ktransform(o,land+6,rest,endrot);ktransform(o,402,rest,endrot)
            rot=endrot
        if i%5==0 or i==0:
            for shot in (468,480):
                ktransform(o,shot-1,rest,rot)
                ktransform(o,shot+2,rest+Vector((.05,(-1 if i%2 else 1)*.025,.04)),Euler((rot.x+.15,rot.y+.18,rot.z+.1)))
                ktransform(o,shot+8,rest+Vector((.07,0,0)),rot)
                rest+=Vector((.07,0,0))
        # Embedded glossy teardrop seeds on exposed flesh surfaces.
        capfaces=[p for p in o.data.polygons if p.material_index==1]
        rng.shuffle(capfaces)
        for poly in capfaces[:5]:
            p=poly.center.copy();r=frac(p+c)
            if .34<r<.80:
                # Mesh copy will be linked later once template exists.
                it.setdefault('seeds',[]).append((p,poly.normal.copy()))
    # Top stem is owned by the actual top shard once the intact target is removed.
    top=max(infos,key=lambda it:it['centroid'].z)
    st2=curve('Melon_Stem_CrownShard',[Vector(p)-top['centroid'] for p in stem_pts],.009,stemmat)
    st2.parent=top['o'];visible(st2,333.5)
    # Low-poly linked geometry is sufficient for tiny fragments and retains true 3D volume.
    def ico_mesh(name,sub=1,deform=False):
        bm=bmesh.new();bmesh.ops.create_icosphere(bm,subdivisions=sub,radius=1)
        if deform:
            for v in bm.verts:v.co*=rng.uniform(.75,1.2)
        me=bpy.data.meshes.new(name);bm.to_mesh(me);bm.free()
        for p in me.polygons:p.use_smooth=True
        return me
    pulpmesh=ico_mesh('Craggy flesh morsel template',2,True);pulpmesh.materials.append(pulp)
    seedmesh=ico_mesh('Glossy black teardrop template',2)
    for v in seedmesh.vertices:
        fac=.65+.3*(1-v.co.z);v.co.x*=fac*.52;v.co.y*=fac*.25
    seedmesh.materials.append(seedmat)
    dropmesh=ico_mesh('Liquid droplet template',1);dropmesh.materials.append(juice)
    for it in infos:
        for k,(p,no) in enumerate(it.get('seeds',[])):
            o=obj('Melon_03_EmbeddedSeed_%02d_%02d'%(it['i'],k),seedmesh);o.parent=it['o'];o.location=p+no*.001
            o.scale=(.013,.013,.013);o.rotation_euler=no.to_track_quat('Y','Z').to_euler();visible(o,333.5)
    def particle_motion(o,start,p0,v,size,life,stretched=False,settle=True):
        visible(o,start)
        lastrot=Euler((0,0,0));landed=False;landpos=None;landing=999
        ktransform(o,start-.2,p0,scale=(0,0,0))
        ktransform(o,start+.2,p0,scale=size)
        for f in range(start,min(408,start+life)+1,3):
            dt=(f-start)/30
            # Slow-motion acceleration through macro explosion then rapid gravity settling.
            t=dt*.21+dt*dt*.45
            pos=p0+v*t+Vector((0,0,-4.905*t*t))
            plane=TABLE if abs(pos.x-15.6)<1.72 and abs(pos.y)<1.22 else -2.32
            if landed:
                pos=landpos.copy()
                pos.x+=v.x*.018*min(1,(f-landing)/9)
                pos.y+=v.y*.018*min(1,(f-landing)/9)
            if pos.z<plane+.005 or landed:
                pos.z=plane+.005 if not landed else landpos.z
                if not settle:
                    ktransform(o,f,scale=(0,0,0));landed=True;break
                if not landed:landing=f;landed=True;landpos=pos.copy()
                sc=size
                if f>landing+2:sc=(size[0]*1.05,size[1]*1.05,size[2]*.72)
            else:sc=size
            vel=v+Vector((0,0,-9.81*t))
            if stretched:
                lastrot=vel.to_track_quat('X','Z').to_euler()
                stretch=min(4.5,1+vel.length*.7);sc=(size[0]*stretch,size[1],size[2])
            elif not landed:lastrot=Euler((dt*5+v.y,dt*3+v.z,dt*7+v.x))
            ktransform(o,f,pos,lastrot,sc)
        if not landed and not settle:ktransform(o,start+life+1,scale=(0,0,0))
    for i in range(90):
        o=obj('Melon_04_PulpMorsel_%03d'%i,pulpmesh)
        early=i<18;start=334 if early else rng.randint(342,348)
        a=rng.uniform(0,2*pi);r=rng.uniform(.03,.24)
        p0=CENTER+Vector((-.33 if early else rng.uniform(-.1,.23),r*cos(a),r*sin(a)))
        v=Vector((rng.uniform(-2.8,-.7) if early else rng.uniform(.6,3.2),rng.uniform(-2.5,2.5),rng.uniform(.3,3.0)))
        s=rng.uniform(.012,.045);particle_motion(o,start,p0,v,(s,s*rng.uniform(.7,1.2),s*rng.uniform(.65,1.2)),58)
    for i in range(150):
        o=obj('Melon_05_LooseSeed_%03d'%i,seedmesh);start=rng.randint(342,350)
        p0=CENTER+Vector((rng.uniform(-.12,.15),rng.uniform(-.15,.15),rng.uniform(-.12,.2)))
        v=Vector((rng.uniform(-1.8,3.0),rng.uniform(-3,3),rng.uniform(.4,3.1)))
        s=rng.uniform(.008,.014);particle_motion(o,start,p0,v,(s,s,s),55)
    for i in range(280):
        o=obj('Melon_06_JuiceLigament_%03d'%i,dropmesh);o.visible_shadow=False
        early=i<52;start=334 if early else rng.randint(342,349)
        a=rng.uniform(0,2*pi);r=rng.uniform(0,.2)
        p0=CENTER+Vector((-.34 if early else .24,r*cos(a),r*sin(a)))
        v=Vector((rng.uniform(-3.6,-1) if early else rng.uniform(1.3,4.2),rng.uniform(-2.1,2.1),rng.uniform(-.1,3)))
        s=rng.uniform(.003,.012);particle_motion(o,start,p0,v,(s,s*.7,s*.7),46,True,False)
    # Tiny fresh jets after the four following rounds hit settled debris.
    for shot in (434,446,468,480):
        for i in range(12):
            o=obj('Melon_06_Secondary_%03d_%02d'%(shot,i),dropmesh);o.visible_shadow=False
            p0=Vector((15.6+rng.uniform(-.3,.3),rng.uniform(-.3,.3),TABLE+.08))
            s=rng.uniform(.006,.014)
            # Simple short ballistic hop, this motion occurs outside the main explosion range.
            visible(o,shot,shot+16)
            for f in range(shot,shot+18,2):
                t=(f-shot)/30;vel=Vector((rng.uniform(.3,1),rng.uniform(-1,1),1.5)) if f==shot else vel
                p=p0+vel*t+Vector((0,0,-4.9*t*t));p.z=max(TABLE+.008,p.z)
                ktransform(o,f,p,vel.to_track_quat('X','Z').to_euler(),(s*3,s,s))
    # Six very dilute aerosol volumes with a fourth-power radial falloff.
    # Density reaches exactly zero well inside the bounding surface.
    mist=bpy.data.materials.new('Mat_WatermelonMist');mist.use_nodes=True
    n=mist.node_tree.nodes;l=mist.node_tree.links;n.clear()
    out=n.new('ShaderNodeOutputMaterial');vol=n.new('ShaderNodeVolumePrincipled')
    vol.inputs['Color'].default_value=(.65,.18,.21,1);vol.inputs['Anisotropy'].default_value=.25
    tc=n.new('ShaderNodeTexCoord');dist=n.new('ShaderNodeVectorMath');dist.operation='DISTANCE';dist.inputs[1].default_value=(.5,.5,.5)
    l.new(tc.outputs['Generated'],dist.inputs[0]);fall=n.new('ShaderNodeMapRange');fall.clamp=True
    fall.inputs['From Min'].default_value=0;fall.inputs['From Max'].default_value=.42;fall.inputs['To Min'].default_value=1;fall.inputs['To Max'].default_value=0
    l.new(dist.outputs['Value'],fall.inputs['Value']);power=n.new('ShaderNodeMath');power.operation='POWER';power.inputs[1].default_value=4.2;l.new(fall.outputs[0],power.inputs[0])
    mul=n.new('ShaderNodeMath');mul.operation='MULTIPLY';mul.inputs[1].default_value=.6;l.new(power.outputs[0],mul.inputs[0]);l.new(mul.outputs[0],vol.inputs['Density']);l.new(vol.outputs[0],out.inputs['Volume'])
    mistmesh=ico_mesh('Aerosol falloff volume bounds',2);mistmesh.materials.append(mist)
    for i in range(6):
        o=obj('Melon_08_Aerosol_%02d'%i,mistmesh);o.visible_shadow=False
        a=i*pi/3;origin=CENTER+Vector((.1,cos(a)*.1,sin(a)*.1));delta=Vector((.24+(.10*i),cos(a)*.3,sin(a)*.16+.06))
        visible(o,342,390)
        ktransform(o,342,origin,scale=(.001,.001,.001));ktransform(o,356,origin+delta*.5,scale=(.29,.2,.22));ktransform(o,378,origin+delta,scale=(.44,.3,.32));ktransform(o,389,origin+delta*1.1,scale=(0,0,0))
    # Feathered wet meniscus disks, no dark sphere outlines.
    puddlemat,p,n,l=mat('Mat_WatermelonJuiceMeniscus',(.26,.004,.012),.12,.8)
    uv=n.new('ShaderNodeUVMap');uv.uv_map='PuddleUV';sep=n.new('ShaderNodeSeparateXYZ');l.new(uv.outputs[0],sep.inputs[0])
    ramp=n.new('ShaderNodeValToRGB');ramp.color_ramp.elements[0].position=.68;ramp.color_ramp.elements[0].color=(.75,.75,.75,1)
    ramp.color_ramp.elements[1].position=1;ramp.color_ramp.elements[1].color=(0,0,0,1)
    l.new(sep.outputs['X'],ramp.inputs[0]);l.new(ramp.outputs[0],p.inputs['Alpha'])
    puddlemat.surface_render_method='BLENDED'
    for i in range(12):
        verts=[(0,0,.003)];faces=[]
        for j in range(64):
            a=j*2*pi/64;rr=1+.09*sin(5*a+i)+.04*sin(11*a)
            verts.append((cos(a)*rr,sin(a)*rr,0))
        for j in range(64):faces.append((0,j+1,(j+1)%64+1))
        me=bpy.data.meshes.new('Juice meniscus mesh');me.from_pydata(verts,[],faces);me.materials.append(puddlemat)
        uv=me.uv_layers.new(name='PuddleUV')
        for poly in me.polygons:
            for li in poly.loop_indices:uv.data[li].uv=(0 if me.loops[li].vertex_index==0 else 1,0)
        o=obj('Melon_07_FeatheredPuddle_%02d'%i,me);o.visible_shadow=False
        p0=Vector((15.6+rng.uniform(-.85,.85),rng.uniform(-.7,.7),TABLE+.006+i*.00008))
        sx=rng.uniform(.13,.42);sy=rng.uniform(.1,.31)
        ktransform(o,340,p0,scale=(0,0,0));ktransform(o,370,p0,scale=(sx*.6,sy*.6,1));ktransform(o,402,p0,scale=(sx,sy,1));ktransform(o,540,p0,scale=(sx*1.18,sy*1.18,1))
    # All fragment trajectories interpolate without Bezier overshoot through the table.
    for o in col.objects:
        if o.animation_data and o.animation_data.action:
            action=o.animation_data.action
            try:
                for slot in action.slots:
                    for layer in action.layers:
                        for strip in layer.strips:
                            bag=strip.channelbag(slot)
                            if bag:
                                for fc in bag.fcurves:
                                    for kp in fc.keyframe_points:kp.interpolation='LINEAR' if fc.data_path not in ('hide_render','hide_viewport') else 'CONSTANT'
            except (AttributeError,TypeError):pass
    return {'intact':intact,'chunks':chunks,'collection':col,'center':tuple(CENTER),'table_z':TABLE,'materials':{'rind':rind,'flesh':flesh,'juice':juice},'voronoi_count':len(chunks)}
