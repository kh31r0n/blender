import bpy,sys,csv,math,random
from math import sin,cos,pi
from pathlib import Path
from mathutils import Vector
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D.parent),str(D.parent/'valle')]
import relieve as R
bpy.ops.wm.read_factory_settings(use_empty=True)
s=bpy.context.scene
s.name='Tentaciones | 21m13 – 23m34'
s.render.engine='BLENDER_EEVEE'
s.render.fps=24
s.frame_end=3384
s.eevee.taa_render_samples=24
s.view_settings.view_transform='Standard'
s.world=bpy.data.worlds.new('Luz de relleno')
s.world.color=(.23,.24,.32)
s.render.resolution_x,s.render.resolution_y=1920,1080
s.render.resolution_percentage=100
s.render.filepath='//salida/'
def grupo(n):
    return R.coleccion(n,s.collection)
def rgb(h):
    return tuple((v/255)**2.2 for v in bytes.fromhex(h))+(1,)
def material(n,c,scale=3):
    m=bpy.data.materials.new(n)
    m.diffuse_color=rgb(c)
    m.use_nodes=True
    nt=m.node_tree
    nt.nodes.clear()
    def node(t,x,y=0):
        a=nt.nodes.new('ShaderNode'+t)
        a.location=x,y
        return a
    def link(a,b,i,j=0):nt.links.new(a.outputs[j],b.inputs[i])
    out=node('OutputMaterial',740)
    if scale==0:
        tex=node('TexImage',100)
        tex.image=bpy.data.images.load(str(D/f'cielo{k}.jpg'))
        tex.image.pack()
        shader=node('Emission',520)
        link(tex,shader,0)
    else:
        geo=node('NewGeometry',-950)
        noise=node('TexNoise',-720)
        link(geo,noise,0)
        noise.inputs['Scale'].default_value=scale
        noise.inputs['Detail'].default_value=7
        noise.inputs['Roughness'].default_value=.69
        ramp=node('ValToRGB',-430)
        link(noise,ramp,0)
        rr=ramp.color_ramp
        rr.elements.remove(rr.elements[1])
        for j,(pos,v) in enumerate([(.28,.33),(.43,.64),(.46,.85),(.53,1),(.56,1.18),(.68,1.48)]):
            a=rr.elements.new(pos) if j else rr.elements[0]
            a.position=pos
            a.color=tuple(v*q for q in rgb(c)[:3])+(1,)
        bump=node('Bump',-140,-200)
        link(noise,bump,'Height')
        bump.inputs['Strength'].default_value=.32
        bump.inputs['Distance'].default_value=.09/scale
        bs=node('BsdfDiffuse',120)
        link(ramp,bs,0)
        link(bump,bs,'Normal')
        em=node('Emission',120,175)
        link(ramp,em,0)
        em.inputs[1].default_value=.21
        shader=node('AddShader',495)
        link(bs,shader,0)
        link(em,shader,1)
    if scale and k in (0,1,2,3,4):
        cam=node('CameraData',-180,490)
        falloff=node('MapRange',90,490)
        link(cam,falloff,0,'View Distance')
        falloff.inputs[1].default_value=5
        falloff.inputs[2].default_value=165
        falloff.inputs[4].default_value=[.53,.42,.77,.74,.52][k]
        haze=node('Emission',350,370)
        haze.inputs[0].default_value=rgb(['ffe1b2','3c5184','eaa96e','cc6278','f79283'][k])
        mix=node('MixShader',740)
        link(falloff,mix,0)
        link(shader,mix,1)
        link(haze,mix,2)
        shader=mix
        out.location.x=980
    link(shader,out,0)
    return m
C=grupo('00 · Sol y cámaras')
sun=bpy.data.lights.new('Sol rasante','SUN')
sun.energy=4.3
sun.angle=.046
R.objeto('Sol',sun,C).rotation_euler=Vector((-.8,.44,-.78)).to_track_quat('-Z','Y').to_euler()
def mesh(n,v,f,m):
    a=R.Malla()
    a.vertices=v
    a.caras=f
    return a.crear(n,G,m,(X,0,0))
