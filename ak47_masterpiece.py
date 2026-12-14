"""Original procedural cinematic scene. Run with Blender 5.2, after -- for options."""
import bpy, math, random, argparse, sys, os, json
from pathlib import Path
from mathutils import Vector

BASE = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE))
RNG = random.Random(1968)

def args():
    p=argparse.ArgumentParser()
    p.add_argument('--mode', choices=['stages','anim','build_only','preview'], default='build_only')
    p.add_argument('--res-x',type=int,default=1920); p.add_argument('--res-y',type=int,default=1080)
    p.add_argument('--samples',type=int,default=40)
    p.add_argument('--start-frame',type=int,default=1); p.add_argument('--end-frame',type=int,default=540)
    p.add_argument('--preview-frames',default='10,104,206,244,275,316,338,353,392,446,480,526')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])

def material(name,color,metal=0,rough=.4,coat=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1)
    p.inputs['Metallic'].default_value=metal; p.inputs['Roughness'].default_value=rough
    p.inputs['Coat Weight'].default_value=coat
    return m

def texmetal(m,scale=140,bump=.045):
    n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF')
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=scale; t.inputs['Detail'].default_value=3
    b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.17; b.inputs['Distance'].default_value=bump
    l.new(t.outputs['Fac'],b.inputs['Height']); l.new(b.outputs['Normal'],p.inputs['Normal'])

def wood_material(name,table=False):
    m=material(name,(.24,.065,.014),0,.27,.75 if not table else .24)
    n=m.node_tree.nodes; l=m.node_tree.links; p=n.get('Principled BSDF')
    tc=n.new('ShaderNodeTexCoord'); mp=n.new('ShaderNodeVectorMath'); mp.operation='MULTIPLY'
    mp.inputs[1].default_value=(1.3,26,16) if not table else (1,42,27)
    l.new(tc.outputs['Generated'],mp.inputs[0])
    noi=n.new('ShaderNodeTexNoise'); noi.inputs['Scale'].default_value=3.1; noi.inputs['Detail'].default_value=4.5; noi.inputs['Roughness'].default_value=.72
    l.new(mp.outputs[0],noi.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB'); r=ramp.color_ramp; r.elements.remove(r.elements[1])
    stops=[(.15,(.025,.005,.002,1)),(.35,(.12,.022,.006,1)),(.5,(.36,.092,.018,1)),(.64,(.62,.25,.055,1)),(.82,(.2,.047,.011,1))]
    if table: stops=[(.12,(.028,.013,.006,1)),(.38,(.11,.044,.016,1)),(.55,(.28,.135,.047,1)),(.75,(.4,.235,.09,1)),(.9,(.17,.07,.025,1))]
    for i,(x,c) in enumerate(stops): e=r.elements[0] if i==0 else r.elements.new(x); e.position=x; e.color=c
    if table:
        for e in r.elements:e.color=tuple(v*.48 for v in e.color[:3])+(1,)
    l.new(noi.outputs['Fac'],ramp.inputs['Fac']); l.new(ramp.outputs[0],p.inputs['Base Color'])
    b=n.new('ShaderNodeBump'); b.inputs['Strength'].default_value=.16; b.inputs['Distance'].default_value=.012
    l.new(noi.outputs['Fac'],b.inputs['Height']); l.new(b.outputs[0],p.inputs['Normal'])
    return m

def box(name,loc,dim,mat,bevel=.03):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc); o=bpy.context.object; o.name=name; o.dimensions=dim
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    if bevel: md=o.modifiers.new('Soft machined edges','BEVEL'); md.width=bevel; md.segments=3
    o.data.materials.append(mat)
    return o

def cyl(name,loc,r,depth,mat,axis='Z',vertices=48):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth,location=loc)
    o=bpy.context.object; o.name=name
    if axis=='X': o.rotation_euler[1]=math.pi/2
    if axis=='Y': o.rotation_euler[0]=math.pi/2
    o.data.materials.append(mat)
    for p in o.data.polygons:p.use_smooth=True
    be=o.modifiers.new('Edge highlights','BEVEL'); be.width=.007; be.segments=2
    return o

