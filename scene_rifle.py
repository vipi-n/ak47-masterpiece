"""Original procedural cinematic rifle prop. Cosmetic surface meshes, not engineering CAD.
Built for this film from primitives and hand-authored profile meshes, with no mesh assets.
"""
import bpy, math, random
from mathutils import Vector
from math import sin,cos,pi


def build_rifle(H):
    mats=H.get('mat',H.get('materials',H))
    rng=random.Random(1968)
    root=bpy.data.objects.new('AKM_Cinematic_Root',None);bpy.context.scene.collection.objects.link(root)
    C=None; P=None; pivot=Vector((0,0,0)); groups={}
    def group(name,collection,p=(0,0,0)):
        nonlocal C,P,pivot
        C=bpy.data.collections.get(collection)
        if C is None:C=bpy.data.collections.new(collection);bpy.context.scene.collection.children.link(C)
        P=bpy.data.objects.new(name,None);C.objects.link(P);P.parent=root;P.location=p;pivot=Vector(p);groups[name]=P
        return P
    def finish(o,name,loc,mat,bevel=0):
        o.name=name
        for c in list(o.users_collection):c.objects.unlink(o)
        C.objects.link(o);o.parent=P;o.location=Vector(loc)-pivot
        if mat:o.data.materials.append(mats[mat] if isinstance(mat,str) else mat)
        if bevel:
            b=o.modifiers.new('Machined edge highlights','BEVEL');b.width=bevel;b.segments=3
            if o.type=='MESH':
                n=o.modifiers.new('Weighted surface normals','WEIGHTED_NORMAL');n.keep_sharp=True
        return o
    def cube(name,loc,size,mat='steel',bevel=.012):
        bpy.ops.mesh.primitive_cube_add(size=1);o=bpy.context.object
        o.scale=size;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
        return finish(o,name,loc,mat,bevel)
    def cyl(name,loc,r,depth,mat='blued',axis='X',vertices=40):
        bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=r,depth=depth);o=bpy.context.object
        if axis=='X':o.rotation_euler[1]=pi/2
        if axis=='Y':o.rotation_euler[0]=pi/2
        for p in o.data.polygons:p.use_smooth=len(p.vertices)==4
        return finish(o,name,loc,mat,.005 if r>.025 else 0)
    def ball(name,loc,scale,mat='steel'):
        bpy.ops.mesh.primitive_uv_sphere_add(segments=16,ring_count=8,radius=1);o=bpy.context.object;o.scale=scale
        for f in o.data.polygons:f.use_smooth=True
        return finish(o,name,loc,mat)
    def curve(name,pts,r=.013,mat='steel',closed=False):
        cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=10;cu.bevel_depth=r;cu.bevel_resolution=3
        s=cu.splines.new('POLY');s.points.add(len(pts)-1)
        for p,co in zip(s.points,pts):p.co=(*co,1)
        s.use_cyclic_u=closed;o=bpy.data.objects.new(name,cu)
        return finish(o,name,(0,0,0),mat)
    def side_profile(name,pts,width,mat='wood',bev=.025,cy=0):
        v=[(x,y,z) for y in (-width/2+cy,width/2+cy) for x,z in pts];n=len(pts)
        f=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
        f += [(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)]
        me=bpy.data.meshes.new(name);me.from_pydata(v,[],f);me.update();o=bpy.data.objects.new(name,me)
        return finish(o,name,(0,0,0),mat,bev)
    def tube(name,x0,x1,r0,r1,mat='blued',cy=0,cz=0,n=48,inner=.041,slant=0):
        vs=[]
        for x,r in [(x0,r0),(x1,r1),(x1,inner),(x0,inner)]:
            for j in range(n):
                a=j*2*pi/n;z=r*sin(a);vs.append((x+(slant*z if x==x1 else 0),cy+r*cos(a),cz+z))
        fs=[]
        for k in range(4):
            for j in range(n):fs.append((k*n+j,k*n+(j+1)%n,((k+1)%4)*n+(j+1)%n,((k+1)%4)*n+j))
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new(name,me)
        for f in me.polygons:f.use_smooth=True
        return finish(o,name,(0,0,0),mat,.003)
    def text(name,txt,loc,size=.06,mat='mark',side=-1):
        cu=bpy.data.curves.new(name,'FONT');cu.body=txt;cu.size=size;cu.extrude=.0006;cu.bevel_depth=.0002
        
        if hasattr(cu,'font'):
            try:cu.font=bpy.data.fonts.load('/System/Library/Fonts/Supplemental/Arial Unicode.ttf',check_existing=True)
            except Exception:pass
        o=bpy.data.objects.new(name,cu);finish(o,name,loc,mat);o.rotation_euler=(pi/2,0,0 if side<0 else pi)
        # Text local x remains world x; local y maps world z.
        return o
    def rivet(x,y,z,r=.031):
        cyl('Rivet collar',(x,y,z),r*.8,.018,'steel','Y',24)
        ball('Domed rivet',(x,y+(-.008 if y<0 else .008),z),(r,r*.36,r),'steel')
    def helix(name,x0,length,r=.075,turns=22,wire=.008,cy=0,cz=.1):
        return curve(name,[(x0+length*i/(turns*16),cy+r*cos(i/16*2*pi),cz+r*sin(i/16*2*pi)) for i in range(turns*16+1)],wire,'chrome')

    c1='01_Barrel_And_Gas_System';c2='02_Receiver_And_Controls';c3='03_Action_And_FCG_Internals';c4='04_Wood_Furniture_And_Grip';c5='05_Magazine_And_Ammunition'
    group('Barrel_01',c1)
    for x0,x1,r in [(1.02,1.62,.115),(1.62,2.91,.088),(2.91,3.49,.079),(3.49,4.38,.073),(4.38,4.95,.065)]:
        tube('Stepped satin barrel',x0,x1,r,r,inner=.039)
    for x in [1.14,1.24,2.94,3.06,3.42,4.31]:cyl('Barrel journal',(x,0,0),.103,.055)
    tube('Visible chrome muzzle bore',4.94,5.02,.067,.067,'chrome',inner=.039)
    curve('Cosmetic muzzle thread',[(4.86+.15*i/180,.069*cos(i*2*pi/30),.069*sin(i*2*pi/30)) for i in range(181)],.003,'chrome')

    muzzle=group('MuzzleBrake_02',c1,p=(5,0,0))
    tube('Slant compensator hollow sleeve',4.94,5.20,.092,.091,slant=.60,inner=.050)
    cyl('Rear brake collar',(4.94,0,0),.098,.075)
    cube('Muzzle detent notch',(4.96,-.01,.083),(.045,.030,.015),'black',.003)

    group('GasBlock_03',c1)
    cyl('Gas block barrel collar',(3.38,0,0),.133,.16)
    side_profile('Angled gas block',[(3.29,.02),(3.44,.02),(3.31,.32),(3.10,.32)],.15,'steel',.018)
    cyl('Gas chamber',(3.15,0,.31),.115,.30)
    for side in [-1,1]:
        for x in [3.08,3.16,3.24]:cyl('Gas relief recess',(x,side*.112,.325),.016,.006,'black','Y',16)
    curve('Front sling wire',[(3.31,.12,-.05),(3.31,.25,-.07),(3.31,.26,-.23),(3.31,.10,-.24)],.015,'steel',True)

    group('GasTube_04',c1)
    tube('Upper gas tube',1.18,3.17,.104,.104,'steel',cz=.31,inner=.072)
    for x in [1.20,1.31,2.98,3.06]:cyl('Gas tube ferrule',(x,0,.31),.126,.055,'blued')
    for x in [1.48,1.63,1.78,1.93,2.08,2.23,2.38,2.53,2.68,2.83]:
        for s in [-1,1]:cyl('Gas vent',(x,s*.103,.30),.018,.008,'black','Y',16)

    group('FSB_05',c1)
    cyl('Front sight barrel clamp',(4.45,0,0),.119,.19)
    cube('Front sight tower',(4.43,0,.20),(.12,.14,.33),'blued',.02)
    cyl('Windage drum',(4.43,0,.42),.073,.30,'steel','Y')
    for side in [-1,1]:
        curve('Curved protective sight ear',[(4.43,side*(.075+.080*sin(a*pi/22)),.43+.20*a/22) for a in range(23)],.026,'blued')
    cyl('Front aiming post',(4.43,0,.50),.013,.16,'blued','Z',24)
    cyl('Brake spring detent',(4.69,0,.087),.015,.27,'chrome')
    cube('Bayonet lug',(4.44,0,-.15),(.20,.15,.09),'steel',.01)

    group('CleaningRod_06',c1)
    cyl('Cleaning rod',(3.00,0,-.145),.018,3.12,'blued')
    tube('Cleaning rod jag head',4.47,4.63,.034,.034,'steel',cz=-.145,inner=.018)

    group('Receiver_07',c2)
    cube('Receiver bottom',(.02,0,-.30),(2.32,.365,.065),'steel',.017)
    # Deliberately open-top prop shell with stepped right-side visual ejection recess.
    side_profile('Left stamped wall',[(-1.14,-.28),(1.18,-.28),(1.18,.23),(-1.14,.23)],.028,'steel',.014,cy=.193)
    right_wall=side_profile('Right stamped wall',[(-1.14,-.28),(1.18,-.28),(1.18,.20),(.78,.20),(.78,-.015),(-.20,-.015),(-.20,.20),(-1.14,.20)],.028,'steel',.012,cy=-.193)
    for f,hidden in [(1,False),(254,False),(255,True),(270,True),(271,False),(540,False)]:
        right_wall.hide_render=hidden;right_wall.keyframe_insert('hide_render',frame=f)
    for y in [-.151,.151]:cube('Internal guide rail',(.05,y,.115),(2.10,.041,.047),'chrome',.006)
    cube('Front trunnion',(.99,0,-.08),(.36,.35,.47),'blued',.022)
    cube('Rear trunnion',(-1.02,0,-.04),(.24,.35,.44),'blued',.022)
    for side in [-1,1]:
        y=side*.214
        for x,z in [(-1.035,.115),(-1.035,-.17),(.85,.12),(.91,-.15),(1.09,-.15)]:rivet(x,y,z)
        for x,z in [(-.64,-.14),(-.24,-.145),(.19,-.135)]:
            cyl('FCG decorative axis pin',(x,y,z),.032,.02,'blued','Y',24)
            cube('Axis retaining flat',(x,y+side*.012,z),(.035,.004,.007),'chrome',.001)
        ball('Embossed magazine reinforcement dimple',(.55,side*.213,-.15),(.18,.015,.064),'blued')
        curve('Stamped dimple edge',[(.55+.18*cos(j*2*pi/40),side*.216,-.15+.065*sin(j*2*pi/40)) for j in range(40)],.004,'steel',True)
    cube('Left optical mounting dovetail',(-.27,.246,-.035),(.98,.064,.12),'blued',.01)
    for x in [-.62,.02]:cyl('Rail screw',(x,.285,-.035),.024,.015,'chrome','Y',24)
    text('Factory year proof','1968',(.83,.227,-.055),.069,'mark',1)
    curve('Triangle cold stamp',[(.85,.228,.04),(.98,.228,.19),(1.10,.228,.04)],.003,'mark',True)
    curve('Arrow cold stamp',[(.98,.231,.055),(.98,.231,.145),(.955,.231,.116),(.98,.231,.145),(1.005,.231,.116)],.003,'mark')
    text('Selector Safe mark','SAFE',(-.01,-.216,.075),.056)
    text('Selector Auto mark','АВ',(.10,-.219,-.022),.064)
    text('Selector Semi mark','ОД',(.12,-.219,-.121),.064)
    curve('Selector detent scratch',[(.52*cos(a)-.62,-.218,.12-.52*sin(a)) for a in [j*.006 for j in range(70)]],.0015,'chrome')

    group('RSB_08',c2)
    cube('Rear sight saddle',(1.13,0,.31),(.38,.30,.24),'blued',.025)
    cube('Tangent sight leaf',(1.26,0,.462),(.68,.19,.035),'blued',.008)
    for y in [-.069,.069]:cube('Rear U notch shoulder',(.952,y,.512),(.065,.061,.082),'steel',.005)
    cube('Sight range slider',(1.38,0,.50),(.105,.235,.06),'steel',.01)
    for i in range(1,11):
        x=1.02+i*.047
        for s in [-1,1]:cube('Sight graduation',(x,s*.073,.482),(.005,.025,.002),'mark',0)
    text('Sight graduations','1 2 3 4 5 6 7 8 9',(1.055,-.055,.486),.027)
    cyl('Gas lock cam pivot',(1.21,-.181,.30),.043,.03,'steel','Y')
    curve('Gas tube lock lever',[(1.21,-.205,.30),(1.32,-.205,.38),(1.43,-.205,.39)],.018,'blued')

    dust=group('DustCover_09',c2,p=(1.04,0,.23))
    # Arched receiver cover, open at ejection side.
    vs=[];nx=14;na=20
    for i in range(nx+1):
        x=-1.16+2.19*i/nx
        for j in range(na+1):
            a=pi*j/na;vs.append((x,.20*cos(a),.20+.16*sin(a)))
    fs=[(i*(na+1)+j,(i+1)*(na+1)+j,(i+1)*(na+1)+j+1,i*(na+1)+j+1) for i in range(nx) for j in range(na)]
    me=bpy.data.meshes.new('Ribbed top cover');me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new('Arched stamped dust cover',me);finish(o,o.name,(0,0,0),'steel')
    solid=o.modifiers.new('Sheet thickness','SOLIDIFY');solid.thickness=.016
    for y in [-.13,-.065,0,.065,.13]:
        z=.20+.16*math.sqrt(1-(y/.20)**2)
        curve('Longitudinal cover rib',[(-1.09,y,z),(0.83,y,z)],.009,'blued')
    cube('Rear spring latch',(-1.15,0,.27),(.12,.11,.09),'steel',.012)
    dust.rotation_euler[1]=0
    for f,a in [(1,-26),(128,-26),(146,-26),(151,0),(254,0),(255,-31),(270,-31),(271,0)]:
        dust.rotation_euler[1]=math.radians(a);dust.keyframe_insert('rotation_euler',frame=f)

    group('TriggerGuard_10',c2)
    curve('Riveted trigger guard',[(-.83,0,-.34),(-.79,0,-.68),(-.65,0,-.75),(-.06,0,-.75),(.10,0,-.64),(.12,0,-.34)],.033,'blued')
    cube('Magazine catch housing',(.22,0,-.42),(.18,.22,.20),'steel',.016)
    cube('Magazine paddle',(.15,0,-.58),(.10,.26,.15),'blued',.018)
    for i in range(5):cube('Paddle grip serration',(.089,0,-.52-i*.023),(.006,.24,.008),'steel',.002)
    cyl('Paddle hinge pin',(.23,0,-.40),.033,.28,'chrome','Y')
    curve('Catch torsion spring',[(.23+.054*cos(t*2*pi/16),-.075+.15*t/80,-.40+.054*sin(t*2*pi/16)) for t in range(81)],.007,'chrome')

    selector=group('Selector_11',c2,p=(-.68,-.238,.11))
    cyl('Selector keyhole pivot',(-.68,-.245,.11),.091,.025,'blued','Y')
    side_profile('Stamped selector blade',[(-.70,.15),(.59,.15),(.66,.11),(.66,.045),(-.59,.04)],.018,'blued',.012,cy=-.254)
    cube('Selector finger shelf',(.56,-.29,.11),(.17,.12,.055),'steel',.009)
    ball('Selector detent dome',(.54,-.27,.10),(.031,.014,.027),'steel')
    for f,a in [(1,0),(194,0),(198,21.5),(409,21.5),(414,11.5),(508,11.5),(514,0),(540,0)]:
        selector.rotation_euler[1]=math.radians(a);selector.keyframe_insert('rotation_euler',frame=f)

    carrier=group('BoltCarrier_12',c3)
    cube('Bolt carrier cosmetic body',(.31,0,.13),(.78,.22,.17),'blued',.026)
    cyl('Long stroke chrome piston',(1.61,0,.31),.043,1.96,'chrome')
    cyl('Carbon piston head',(2.66,0,.31),.082,.20,'blued')
    for x in [2.60,2.65,2.70]:cyl('Piston seal groove',(x,0,.31),.087,.014,'chrome')
    curve('Curved charging handle',[(.38,-.10,.17),(.38,-.27,.17),(.31,-.35,.19),(.22,-.38,.20)],.034,'blued')
    ball('Charging handle knob',(.22,-.38,.20),(.064,.053,.042),'blued')
    curve('Cosmetic carrier cam track',[(-.04,-.115,.10),(.20,-.115,.10),(.34,-.115,.16),(.60,-.115,.16)],.011,'chrome')
    for f,x in [(1,0),(208,0),(213,-.65),(217,-.65),(221,0),(270,0),(274,-.61),(282,0),(431,0),(435,-.61),(442,0),(443,0),(447,-.61),(454,0),(465,0),(469,-.61),(476,0),(477,0),(481,-.61),(489,0),(540,0)]:
        carrier.location.x=x;carrier.keyframe_insert('location',frame=f)

    bolt=group('BoltHead_13',c3)
    cyl('Cosmetic bolt head',(.77,0,-.005),.075,.25,'chrome')
    for z in [-.075,.075]:cube('Cosmetic locking projection',(.79,0,z),(.08,.09,.046),'blued',.009)
    cube('Extractor recess',(.84,-.065,.0),(.10,.025,.035),'black',.004)
    cyl('Firing pin tail',(.48,0,0),.015,.18,'chrome')
    for f,a in [(1,0),(209,0),(213,35),(217,35),(221,0),(264,0),(274,35),(282,0)]:bolt.rotation_euler[0]=math.radians(a);bolt.keyframe_insert('rotation_euler',frame=f)

    spring=group('RecoilSpring_14',c3)
    cyl('Guide rod',(-.43,0,.18),.017,1.25,'chrome')
    helix('Recoil music wire',-1.04,1.18,.068,26,.007,cz=.18)
    cube('Spring rear square tang',(-1.12,0,.235),(.14,.10,.08),'steel',.009)

    hammer=group('Hammer_15',c3,p=(-.44,0,-.115))
    side_profile('Cosmetic hammer silhouette',[(-.50,-.18),(-.34,-.18),(-.25,.02),(-.17,.08),(-.25,.18),(-.41,.15),(-.48,.01)],.13,'blued',.018)
    cyl('Hammer visible axis',(-.44,0,-.115),.043,.27,'chrome','Y')
    for f,a in [(1,-58),(259,-58),(263,-58),(264,0),(275,-58),(431,-58),(432,0),(436,-58),(443,-58),(444,0),(448,-58),(465,-58),(466,0),(470,-58),(477,-58),(478,0),(482,-58)]:
        hammer.rotation_euler[1]=math.radians(a);hammer.keyframe_insert('rotation_euler',frame=f)
    group('HammerSpring_16',c3)
    for side in [-1,1]:
        curve('Braided torsion spring',[( -.44+.069*cos(j*2*pi/18),side*.08+side*.04*j/54,-.115+.069*sin(j*2*pi/18)) for j in range(55)],.008,'chrome')
        curve('Spring arm',[(-.44,side*.11,-.17),(-.72,side*.11,-.25),(-.85,side*.11,-.22)],.008,'chrome')

    trigger=group('Trigger_17',c3,p=(-.62,0,-.29))
    curve('Curved trigger bow',[(-.62,0,-.29),(-.63,0,-.40),(-.57,0,-.54),(-.49,0,-.58)],.034,'blued')
    cube('Disconnector cosmetic',(-.48,0,-.24),(.20,.09,.055),'steel',.008)
    for side in [-1,1]:curve('Dual hook visual',[(-.62,side*.065,-.25),(-.59,side*.065,-.12),(-.49,side*.065,-.11)],.018,'blued')
    for f,a in [(1,0),(258,0),(264,14.5),(285,0),(430,0),(432,14.5),(486,14.5),(493,0)]:trigger.rotation_euler[1]=math.radians(a);trigger.keyframe_insert('rotation_euler',frame=f)

    group('Buttstock_18',c4)
    side_profile('Sculpted shellac laminated birch buttstock',[(-3.80,.14),(-3.61,.24),(-2.90,.26),(-2.05,.17),(-1.15,.13),(-1.13,-.23),(-1.77,-.29),(-2.42,-.65),(-3.73,-.72),(-3.85,-.59)],.40,'wood',.075)
    side_profile('Steel buttplate',[(-3.84,.14),(-3.77,.14),(-3.72,-.66),(-3.84,-.69),(-3.90,-.56)],.42,'blued',.019)
    for z in [-.51,-.40,-.29,-.18,-.07,.04]:curve('Buttplate grip groove',[(-3.875,-.19,z),(-3.875,.19,z)],.007,'steel')
    for z in [-.50,.02]:
        cyl('Buttplate screw',(-3.883,0,z),.035,.018,'steel','X',24)
        cube('Screw slot',(-3.897,0,z),(.003,.045,.007),'black',.001)
    cube('Cleaning kit trapdoor',(-3.89,0,-.23),(.023,.18,.23),'steel',.018)
    curve('Buttstock sling swivel',[(-2.98,.23,-.29),(-3.18,.23,-.29),(-3.23,.28,-.40),(-2.93,.28,-.40)],.014,'blued',True)
    for x in [-1.36,-1.69]:cyl('Tang screw',(x,0,.17),.030,.014,'blued','Z',24)

    group('LowerHandguard_19',c4)
    side_profile('Lower birch handguard',[(1.31,-.11),(1.46,-.04),(2.78,-.05),(2.93,-.15),(2.86,-.35),(2.67,-.39),(1.52,-.39),(1.30,-.29)],.37,'wood',.063)
    for s in [-1,1]:
        curve('Handguard finger groove',[(1.54,s*.192,-.23),(1.90,s*.203,-.255),(2.48,s*.198,-.23),(2.68,s*.18,-.21)],.018,'wood')
        for x in [1.64,1.94,2.24,2.54]:
            side_profile('Handguard ventilation shadow',[(x,-.08),(x+.17,-.08),(x+.17,-.145),(x,-.145)],.007,'black',.018,cy=s*.187)
    for x in [1.33,2.91]:cube('Handguard steel ferrule',(x,0,-.20),(.075,.40,.33),'blued',.027)
    curve('Handguard retainer cam',[(2.94,-.21,-.16),(3.05,-.23,-.10),(3.12,-.23,-.12)],.014,'steel')

    group('UpperHandguard_20',c4)
    # Elliptical wooden half shell around gas tube.
    vs=[];nx=16;na=20
    for i in range(nx+1):
        x=1.45+1.32*i/nx;f=.92+.08*sin(pi*i/nx)
        for j in range(na+1):
            a=pi*j/na;vs.append((x,.165*f*cos(a),.235+.18*f*sin(a)))
    fs=[(i*(na+1)+j,(i+1)*(na+1)+j,(i+1)*(na+1)+j+1,i*(na+1)+j+1) for i in range(nx) for j in range(na)]
    me=bpy.data.meshes.new('Upper wood handguard');me.from_pydata(vs,[],fs);me.update();o=bpy.data.objects.new('Arched birch upper handguard',me);finish(o,o.name,(0,0,0),'wood')
    so=o.modifiers.new('Wood shell thickness','SOLIDIFY');so.thickness=.035
    for f in me.polygons:f.use_smooth=True
    for x in [1.45,2.77]:cyl('Upper handguard end ferrule',(x,0,.25),.18,.055,'blued')

    group('PistolGrip_21',c4)
    side_profile('Molded reddish Bakelite grip',[(-.93,-.28),(-.52,-.30),(-.76,-1.18),(-1.12,-1.25),(-1.29,-1.12)],.28,'bakelite',.043)
    cube('Grip steel ferrule',(-.76,0,-.32),(.45,.31,.08),'blued',.016)
    for s in [-1,1]:
        for i in range(14):
            z=-.50-i*.043;x=-.77-(abs(z)-.5)*.30
            curve('Raised Bakelite checkering',[(x-.11,s*.148,z-.038),(x+.07,s*.148,z+.038)],.0029,'bakelite')
            curve('Raised Bakelite crosscheck',[(x-.11,s*.148,z+.038),(x+.07,s*.148,z-.038)],.0029,'bakelite')
    cyl('Grip bottom screw',(-1.0,0,-1.229),.034,.016,'steel','Z',24)

    mag=group('Magazine_22',c5,p=(.61,0,-.25))
    # Convex-curved ribbed magazine profile, viewed on right flank.
    outer=[(.31,-.27),(.90,-.27),(.94,-.58),(1.04,-.93),(1.20,-1.25),(1.37,-1.49),(1.53,-1.66),(1.22,-1.94),(.93,-1.76),(.72,-1.49),(.54,-1.14),(.40,-.76)]
    side_profile('Curved stamped steel magazine body',outer,.29,'steel',.030)
    for s in [-1,1]:
        for k in range(5):
            dx=-.02+k*.105
            curve('Long magazine pressed rib',[(.42+dx,s*.153,-.47),(.46+dx,s*.158,-.78),(.58+dx,s*.159,-1.10),(.76+dx,s*.158,-1.42),(1.07+dx,s*.15,-1.74)],.017,'blued')
        for x,z in [(1.05,-1.66),(1.15,-1.75)]:cyl('Magazine spot weld',(x,s*.152,z),.012,.008,'blued','Y',16)
    curve('Magazine front seam',[(.90,-.0,-.31),(.97,0,-.70),(1.14,0,-1.16),(1.49,0,-1.66)],.014,'blued')
    curve('Magazine rear spine',[(.32,0,-.30),(.40,0,-.79),(.57,0,-1.24),(.91,0,-1.76),(1.22,0,-1.94)],.013,'blued')
    side_profile('Magazine floorplate',[(1.20,-1.96),(1.57,-1.67),(1.54,-1.62),(1.16,-1.90)],.34,'blued',.016)
    cube('Magazine front lug',(.85,0,-.22),(.17,.15,.10),'blued',.01)
    cube('Magazine rear locking tooth',(.28,0,-.31),(.12,.16,.13),'blued',.01)
    cyl('Magazine witness recess',(1.08,-.159,-1.60),.021,.009,'black','Y',20)
    text('Magazine witness numeral','30',(1.12,-.162,-1.65),.045)
    for f,a in [(1,24),(160,24),(175,0),(540,0)]:mag.rotation_euler[1]=math.radians(a);mag.keyframe_insert('rotation_euler',frame=f)

    group('MagAmmo_23',c5)
    for j in range(4):
        x=.56+.028*j;y=(-1 if j%2 else 1)*.073;z=-.24-j*.054
        tube('Top staggered brass cartridge',x-.17,x+.15,.044,.040,'brass',cy=y,cz=z,inner=.001,n=24)
        bpy.ops.mesh.primitive_uv_sphere_add(segments=24,ring_count=12,radius=1);o=bpy.context.object;o.scale=(.13,.039,.039)
        finish(o,'Copper cartridge nose',(x+.23,y,z),'copper')
        for f,s in [(1,1),(169,1),(181,0),(540,0)]:o.scale=(.13*s,.039*s,.039*s);o.keyframe_insert('scale',frame=f)

    # Assembly choreography: groups share cosmetic home poses and ease into place.
    schedule={
      'Receiver_07':(1,14,(0,0,0)), 'TriggerGuard_10':(8,26,(0,0,-.62)),
      'Trigger_17':(31,44,(-.10,-.10,.77)), 'Hammer_15':(36,50,(0,0,1.08)), 'HammerSpring_16':(43,57,(0,.25,1.23)), 'RSB_08':(48,60,(0,0,1.02)),
      'Barrel_01':(62,74,(1.9,0,.22)), 'LowerHandguard_19':(71,82,(0,-.3,-.67)), 'GasBlock_03':(75,86,(.20,0,.75)), 'GasTube_04':(81,93,(0,0,1.02)), 'UpperHandguard_20':(83,96,(0,0,1.20)), 'FSB_05':(88,99,(.65,0,.79)), 'CleaningRod_06':(91,104,(.8,-.25,-.5)), 'MuzzleBrake_02':(94,107,(.83,0,0)),
      'Buttstock_18':(109,122,(-1.5,0,.1)), 'PistolGrip_21':(115,127,(0,.0,-.83)), 'BoltHead_13':(121,136,(0,-.5,.95)), 'BoltCarrier_12':(126,141,(0,.0,1.06)), 'RecoilSpring_14':(135,146,(-.55,.0,.85)), 'DustCover_09':(140,151,(0,0,.95)), 'Selector_11':(147,155,(0,-.67,.0)), 'Magazine_22':(159,178,(0,0,-.62)), 'MagAmmo_23':(159,178,(0,0,-.62))}
    for name,(f0,f1,offset) in schedule.items():
        obj=groups[name];home=Vector(obj.location)
        # carrier location was animated above; its assembly motion merges via additive root.
        if name=='BoltCarrier_12':home=Vector((0,0,0))
        for f,loc in [(1,home+Vector(offset)),(f0,home+Vector(offset)),(f1,home)]:obj.location=loc;obj.keyframe_insert('location',frame=f)
        if name=='BoltCarrier_12':
            obj.location=home;obj.keyframe_insert('location',frame=188)
    # 720-degree visual thread-on spin at compensator insertion.
    for f,a in [(1,0),(94,0),(107,720),(540,720)]:muzzle.rotation_euler[0]=math.radians(a);muzzle.keyframe_insert('rotation_euler',frame=f)
    for f in [1,250,540]:root.location=(0,0,0);root.rotation_euler=(0,0,0);root.keyframe_insert('location',frame=f);root.keyframe_insert('rotation_euler',frame=f)
    for f in [271,432,444,466,478]:
        for ff,dx,a in [(f-1,0,0),(f+1,-.09,-.9),(f+5,-.025,-.25),(f+9,0,0)]:
            root.location=(dx,0,0);root.rotation_euler=(0,math.radians(a),0);root.keyframe_insert('location',frame=ff);root.keyframe_insert('rotation_euler',frame=ff)
    bpy.context.scene.frame_set(188)
    return {'root':root,'groups':groups,'selector':selector,'carrier':carrier,'dust_cover':dust,'hammer':hammer,'trigger':trigger,'muzzle':(5.22,0,0),'ejection':(.25,-.27,.16),'sight_rear':(.95,0,.55),'sight_front':(4.43,0,.55)}