def box(n,x,y,z,w,d,h,m,b=.0):
    v=[(i*w/2,j*d/2,l*h/2) for l in (-1,1) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    o=mesh(n,v,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],m)
    o.location=(X+x,y,z)
    if b:
        mod=o.modifiers.new('Aristas gastadas','BEVEL')
        mod.width=b
        mod.segments=2
    return o
def sky():
    o=mesh('Celaje', [(-270,250,-124),(270,250,-124),(270,250,146),(-270,250,146)],[(0,1,2,3)],material('Cielo '+str(k),'ffffff',0))
    uv=o.data.uv_layers.new()
    for i,p in enumerate([(0,0),(1,0),(1,1),(0,1)]):uv.data[i].uv=p
    o.visible_shadow=False
def sierras():
    for j,(y,m) in enumerate(zip([23,50,94,158],pal[1:])):
        a=R.Malla()
        for i in range(301):
            x=(i-150)*y/125
            h=y*(.012*j+.015*sin(i*.09+j)+.009*cos(i*.17-j)+.004*sin(i*.44)+r.uniform(-.003,.003))
            for l in range(6):
                a.punto((x,y*(.52+l*.096+r.uniform(-.029,.029)),(h+y*.088)*l/5-y*.088+r.uniform(-.004,.004)*y))
                if l and i:
                    q=len(a.vertices)-1
                    a.caras.extend([(q-7,q-1,q),(q-7,q,q-6)])
        o=a.crear('Cordillera '+str(j+1),G,material('Estrato '+str(j),m,.36),(X,0,0),True)
        if k==2:o.location.y+=86
def desierto():
    global r
    r=random.Random(141)
    sierras()
    suelo=material('Caliza pulverizada',pal[0],2.7)
    roca=material('Caliza estriada',pal[1],4)
    box('Meseta',0,0,-.31,38,30,.62,suelo)
    a=R.Malla()
    R.roca(a,r,(-1.1,1.26,-.07),1.39,1.08,2.12,.27)
    o=a.crear('Roca de abrigo',G,suelo,(X,0,0))
    mod=o.modifiers.new('Erosión','BEVEL')
    mod.width=.16
    mod.segments=3
    mod=o.modifiers.new('Facetas','SUBSURF')
    mod.subdivision_type='CATMULL_CLARK'
    mod.render_levels=mod.levels=2
    mod=o.modifiers.new('Desconchados','DISPLACE')
    mod.texture=bpy.data.textures.new('Vetas','CLOUDS')
    mod.texture.noise_scale=.28
    mod.strength=.058
    a=R.Malla()
    for i in range(1450):
        x,y=r.uniform(-10,10),r.uniform(-5,11)
        w=.011+.17*r.random()**5
        if y>4 or abs(x)>5:w*=5
        if abs(x)<2.8 and y<1:w*=.24
        R.roca(a,r,(x,y,0),w,.7*w,w*r.uniform(.18,.72),r.random()*6,'chica')
    for i in range(125):
        x,y=r.uniform(-19,19),r.uniform(11,15)
        R.roca(a,r,(x,y,-.27),1.8,1.6,r.uniform(.39,1.31),.2,'chica')
    a.crear('Cascajo y lajas',G,roca,(X,0,0))
    a=R.Malla()
    for i in range(200):
        x,y=r.uniform(-9,9),r.uniform(-3,9)
        if abs(x)<3 and y<1:continue
        for l in range(11):
            q=len(a.vertices)
            t=r.uniform(-.1,.1)
            a.vertices.extend([(x+t,y,0),(x+t+.019,y,.001),(x+t*1.8,y+.08,r.uniform(.04,.21))])
            a.caras.append((q,q+1,q+2))
    a.crear('Esparto',G,material('Hierba seca',pal[2]),(X,0,0))
    if k==0:
        huella=material('Pisada','c6a57c',16)
        for x,y in [(-.13,-1.65),(.13,-1.32)]:
            for dx,dy,w,d in [(0,-.064,.035,.042),(.014,0,.026,.055),(0,.05,.049,.04)]+[(.018*i-.035,.10-.004*i,.012-.001*i,.014-.001*i) for i in range(5)]:
                mesh('Impresión',[(x+dx+w*cos(i*pi/9),y+dy+d*sin(i*pi/9),.001) for i in range(18)],[tuple(range(18))],huella)
        a=R.Malla()
        R.roca(a,r,(0,-.7,.002),.114,.09,.083,0)
        a.crear('Piedra suelta',G,material('Ocre','b67d4e'),(X,0,0))