def curve(name,pts,r,mat):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.bevel_depth=r; c.bevel_resolution=3
    s=c.splines.new('POLY'); s.points.add(len(pts)-1)
    for v,p in zip(s.points,pts):v.co=(*p,1)
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); o.data.materials.append(mat); return o

def lathe(name,profile,mat,loc=(0,0,0),n=48,section=math.tau):
    vs=[]; fs=[]
    for x,r in profile:
        for j in range(n+1):
            a=j/n*section; vs.append((x,r*math.sin(a),r*math.cos(a)))
    for i in range(len(profile)-1):
        for j in range(n):
            a=i*(n+1)+j; fs.append((a,a+1,a+n+2,a+n+1))
    fs.extend([tuple(reversed(range(n+1))),tuple((len(profile)-1)*(n+1)+j for j in range(n+1))])
    if section<math.tau-.01:
        fs.append(tuple([i*(n+1) for i in range(len(profile))]+[i*(n+1)+n for i in reversed(range(len(profile)))]))
    me=bpy.data.meshes.new(name); me.from_pydata(vs,[],fs); me.update()
    o=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(o); o.location=loc; me.materials.append(mat)
    for p in me.polygons:p.use_smooth=True
    return o

def visibility(o,start,end):
    for f,v in [(1,True),(max(1,start-.4),True),(start,False),(end,False),(end+.4,True),(541,True)]:
        o.hide_render=v; o.keyframe_insert('hide_render',frame=f)

def aim(o,target):o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler()

def key(o,prop,f,val):
    setattr(o,prop,val); o.keyframe_insert(prop,frame=f)

def setup(a):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s=bpy.context.scene; s.render.engine='BLENDER_EEVEE'; s.eevee.taa_render_samples=a.samples
    s.eevee.use_raytracing=True
    s.render.resolution_x=a.res_x; s.render.resolution_y=a.res_y; s.render.resolution_percentage=100
    s.render.fps=30; s.frame_start=1; s.frame_end=540
    s.render.image_settings.file_format='PNG'; s.render.image_settings.color_mode='RGB'; s.render.image_settings.color_depth='8'
    s.render.film_transparent=False; s.render.use_file_extension=True
    s.render.use_motion_blur=True; s.render.motion_blur_shutter=.24
    s.view_settings.view_transform='AgX'
    s.view_settings.exposure=-.65
    try:s.view_settings.look='AgX - Medium High Contrast'
    except:pass
    s.unit_settings.system='METRIC'; s.unit_settings.scale_length=.1
    s.render.image_settings.compression=20
    s.world=bpy.data.worlds.new('Dual ray | slate studio'); s.world.use_nodes=True
    n=s.world.node_tree.nodes; l=s.world.node_tree.links; n.clear()
    out=n.new('ShaderNodeOutputWorld'); mix=n.new('ShaderNodeMixShader'); lp=n.new('ShaderNodeLightPath')
    studio=n.new('ShaderNodeBackground'); studio.inputs['Color'].default_value=(.16,.21,.28,1); studio.inputs['Strength'].default_value=.5
    cam=n.new('ShaderNodeBackground'); cam.inputs['Color'].default_value=(.017,.027,.039,1); cam.inputs['Strength'].default_value=.4
    tex=n.new('ShaderNodeTexCoord'); sep=n.new('ShaderNodeSeparateXYZ'); l.new(tex.outputs['Normal'],sep.inputs[0])
    ab=n.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; l.new(sep.outputs['X'],ab.inputs[0])
    gt=n.new('ShaderNodeMath'); gt.operation='GREATER_THAN'; gt.inputs[1].default_value=.91; l.new(ab.outputs[0],gt.inputs[0])
    ramp=n.new('ShaderNodeValToRGB'); ramp.color_ramp.elements[0].color=(.06,.08,.12,1); ramp.color_ramp.elements[1].color=(2.2,2.5,3.1,1)
    l.new(gt.outputs[0],ramp.inputs[0]); l.new(ramp.outputs[0],studio.inputs['Color'])
    l.new(lp.outputs['Is Camera Ray'],mix.inputs[0]); l.new(studio.outputs[0],mix.inputs[1]); l.new(cam.outputs[0],mix.inputs[2]); l.new(mix.outputs[0],out.inputs[0])
    # Optical glare only: no soot-colored alpha planes.
    ng=bpy.data.node_groups.new('Film optical finish','CompositorNodeTree'); s.compositing_node_group=ng
    ng.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor'); nd=ng.nodes; lk=ng.links
    rl=nd.new('CompositorNodeRLayers'); glare=nd.new('CompositorNodeGlare')
    glare.inputs['Type'].default_value='Fog Glow'; glare.inputs['Quality'].default_value='Medium'
    if 'Threshold' in glare.inputs:glare.inputs['Threshold'].default_value=1.6
    glare.inputs['Strength'].default_value=.22
    comp=nd.new('NodeGroupOutput'); lk.new(rl.outputs['Image'],glare.inputs['Image']); lk.new(glare.outputs['Image'],comp.inputs['Image'])
    return s

def mats():
    d={}
    d['steel']=material('Mat_ParkerizedReceiver',(.042,.052,.064),.88,.4); texmetal(d['steel'],190,.009)
    d['blued']=material('Mat_HotBluedSteel',(.022,.03,.043),.94,.23); texmetal(d['blued'],220,.003)
    d['chrome']=material('Mat_HardChrome',(.63,.69,.72),1,.07)
    d['wood']=wood_material('Mat_RussianShellacWood')
    d['wood'].node_tree.nodes.get('Principled BSDF').inputs['Coat Weight'].default_value=.52
    d['table']=wood_material('Mat_BallisticWoodBlock',True)
    d['bakelite']=material('Mat_BakeliteGrip',(.16,.026,.009),.05,.29,.45); texmetal(d['bakelite'],70,.018)
    d['brass']=material('Mat_AgedCartridgeBrass',(.48,.29,.075),.84,.24)
    d['copper']=material('Mat_CopperWashedJacket',(.56,.18,.055),.92,.2)
    d['black']=material('Mat_BlackRecess',(.006,.009,.012),.45,.33)
    d['mark']=material('Mat_StampedMarkings',(.55,.58,.54),.65,.34)
    d['floor']=material('Mat_SlateStudio',(.014,.022,.029),.32,.36)
    d['lead']=material('Mat_LeadSleeve',(.17,.19,.22),.85,.3)
    d['powder']=material('Mat_GraphitePropellant',(.021,.024,.023),.12,.74)
    d['emission']=material('Warm luminous etching',(.55,.2,.04),0,.3)
    pp=d['emission'].node_tree.nodes.get('Principled BSDF'); pp.inputs['Emission Color'].default_value=(1,.35,.08,1); pp.inputs['Emission Strength'].default_value=1.4
    return d

def light(name,loc,target,power,color,size,sy=None):
    ld=bpy.data.lights.new(name,'AREA'); ld.energy=power; ld.color=color; ld.shape='RECTANGLE'; ld.size=size; ld.size_y=sy or size
    o=bpy.data.objects.new(name,ld); bpy.context.collection.objects.link(o); o.location=loc; aim(o,target); return o

def environment(m):
    box('Infinite slate stage',(5,0,-2.67),(65,50,.4),m['floor'],.08)
    box('Main armory bench',(0,0,-2.48),(12,6,.26),m['floor'],.12)
    for x in [-4.4,4.4]:box('Bench pedestal',(x,.6,-3.3),(.45,3,1.6),m['black'],.06)
    # Separate actual staves, rather than a painted wood image.
    for i in range(9):
        y=(i-4)*.27
        o=box('Oak target stave %02d'%i,(15.6,y,-.58),(3.44,.266,.28),m['table'],.014)
    for x in [14.2,17.3]:
        for y in [-1.1,1.1]: box('Target table leg',(x,y,-1.6),(.15,.15,2.0),m['steel'],.02)
    box('Target apron',(15.6,0,-.83),(3.2,2.25,.2),m['table'],.02)
    # Quiet inlaid linear details give reflected edges a scale reference.
    for y in [-2.86,2.86]:box('Bench perimeter inlay',(0,y,-2.343),(11.5,.014,.008),m['chrome'],.002)
    for x,z in [(-1.45,-.27),(2.0,-.38)]:
        box('Sculptural gun display upright',(x,.10,(z-2.35)/2),(.075,.09,z+2.35),m['steel'],.015)
        box('Display foot',(x,.10,-2.32),(.68,.6,.055),m['blued'],.025)
        curve('Felted display saddle',[(x,-.25,z+.12),(x,-.25,z),(x,.25,z),(x,.25,z+.12)],.022,m['black'])
    light('Key | warm long softbox',(1,-5,7),(1,0,0),2300,(1,.8,.58),9,3)
    light('Fill | cold strip',(0,5,4),(1,0,0),3300,(.45,.65,1),10,1.6)
    light('Barrel edge strip',(7,1,5),(3,0,0),1600,(.8,.92,1),5,1)
    light('Front soft card',(-4,-1,2),(-1,0,-.2),850,(1,.68,.4),3,4)
    light('Melon key',(14,-3.8,5.2),(15.6,0,0),760,(1,.87,.68),4,3)
    light('Melon wet rim',(17,2,3.5),(15.6,0,0),900,(.63,.83,1),3,2)
    light('Melon front bounce',(13.8,-1,1.5),(15.6,0,0),130,(1,.4,.25),1.5)