def terraza():
    sierras()
    cal=[material('Sillar',c,2.8) for c in ['efd6ac','e4bc93','ffe0b4','dec5a7']]
    wood=material('Cedro','734730')
    box('Torre',-.5,-1,-10.1,5,6,19.9,cal[1])
    for i in range(8):
        for j in range(8):
            box('Enlosado',-2.69+i*.625,-3.625+j*.75,-.09,.621,.746,.18,r.choice(cal),.013)
    for j in range(12):
        for i in range(9):
            box('Aparejo',-2,-4+i*.79+(j%2)*.395,.24+j*.48,.6,.786,.477,r.choice(cal),.016)
    for j in range(3):
        for i in range(6):
            for x,y,w,d in [(1.76,1.6-i*.8,.48,.797),(1.13-i*.8,1.76,.797,.48)]:
                box('Pretil',x,y,.124+.248*j,w,d,.246,r.choice(cal),.014)
    box('Poste',-1.45,-.45,1.6,.22,.23,3.2,wood,.014)
    box('Dintel',-.62,-.45,2.98,2.3,.27,.31,wood,.016)
    box('Tornapunta',-.86,-.45,2.32,.16,.19,1.65,wood,.009).rotation_euler.y=.71
    box('Alero',-.76,-1.32,3.21,2.9,3.6,.22,wood)
    for i in range(3):
        box('Tablón',-1.21+i*.16,1.39,.08+i*.06,.19,.87,.13,wood,.01).rotation_euler.z=1.3+i*.24
    with bpy.data.libraries.load(str(D.parent/'templo/Templo_de_Jerusalen_v2.blend')) as (src,dst):
        dst.meshes=[n for n in src.meshes if n.startswith('Casa de azotea')]
    casas=dst.meshes
    print('Casas',len(casas),flush=True)
    assert casas
    for me in casas:
        for j,m in enumerate(me.materials):
            me.materials[j]=wood if any(q in m.name.lower() for q in ['vano','madera','cedro']) else r.choice(cal)
    arbol=R.Malla()
    for i in range(-11,19):
        for j in range(24):
            x=i*3.6+sin(j*.37)*1.9
            y=9+j*3.7
            z=-15+.085*y+1.6*sin(i*.45+j*.18)
            if abs(i-5-3*cos(.19*j))<1.1 or r.random()<.28:
                box('Huerta',x,y,z-6,4.3,4,12,cal[2])
                for _ in range(5):
                    R.roca(arbol,r,(x+r.uniform(-2,2),y+r.uniform(-2,2),z),.53,.55,r.uniform(.7,2.25),0,'chica')
                continue
            o=R.objeto('Barrio',r.choice(casas),G,(X+x,y,z))
            o.scale=(.32,)*3
            o.rotation_euler.z=r.uniform(-.29,.29)
            box('Bancal',x,y,z-6,4.3,4,12,cal[1])
    arbol.crear('Cipreses',G,material('Ciprés','424a39'),(X,0,0),True)
    box('Valle del Cedrón',0,44,-19,190,140,1,material('Oliva','766743'))