def ammunition(m):
    # Museum display uses recognizable cosmetic shells, never manufacturing CAD.
    locations=[(-1.15,-1.65,-2.23),(-.25,-1.65,-2.23),(.65,-1.65,-2.23),(1.4,-1.65,-2.23)]
    case=[(0,.051),(.015,.06),(.028,.058),(.055,.052),(.32,.049),(.365,.037),(.39,.035)]
    projectile=[(.36,.032),(.4,.039),(.49,.039),(.58,.023),(.636,.001)]
    for i,loc in enumerate(locations):
        cut=math.pi if i==1 else math.tau
        if i in [0,1,3]:lathe('M43 display | brass case %d'%i,case,m['brass'],loc,48,cut)
        if i!=3:lathe('M43 display | copper jacket %d'%i,projectile,m['copper'],loc,48,cut)
        if i==1:
            lathe('Cutaway lead sleeve',[(.39,.026),(.5,.026),(.57,.014),(.62,.001)],m['lead'],loc,32,math.pi)
            lathe('Cutaway dark core',[(.4,.014),(.52,.014),(.585,.001)],m['steel'],loc,24)
            for j in range(55):
                x=RNG.uniform(.06,.31); y=RNG.uniform(-.033,.0); z=RNG.uniform(-.03,.03)
                o=cyl('Visible powder grain',(loc[0]+x,loc[1]+y,loc[2]+z),.0035,.013,m['powder'],vertices=8)
                o.rotation_euler=(RNG.random()*3,RNG.random()*3,RNG.random()*3)
    # A handful of upright cartridges catch the warm key at the rear of the set.
    for i in range(3):
        root=bpy.data.objects.new('Cartridge upright',None); bpy.context.collection.objects.link(root)
        root.location=(-2.0+i*.18,1.2,-2.32); root.rotation_euler[1]=-math.pi/2
        for prof,mat in [(case,m['brass']),(projectile,m['copper'])]:
            ob=lathe('Standing cartridge',prof,mat); ob.parent=root

def additive(name,color,strength,feather=False):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; n.clear()
    out=n.new('ShaderNodeOutputMaterial'); add=n.new('ShaderNodeAddShader'); tr=n.new('ShaderNodeBsdfTransparent'); em=n.new('ShaderNodeEmission')
    em.inputs[0].default_value=(*color,1); em.inputs[1].default_value=strength
    if feather:
        tc=n.new('ShaderNodeTexCoord'); sp=n.new('ShaderNodeSeparateXYZ'); l.new(tc.outputs['Generated'],sp.inputs[0])
        inv=n.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1; l.new(sp.outputs['X'],inv.inputs[1])
        noise=n.new('ShaderNodeTexNoise'); noise.inputs['Scale'].default_value=7; noise.inputs['Detail'].default_value=2; l.new(tc.outputs['Generated'],noise.inputs[0])
        lw=n.new('ShaderNodeLayerWeight'); lw.inputs[0].default_value=.5
        mul=n.new('ShaderNodeMath'); mul.operation='MULTIPLY'; l.new(inv.outputs[0],mul.inputs[0]); l.new(noise.outputs['Fac'],mul.inputs[1])
        edge=n.new('ShaderNodeMath'); edge.operation='MULTIPLY'; l.new(mul.outputs[0],edge.inputs[0]); l.new(lw.outputs['Facing'],edge.inputs[1])
        gain=n.new('ShaderNodeMath'); gain.operation='MULTIPLY'; gain.inputs[1].default_value=strength*2.5; l.new(edge.outputs[0],gain.inputs[0]); l.new(gain.outputs[0],em.inputs['Strength'])
    l.new(tr.outputs[0],add.inputs[0]); l.new(em.outputs[0],add.inputs[1]); l.new(add.outputs[0],out.inputs[0])
    m.surface_render_method='BLENDED'; m.use_transparent_shadow=False
    return m

def ballistic_vfx(m):
    col=bpy.data.collections.new('08_Firing_VFX_And_Ballistics'); bpy.context.scene.collection.children.link(col)
    core=additive('Optical white gold plasma',(1,.65,.19),12,True)
    flame=additive('Optical directional gas lobes',(1,.18,.015),4,True)
    spark=additive('Incandescent propellant',(1,.48,.07),8)
    flashes=[]
    for i,(length,r,ang) in enumerate([(.54,.052,0),(.78,.033,.48),(.6,.027,-.4),(.4,.045,1.4),(.45,.027,-1.3)]):
        ob=lathe('VFX_01 plasma lobe %02d'%i,[(0,.018),(.08,r),(.24,r*.65),(length,.001)],core if i==0 else flame,(5.19,0,0),20)
        ob.rotation_euler[1]=ang*.22; ob.rotation_euler[0]=i*1.9; flashes.append(ob)
    for j in range(72):
        start=Vector((5.26,0,0)); a=RNG.uniform(0,math.tau); length=RNG.uniform(.2,1.05); rad=RNG.uniform(.04,.38)
        end=Vector((5.26+length,math.sin(a)*rad,math.cos(a)*rad))
        ob=curve('VFX_01 tapered spark %02d'%j,[tuple((end-start)*.85),tuple(end-start)],RNG.uniform(.0005,.0018),spark)
        ob.location=start; flashes.append(ob)
    for ob in flashes:
        ob.visible_shadow=False
        base=ob.scale.copy()
        key(ob,'scale',1,(0,0,0))
        for f in [271,432,444,466,478]:
            key(ob,'scale',f-.5,(0,0,0)); key(ob,'scale',f,base)
            key(ob,'scale',f+(5 if f==271 else 1),base*.65)
            key(ob,'scale',f+(8 if f==271 else 3.4),(0,0,0))
    ld=bpy.data.lights.new('MuzzleFlashPointLight','POINT'); ld.color=(1,.23,.04); ld.shadow_soft_size=.3; ld.use_shadow=False
    lo=bpy.data.objects.new('MuzzleFlashPointLight',ld); bpy.context.collection.objects.link(lo); lo.location=(5.3,0,.1)
    ld.energy=0; ld.keyframe_insert('energy',frame=1)
    for f in [271,432,444,466,478]:
        for ff,v in [(f-.4,0),(f,140),(f+1,60),(f+2.4,0)]:ld.energy=v; ld.keyframe_insert('energy',frame=ff)
    bulletroot=bpy.data.objects.new('VFX_02 supersonic bullet root',None); bpy.context.collection.objects.link(bulletroot)
    bullet=lathe('VFX_02a .311 copper projectile',[(0,.026),(.035,.0395),(.16,.0395),(.235,.021),(.276,0)],m['copper']); bullet.parent=bulletroot
    # Thin circumferential engraved jacket traces, all rotate about the bore axis.
    for i in range(4):
        pts=[]
        for j in range(31):
            x=.04+j/30*.13; an=i*math.pi/2+j/30*.22; pts.append((x,math.sin(an)*.03965,math.cos(an)*.03965))
        o=curve('Jacket rifling trace',pts,.00055,m['blued']); o.parent=bulletroot
    cone=additive('Schlieren grazing shimmer',(.28,.45,.64),.002,True)
    ob=lathe('VFX_02b open Mach cone',[(-.53,.21),(-.41,.17),(-.28,.12),(-.14,.065),(0,.002)],cone,(-.005,0,0),64)
    ob.parent=bulletroot; ob.visible_shadow=False
    visibility(ob,271,341.5)
    for f,x in [(1,5.2),(270,5.2),(271,5.3),(295,8.2),(330,14.8),(334,15.0),(338,15.10),(342,15.47),(346,16.02),(353,16.68),(374,19.0),(540,19.0)]:key(bulletroot,'location',f,(x,0,0))
    key(bullet,'rotation_euler',271,(0,0,0)); key(bullet,'rotation_euler',374,(1050,0,0))
    visibility(bullet,271,374)
    # A brass shell with a real hollow mouth; deterministic bounce/tumble arcs.
    for idx,fire in enumerate([271,432,444,466,478]):
        ob=lathe('Ejected brass casing %d'%(idx+1),[(0,.05),(.016,.058),(.03,.05),(.27,.047),(.315,.035),(.35,.034),(.35,.028),(.315,.029),(.27,.041),(.03,.043)],m['brass'],n=28)
        visibility(ob,fire+1,540)
        for dt in range(0,53,2):
            t=dt/30; z=.18+2.65*t-4.9*t*t
            if z< -2.29:
                hit=(2.65+math.sqrt(2.65**2+4*4.9*2.47))/(9.8); u=t-hit; z=-2.29+abs(math.sin(u*24))*.12*math.exp(-u*7)
            key(ob,'location',fire+1+dt,(.3+.4*t,-.24-1.65*min(t,.95),z))
            key(ob,'rotation_euler',fire+1+dt,(t*16,t*19,t*9))
    return bulletroot