def cumbre():
    a=R.Malla()
    for i in range(140):
        x,y=r.uniform(-7,7),r.uniform(-4,2)
        R.roca(a,r,(x,y,-.53),1,.85,.57+r.random()*.21,0,'chica')
    a.crear('Cresta',G,material('Cima','563552'),(X,0,-.18))
    tierras=[material('Campiña',c,.26) for c in ['a95d60','b9715d','ad715b','957054','8d5773']]
    box('Llanura',0,105,-19,290,190,1,tierras[1])
    for i in range(-16,17):
        for j in range(19):
            x,y=6*i,21+8*j
            box('Cultivo',x+4*sin(j*.4),y+r.uniform(-1,1),-18.56+r.uniform(-.04,.04),r.uniform(4,10),r.uniform(5,10),.18,r.choice(tierras)).rotation_euler.z=.27*sin(j*.56)
    for j in range(150):
        box('Río',-17+6*sin(j*.12),20+j,-18.34,2.7,1.12,.06,tierras[4])
    for j,hue in enumerate(['a65563','ac556b','bf626c']):
        a=R.Malla()
        for i in range(201):
            x=i-100
            h=4+2.2*j+1.74*sin(.14*i+j)+1.2*sin(.31*i)+r.random()
            for l in range(6):
                a.punto((x,128+j*18+4*l+r.random()*3,-19.6+h*l/5+r.random()))
                if l and i:
                    q=len(a.vertices)-1
                    a.caras.append((q-7,q-1,q,q-6))
        a.crear('Sierra velada',G,material('Bruma',hue,.32),(X,0,0),True)
    oro=material('Arenisca','ef945d',.23)
    for x,y,w in [(13,93,5),(24,97,7),(36,103,5)]:
        mesh('Pirámide',[(x+i*w,y+j*w,-18.4) for i,j in [(-1,-1),(1,-1),(1,1),(-1,1)]]+[(x,y,-18.4+w*1.5)],[(i,(i+1)%4,4) for i in range(4)],oro)
    for i in range(380):
        box('Ciudad lejana',r.gauss(-5,7),r.gauss(65,5),-18,.77,.74,r.uniform(.6,2.8),r.choice(tierras+[oro]))
    for j,c in enumerate(['784f85','a05e88','e8969a']):
        a=R.Malla()
        for i in range(210):
            x=r.uniform(-65,65)
            y=31+sin(x*.12)*5+r.uniform(-5,5)-3*j
            R.roca(a,r,(x,y,-12-j*.2),3,2,r.uniform(1,4),0,'chica')
        o=a.crear('Mar de nubes',G,material('Nube',c,.72),(X,0,0),True)
        mod=o.modifiers.new('Cúmulos','SUBSURF')
        mod.render_levels=mod.levels=1
        mod=o.modifiers.new('Turbulencia','DISPLACE')
        mod.texture=bpy.data.textures.new('Bordes','CLOUDS')
        mod.texture.noise_scale=.56
        mod.strength=1.5
def rueda():
    m=material('Carro','814129')
    box('Polvo',0,0,-.12,14,15,.24,material('Camino','be7044'))
    box('Fondo',0,3,1,14,.3,5,m)
    for i in range(32):
        t=i*pi/16
        box('Aro',-.55+.65*sin(t),0,.68+.65*cos(t),.137,.17,.09,m,.009).rotation_euler.y=t
    for i in range(6):
        box('Radios',-.55,0,.68,.061,.09,1.24,m,.009).rotation_euler.y=i*pi/6
    box('Eje',-.55,0,.68,.18,.5,.18,m,.03)
names=['Desierto solar','Desierto lunar','Jerusalén','Cumbre','Desierto al ocaso','Carro','Negro']
for k,p in enumerate(['f7e2bd cba477 997455 d7b689 e1c4a3','536189 353e63 283052 46547d 53618a','ffffff b39775 9e7757 cca276 e6b98a','','eb9074 ae585a 7d425b b45f69 da8282','','']):
    G=grupo('%02d · %s'%(k+1,names[k]))
    X=k*800
    pal=p.split()
    if k<5:sky()
    if k<6:[desierto,desierto,terraza,cumbre,desierto,rueda][k]()
    else:box('Pausa',0,0,0,12,1,12,material('Negro','000000'))