def camera(name,start,end,pos,target,lens,endpos=None,endtarget=None,dof=False):
    ca=bpy.data.cameras.new(name); ca.lens=lens; ca.sensor_width=36; ca.clip_start=.008; ca.clip_end=150
    ob=bpy.data.objects.new(name,ca); bpy.context.collection.objects.link(ob)
    for f,p,t in [(start,pos,target),(end,endpos or pos,endtarget or target)]:
        ob.location=p; aim(ob,t); ob.keyframe_insert('location',frame=f); ob.keyframe_insert('rotation_euler',frame=f)
    if dof:
        ca.dof.use_dof=True; ca.dof.focus_distance=(Vector(pos)-Vector(target)).length; ca.dof.aperture_fstop=7.1
    marker=bpy.context.scene.timeline_markers.new(name,frame=start); marker.camera=ob
    return ob

def cameras(bullet):
    c=[]
    c.append(camera('Cam 01 | Exploded assembly',1,28,(7,-15,7),(.3,0,.4),48,(5.6,-14.8,6.3)))
    c.append(camera('Cam 02 | Fire control',29,60,(-.65,-2.3,3.25),(-.3,0,-.05),61,(-.2,-2.15,3.0)))
    c.append(camera('Cam 03 | Barrel and birch',61,108,(6,-6.4,2.7),(2.7,0,.12),55,(5.5,-6,2.25)))
    c.append(camera('Cam 04 | Bolt and stock',109,156,(-3.8,-6,3.1),(-.9,0,.0),52,(-2.7,-5.8,2.5)))
    c.append(camera('Cam 05 | Magazine rock and lock',157,188,(2.6,-4.3,-.6),(.2,0,-.9),58,(2.15,-4.1,-.45)))
    c.append(camera('Cam 06 | Semi auto detent',189,228,(.15,-2.75,1.1),(.15,-.22,.05),68,(.45,-2.7,.85)))
    c.append(camera('Cam 07 | Iron sight POV',229,254,(-4.425,-.002,.712),(15.6,0,-.02),48,(-4.125,-.002,.701)))
    c.append(camera('Cam 08 | Sear release',255,270,(-.35,-2.1,1.55),(-.38,0,-.08),58,(.0,-1.95,1.45)))
    c.append(camera('Cam 09 | Ignition',271,295,(7.1,-3,.95),(5.3,0,.05),62,(7.0,-3.1,1.0)))
    cam=camera('Cam 10 | Supersonic tracking',296,330,(8.3,-.64,.28),(8.5,0,0),60)
    for f in range(296,331):
        bpy.context.scene.frame_set(f); p=bullet.location.copy(); cam.location=p+Vector((.15,-.95,.33)); aim(cam,p+Vector((.14,0,0)))
        cam.keyframe_insert('location',frame=f); cam.keyframe_insert('rotation_euler',frame=f)
    c.append(cam)
    c.append(camera('Cam 11 | Rind entry',331,344,(14.05,-2.65,1.05),(15.34,0,.03),51,(14.15,-2.60,.98)))
    c.append(camera('Cam 12 | Hydrostatic breakup',345,374,(14.05,-3.75,1.8),(15.65,0,.25),49,(14.4,-4.1,2.1),(15.9,0,.12)))
    c.append(camera('Cam 13 | Wet aftermath',375,402,(14.5,-3.0,3.2),(15.7,0,-.34),49,(15.0,-2.8,3.0)))
    c.append(camera('Cam 14 | Full auto detent',403,426,(.05,-2.7,.86),(.1,-.23,.05),71,(.4,-2.7,.72)))
    c.append(camera('Cam 15 | Cyclic burst',427,462,(5.4,-10.5,3.0),(.9,0,-.2),49,(5.2,-10.25,2.8)))
    c.append(camera('Cam 16 | Downrange impacts',463,502,(10,-23,7.5),(6.5,0,-.7),41,(10,-22.5,7.2)))
    c.append(camera('Cam 17 | Armory finale',503,540,(6.5,-12,5.5),(.5,-.3,-.7),49,(8.2,-14.5,6.4)))
    bpy.context.scene.camera=c[0]
    return c

def main():
    a=args(); s=setup(a); m=mats(); environment(m); ammunition(m)
    from scene_rifle import build_rifle
    from scene_watermelon import build_watermelon
    rifle=build_rifle({'mat':m}); melon=build_watermelon({'mat':m})
    for ob in rifle['groups']['DustCover_09'].children:
        for f,v in [(1,False),(28,False),(29,True),(60,True),(61,False),(540,False)]:
            ob.hide_render=v; ob.keyframe_insert('hide_render',frame=f)
    for f,r in [(228,0),(229,.03652),(254,.03652),(255,0)]:
        key(rifle['root'],'rotation_euler',f,(0,r,0))
    bullet=ballistic_vfx(m); cams=cameras(bullet)
    s['Production']='Original procedural scene | 18 seconds | 30 FPS | November 2026'
    s['ModelPurpose']='Visual cinematic meshes only'
    s['ShotFrames']='271, 432, 444, 466, 478'
    s.frame_set(526); s.camera=cams[-1]
    # Make the saved project immediately useful in the viewport.
    for screen in bpy.data.screens:
        for ar in screen.areas:
            if ar.type=='VIEW_3D':ar.spaces.active.region_3d.view_perspective='CAMERA'
    for src in ['ak47_masterpiece.py','scene_rifle.py','scene_watermelon.py','encode_ak47_video_with_audio.py']:
        textblock=bpy.data.texts.new(src); textblock.write((BASE/src).read_text())
    if (BASE/'ak47_soundscape.wav').exists():
        seq=s.sequence_editor_create(); seq.strips.new_sound('Synchronized natural foley',str(BASE/'ak47_soundscape.wav'),channel=1,frame_start=1)
        s.render.use_sequencer=False; s.sync_mode='AUDIO_SYNC'
    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BASE/'ak47_masterpiece.blend'))
    print('SCENE_READY',len(bpy.data.objects),'objects',flush=True)
    hero=[10,46,104,130,171,206,244,275,316,338,353,392,418,446,480,526]
    if a.mode=='stages': todo=[(f,BASE/'renders'/('render_%02d.png'%(i+1))) for i,f in enumerate(hero)]
    elif a.mode=='preview':todo=[(int(f),BASE/'previews'/('frame_%04d.png'%int(f))) for f in a.preview_frames.split(',')]
    elif a.mode=='anim':todo=[(f,BASE/'frames'/('frame_%04d.png'%f)) for f in range(a.start_frame,a.end_frame+1)]
    else:todo=[]
    for f,path in todo:
        path.parent.mkdir(exist_ok=True); s.frame_set(f); s.render.filepath=str(path)
        print('RENDERING',f,path,flush=True); bpy.ops.render.render(write_still=True)
    print('COMPLETE',a.mode,flush=True)

if __name__=='__main__':main()