# Coordenadas locales en metros y focal en mm
views={
'huella':((0,-2,1.35),(0,-1.5,0),54),
'valle':((.6,-10,2.05),(.6,1,1.32),32),
'camino':((1,-8,3.6),(1,3,.35),39),
'abrigo':((-.98,-3,1.25),(-.98,1,1.12),49),
'mano':((0,-1.63,.42),(0,-1.22,0),53),
'pared':((-1.04,-1.34,1.12),(-1.04,.3,1.04),58),
'duelo':((.27,-6,1.16),(.27,.2,.88),32),
'pan':((0,-1.26,.58),(0,-.7,.045),57),
'suelo':((.24,-2.2,.91),(.24,-.65,.04),47),
'perfil':((1,-4,.51),(1,0,1.24),43),
'cielo':((1,-3,.8),(1,0,1.54),61),
'lateral':((-2.75,-4,1.4),(-.76,.3,.99),45),
'contraluz':((.52,-6,.24),(.52,0,1.17),31),
'terraza':((1.25,-5.5,2.48),(.78,1,.99),30),
'muro':((.18,-2.5,1.72),(-1.18,.85,1.54),56),
'borde':((1.1,-.55,1.4),(1.83,.1,.68),55),
'vacio':((1.98,.3,1.4),(3,4,-5),32),
'pretil':((.38,-4.1,1.77),(.49,.74,1.28),37),
'horizonte':((0,-6,.84),(0,0,1.77),38),
'alto':((0,-7,1.47),(0,0,1.24),33),
'reinos':((0,1,2),(0,93,-12),38),
'egipto':((0,1,2),(8,90,-14),60),
'nubes':((0,1,2),(0,90,-9),47),
'rojo':((0,-2,1),(0,1,1.45),64),
'rueda':((0,-2,.4),(0,0,.41),42),
'polvo':((0,-1.6,.21),(0,0,.18),51),
'negro':((0,-3,0),(0,0,0),40),
'regreso':((.4,-7,1.47),(.4,0,.85),36),
'fin':((1,4,1.6),(1,20,.13),36)}
bloques=[
(0,'1 huella 48 valle 120 camino 199 abrigo'),(1,'241 valle'),
(0,'315 mano 353 abrigo 371 mano'),(1,'384 abrigo'),
(0,'399 mano 410 pared 422 mano 431 duelo 440 mano 448 huella 455 mano 461 pared 467 mano 472 abrigo 477 mano 481 lateral 485 mano 489 pared 493 mano 497 suelo 522 abrigo 586 lateral 610 pan 642 duelo 730 perfil 776 cielo 819 suelo 858 suelo 908 pan 971 pared 1005 abrigo 1053 lateral 1097 pared 1137 duelo 1197 abrigo 1264 contraluz'),
(2,'1324 terraza 1404 muro 1460 borde 1500 vacio 1536 terraza 1598 vacio 1612 pretil 1658 horizonte 1724 cielo 1766 muro 1820 borde 1837 muro 1878 pretil 1938 terraza'),
(3,'1992 alto 2096 nubes 2176 egipto 2230 rojo'),(5,'2276 rueda 2310 polvo'),
(3,'2331 reinos 2387 egipto 2441 rojo 2481 horizonte 2531 rojo'),(6,'2569 negro'),
(3,'2579 rojo 2610 reinos 2632 rojo 2710 reinos 2779 nubes'),
(4,'2886 regreso 2964 pared 3023 camino 3139 abrigo 3215 suelo 3245 abrigo'),(0,'3318 fin')]
shots=[]
for k,part in bloques:
    it=iter(part.split())
    shots.extend((int(f),k,key) for f,key in zip(it,it))
cams={}
with open(D/'planos.csv','w') as file:
    w=csv.writer(file)
    w.writerow(['plano','inicio','fin_inclusivo','TC_original_MM:SS:FF','segundos','decorado','camara','origen_X_m'])
    for i,(f,k,key) in enumerate(shots,1):
        last=shots[i][0]-1 if i<len(shots) else s.frame_end
        sec,sub=divmod(1273*24+f-1,24)
        tc=f'{sec//60:02}:{sec%60:02}:{sub:02}'
        w.writerow([i,f,last,tc,round((last-f+1)/24,4),names[k],key,k*800])
        if (k,key) not in cams:
            p,t,l=views[key]
            cam=bpy.data.cameras.new(key)
            cam.lens=l
            cam.clip_start=.018
            cam.clip_end=385
            ob=R.objeto(f'{k+1} · {key}',cam,C,Vector(p)+Vector((800*k,0,0)))
            ob.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
            cams[k,key]=ob
        m=s.timeline_markers.new(f'{i:02} {key} | {tc}',frame=f)
        m.camera=cams[k,key]
for f,n in [(1319,'Barrido'),(1987,'Barrido'),(2878,'Disolver a ocaso'),(3310,'Disolver a día')]:
    s.timeline_markers.new(n,frame=f)
s.camera=cams[0,'huella']
s.frame_set(1)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.overlay.show_overlays=False
        a.spaces.active.clip_end=6000
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Escenarios.blend'),compress=True)
