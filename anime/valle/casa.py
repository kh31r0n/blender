"""Construir sobre Valle_del_olivo_playa.blend. No cambia las colecciones anteriores."""
import sys,math,random
from pathlib import Path
import bpy
from mathutils import Vector
from math import sin,cos,pi
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parent/'templo')]
import valle,relieve as R,pintura as P,tema_anime as T,olivar as O
from canteria import Obra,M
from nodos import lin
r=random.Random(1712)
P.BRUMA=bpy.data.node_groups['Valle · Perspectiva aérea']
base=next(c for c in bpy.data.collections if c.name.startswith('VALLE '))
casa=R.coleccion('15   Casa del olivo y viñas',base)
X,Y,Z=113,86,7.18
def pos(x,y,z):return Vector((X+x,Y+y,Z+z))
def color(key,hex,scale=2,wood=False):
    m,g=P.mat('Finca · '+key,'Crema casa')
    m.diffuse_color=lin('#'+hex)
    uv=g.n('ShaderNodeNewGeometry').outputs['Position']
    u,v,w=g.xyz(uv)
    uv=g.vec(g.suma(u,g.por(v,.56)),g.suma(g.por(w,.23 if wood else 1),g.por(v,.91)),0)
    mancha=P.toque(g,uv,scale,1.27)
    grano=P.toque(g,uv,scale*7)
    luz=g.suma(P.luz(g),g.por(g.resta(mancha,.49),.31))
    pigmento=P.escala(g,m.diffuse_color[:3],g.suma(g.rampa(mancha,.29,.68,.74,1.14),g.por(g.resta(grano,.48),.25)))
    sombra=g.vm('MULTIPLY',pigmento,(.34,.31,.39))
    col=g.mezcla(g.rampa(luz,.09,.49),sombra,pigmento)
    col=P.escala(g,col,g.rampa(luz,.51,1.4,.84,1.17))
    P.termina(m,g,P.sombra(g,col,.26,.62))
    valle.ordenar(m.node_tree)
    M[key]=m
for i,h in enumerate(['e6bb84','f4d09c','d8ab77','ecc394','d2a46f','f6d5a4']):color(str(i),h,2.6)
for k,h in [('Adobe','b08254'),('Tierra','ac8046'),('Cal','ffdcab'),('Sombra','392323'),('Tinaja','aa5936'),('Paño','a56c59'),('Lino','efc895'),('Parra','71802a'),('Vid','4d602a'),('Uva','543246')]:color(k,h)
for k,h in [('Cedro','714025'),('Viga','502e1b'),('Caña','be8c4e'),('Mimbre','966132')]:color(k,h,6,True)
def montar(a,n,c,b=.008,ln=.004):
    o=a.montar(n,c,pos(0,0,0))
    if b:
        be=o.modifiers.new('Canto erosionado','BEVEL')
        be.width=b;be.segments=1
    if ln:T.linea(o,'Castaño',ln)
    return o
def muro(a,x,y,z,l,h,d=.34,eje=0,hil=3,rem=True):
    def piedra(t,alto,an,prof,hh,k):
        a.bloque(x+t*(1-eje),y+t*eje,z+alto,prof if eje else an,an if eje else prof,hh,k)
    piedra(0,0,l-.024,d-.036,h-.015,'Adobe')
    for j in range(hil):
        t=-l/2
        while t<l/2-.001:
            w=min(l/2-t,r.uniform(.43,.83))
            if l/2-t-w<.22:w=l/2-t
            piedra(t+w/2,j*h/hil,w-.008,d+r.uniform(-.012,.02),h/hil-.007,str(r.randrange(6)))
            t+=w
    if rem:
        count=max(1,round(l/.73))
        for i in range(count):piedra((i+.5)*l/count-l/2,h,l/count-.009,d+.058,.082,'1')
def viga(a,p,q,w,mat='Cedro',prof=None):
    p,q=Vector(p),Vector(q)
    i=len(a.v)
    a.bloque(0,0,0,w,prof or w,(q-p).length,mat)
    rot=(q-p).to_track_quat('Z','Y')
    a.v[i:]=[p+rot@Vector(v) for v in a.v[i:]]
patio=R.coleccion('01  Patio y escaleras',casa)
c=R.coleccion('02  Vivienda de caliza',casa)
porche=R.coleccion('03  Porche de cañizo',casa)
ajuar=R.coleccion('04  Banco, vasijas y tejidos',casa)
vinas=R.coleccion('05  Bancales de vid',casa)
a=Obra()
a.bloque(-2,-.4,-5.55,15.8,11.4,5.43,'Adobe')
a.bloque(1.8,-.4,-.14,8.2,11.4,.097,'Adobe')
for j in range(20):
    y=-6.1+(j+.5)*.57
    x=-2.26
    while x<5.89:
        w=min(r.uniform(.54,1.15),5.9-x)
        if 5.9-x-w<.22:w=5.9-x
        a.bloque(x+w/2,y,-.06,w-.008,.563,.06+r.uniform(-.004,.004),str(r.choice([0,1,3,5])))
        x+=w
montar(a,'Enlosado y cimientos',patio,.006,0)
a=Obra()
for x,l in [(-4.69,10.42),(4.04,3.72)]:muro(a,x,5.16,-4.8,l,5.24,.34,0,18)
muro(a,5.75,-.4,-3.7,10.78,4.45,.33,1,16)
for x,l in [(-6.03,7.74),(2.94,5.9)]:muro(a,x,-5.94,-1.6,l,2.28,.32,0,8)
muro(a,-9.75,-.4,-3,10.8,3.66,.32,1,13)
for i in range(5):a.bloque(1.35,5.13+i*.34,-4.9,1.69,.344,4.89-i*.16,'1')
montar(a,'Pretiles, albardillas y salida al viñedo',patio,.014)
a=Obra()
a.bloque(-6.1,-.32,-.13,7.94,9.4,.63,'0')
for j in range(3):a.bloque(-1.53-.30*j,-1.19,0,.31,1.74,.165*(1+j),'1')
for y,l in [(-3.5,2.74),(2.06,4.6)]:muro(a,-2.24,y,.50,l,.76,.36,1)
montar(a,'Zaguán y tres peldaños',porche,.018)
a=Obra()
# Puerta y ventanas con huecos de obra.
for y,l in [(-3.43,3.14),(1.96,4.88)]:muro(a,-4.17,y,.5,l,3.24,.38,1,11,False)
muro(a,-4.17,-1.17,2.75,1.38,.99,.38,1,3,False)
for y in [-4.83,4.22]:
    for x,l in [(-8.8,2.4),(-5.62,2.52)]:muro(a,x,y,.5,l,3.24,.35,0,11,False)
    for z,h in [(.5,1.26),(2.77,.97)]:muro(a,-7.24,y,z,.72,h,.35,0,4,False)
muro(a,-9.81,-.32,.5,8.72,3.24,.38,1,11,False)
a.bloque(-7,-.3,3.74,6.16,9.54,.16,'1')
for y in [-4.91,4.31]:muro(a,-7,y,3.9,6.07,.34,.28,0,1)
for x in [-9.9,-4.1]:muro(a,x,-.3,3.9,8.94,.34,.28,1,1)
montar(a,'Casa de piedra · Azotea',c,.015)
a=Obra()
for i in range(9):a.bloque(-4.22,-1.84+(i+.5)*.15,.50,.12,.144,2.23,'Cedro' if i%3 else 'Viga')
for y in [-1.91,-.41]:a.bloque(-3.96,y,.49,.19,.15,2.36,'Viga')
for z in [.79,2.25,2.73]:a.bloque(-4 if z>2.7 else -4.12,-1.16,z,.24 if z>2.7 else .05,1.94 if z>2.7 else 1.32,.13,'Cedro')
for y in [-4.83,4.22]:
    a.bloque(-7.24,y,1.74,.85,.13,1.04,'Sombra')
    for x in [-7.5,-7.24,-6.98]:a.bloque(x,y-.09,1.74,.045,.06,1,'Cedro')
    for z in [1.66,2.76]:a.bloque(-7.24,y,z,1.08,.5,.10,'Cedro')
montar(a,'Puerta entablada y celosías',c)
a=Obra()
for y in [-4.86,-2.18,1.09,4.29]:
    a.bloque(-2.19,y,.48,.17,.17,2.43,'Cedro')
    for lado in [-1,1]:viga(a,(-2.19,y,2.49),(-2.19,y+lado*.4,2.88),.09)
a.bloque(-2.19,-.28,2.82,.19,9.98,.18,'Viga')
for i in range(22):
    y=-5.14+i*.46
    viga(a,(-4.3,y,3.44),(-1.69,y,2.95),.112,'Cedro')
for i in range(55):
    x=-4.17+.045*i
    a.bloque(x,-.32,3.51-(x+4.17)*.188,.048,10.02+r.uniform(-.09,.09),r.uniform(.047,.076),r.choice(['Caña','Mimbre','Caña']))
for y in [-5.15,-2.2,1.1,4.53]:viga(a,(-4.22,y,3.61),(-1.65,y,3.13),.09)
montar(a,'Tejadillo · Postes, vigas y cañas',porche,.006,.003)
a=Obra()
for x,y,s in [(-2.91,-2.66,.72),(-2.95,-3.08,1),(-3.46,3.2,1.12),(-6.8,-5.45,1),(-6.3,-5.5,.71),(-1.42,4.5,.88)]:
    a.torno(x,y,.5 if y>-5 and x<-2 else 0,[(s*h,s*w) for h,w in [(0,.12),(.06,.16),(.28,.24),(.45,.21),(.56,.13),(.62,.14),(.65,.16),(.68,.16),(.68,.115),(.57,.106),(.45,.16),(.17,.13)]],'Tinaja',16)
for y in [2.36,3.85]:a.bloque(-1.74,y,0,.32,.22,.35,'2')
a.bloque(-1.74,3.12,.35,.46,2.18,.105,'Cedro')
for i in range(9):
    a.torno(-1.31,-2.37,i*.042,[(0,.22+.008*i),(.039,.224+.008*i)],'Mimbre' if i%2 else 'Caña')
a.torno(-1.31,-2.37,.379,[(0,.288),(.034,.292),(.035,.25),(-.014,.25)],'Caña')
a.torno(-1.31,-2.37,.373,[(0,.249),(.002,.249)],'Sombra')
for i in range(19):
    t=i*2.4
    d=.045*(i**.5)
    a.torno(-1.31+d*cos(t),-2.37+d*sin(t),.38+.058*(1-d/.2),[(0,.04),(.04,.062),(.081,.042),(.092,.015)],'Tinaja' if i%3 else 'Parra',9)
for y in [.42,.98]:
    a.bloque(-2.24,y,1.348,.52,.56,.03,'Paño')
    for i in range(10):
        a.bloque(-2.006+.015*sin(i*2),y-.25+i*.056,.745,.033,.058,.61+.03*cos(i),'Paño' if i!=1 else 'Lino')
montar(a,'Cántaros, cesto, manta y banco',ajuar,.005,.003)
a=Obra()
a.bloque(4.21,3.37,0,2.66,2.97,.135,'Tierra')
muro(a,2.89,3.4,0,3,.17,.15,1,1,False)
muro(a,4.2,1.93,0,2.76,.17,.15,0,1,False)
montar(a,'Alcorque del olivo',patio)
olivo=bpy.data.collections['Olivo viejo · Raíz, cruz y copa']
for x,y,s,g,z in [(4.21,3.26,.87,-.5,.13),(4.94,-4.71,.54,1.7,0)]:
    O.plantar(patio,olivo,'Olivo del patio',X+x,Y+y,s,g,Z+z)
# Bancales y parras en dos niveles, con paso central.
a=Obra()
for j in range(2):
    z=-.83-j*.94
    y=8.17+j*4.64
    a.bloque(-2,y,z-6,17.2,4.66,6,'Tierra')
    for x,l in [(-5.08,11.04),(4.42,4.36)]:muro(a,x,y+2.26,z-5,l,5,.3,0,16)
    for x in [-10.49,6.49]:muro(a,x,y,z-6,4.57,6,.27,1,18)
    for k in range(6):
        a.bloque(1.35,y+2.24+k*.29,z-5,1.82,.3,5-.155*k,'3')
    for line in range(2):
        py=y-1.04+line*1.99
        for xx,xx2 in [(-10,.24),(2.52,6.21)]:
            for h in [.57,1.06]:viga(a,(xx,py,z+h),(xx2,py,z+h),.044)
            for i in range(1+round((xx2-xx)/1.28)):
                tx=xx+i*(xx2-xx)/round((xx2-xx)/1.28)
                viga(a,(tx,py,z),(tx+r.uniform(-.08,.08),py,z+1.72),.074)
montar(a,'Bancales, escaleras y espalderas',vinas,.009,.002)
a=Obra()
for j in range(2):
    for line in range(2):
        y=7.13+j*4.64+line*1.99
        z=-.83-j*.94
        for i in range(135):
            x=r.uniform(-10,6.2)
            if .38<x<2.46:continue
            for k in range(9):
                px,py,pz=x+r.uniform(-.21,.21),y+r.uniform(-.2,.2),z+r.uniform(.85,1.62)
                w=r.uniform(.082,.19)
                a.caras([(px,py,pz),(px-w,py-.07,pz-.03),(px,py-.15,pz-w),(px+w,py-.076,pz-.07),(px,py+.17,pz-.09)],[(0,1,2),(0,2,3),(0,3,4),(0,4,1)],r.choice(['Vid','Parra']))
            if i%4==0:
                for k in range(5):a.torno(x+.041*cos(k*2),y-.22,z+.76+k*.038,[(0,.02),(.025,.041),(.064,.02)],'Uva',6,facetas=True)
montar(a,'Pámpanos y racimos',vinas,0,0)
# Una loma de transición cubre los cimientos sin tocar la malla del valle.
import math
from mathutils.bvhtree import BVHTree
from math import exp
entorno=R.coleccion('06  Camino, loma y olivar',casa)
def senda(y):return 1.35+4.7*(1-cos(.17*max(0,y-17)))
def alto(x,y):
    fuera=max(0,x-5.2,-9-x)
    borde=max(0,y-15.2)
    detras=max(0,-5.7-y)
    z=-.45-.26*max(0,min(y,16))+.32*sin(.32*x+.56*y)
    z+=R.paso(0,3,-y)*.2
    z+=R.paso(6,15,y)*1.74
    z-=.18*fuera+.042*fuera**2+.15*borde+.014*borde**2+.07*detras**2
    z+=.52*cos(x*.55-y*.26)*R.paso(0,6,fuera+borde)
    if y>14.8:
        z+=R.paso(3.1,1,abs(x-senda(y)))*(-2.76-.23*max(0,y-17)-z)
    if -10<x<5.9 and y<5.3:z=min(z,-.14)
    return z
m=R.Malla('margen','desgaste')
prev=None
for j in range(215):
    y=-12+j*.26
    fila=[]
    for i in range(207):
        x=-28+i*.25
        fila.append(m.punto((x,y,alto(x,y)),abs(x-senda(y))/.88 if y>16 else 3,0))
    if prev:m.une(prev,fila,False)
    prev=fila
m.crear('Loma y camino al viñedo',entorno,bpy.data.objects['Sendero y cuenca'].data.materials[0],pos(0,0,0),True)
# Comprobar la superficie visible del terreno para apoyar olivos y arbustos.
b=BVHTree.FromObject(bpy.data.objects['Sendero y cuenca'],bpy.context.evaluated_depsgraph_get())
def sitio(x,y):return max(alto(x,y),b.ray_cast((x+X,y+Y,150),(0,0,-1))[0].z-Z)
for x,y in [(-14,3),(-12,13),(-6,23),(11,9),(16,19),(21,14),(-20,17),(-9,37),(21,31)]:
    O.plantar(entorno,olivo,'Olivo del bancal',X+x,Y+y,r.uniform(.48,.83),r.random()*6.28,Z+sitio(x,y)-.04)
for i in range(295):
    x,y=r.uniform(-24,22),r.uniform(-8,42)
    if -11<x<7 and y<16.5 or abs(x-senda(y))<1.6:continue
    O.plantar(entorno,bpy.data.collections['Lentisco 17'],'Lentisco de la finca',X+x,Y+y,r.uniform(.38,1.48),r.random()*6.28,Z+sitio(x,y)-.07)
del b

# Los planos nuevos usan una copia del sol para la tarde. Los anteriores mantienen su luz.
luces=R.coleccion('Sol de tarde · Casa')
sun=bpy.data.objects['Sol'].copy()
sun.data=sun.data.copy()
sun.data.energy=4.4
sun.data.color=(1,.84,.62)
sun.rotation_euler=Vector((1,-.42,.72)).to_track_quat('Z','Y').to_euler()
luces.objects.link(sun)
tarde=R.coleccion('Valle · Tarde en el patio')
for group in base.children:tarde.children.link(group)
for o in base.objects:
    if o.type!='LIGHT':tarde.objects.link(o)
tarde.children.link(luces)
cielo=bpy.data.scenes[0].world.copy()
cielo.name='Nubes al atardecer'
ar=cielo.node_tree
bg=next(n for n in ar.nodes if n.type=='BACKGROUND')
mix=ar.nodes.new('ShaderNodeVectorMath')
mix.operation='MULTIPLY'
mix.inputs[1].default_value=(1.03,.82,.58)
ar.links.new(bg.inputs[0].links[0].from_socket,mix.inputs[0])
ar.links.new(mix.outputs[0],bg.inputs[0])
valle.ordenar(ar)
for n,p,t,f in [
 ('17  El patio del olivo',(.05,-5.59,1.65),(-1.28,4.3,1.11),23),
 ('18  Casa y bancales',(22,20,18),(-1,2.8,.26),39),
 ('19  Bajo el porche',(3.61,-3.75,1.62),(-3.89,-.68,1.44),32),
 ('20  Desde las viñas',(6.4,16,2.24),(-2,1,1.63),32),
 ('21  Planta de la finca',(-2,4.3,35),(-2,4.3,0),44)]:
    sc=bpy.data.scenes.new(n)
    sc.collection.children.link(tarde)
    T.render(sc,1920,1080,32)
    sc.world=cielo
    sc.render.fps=24
    sc.frame_end=240
    sc.render.filepath='//renders/'+n[:2]+'_'
    sc.cursor.location=pos(0,0,0)
    cam=valle.camara(sc,sc.collection,'Cámara '+n,*pos(*p),1100,378)
    cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f
    if n.startswith('21'):
        cam.data.type='ORTHO'
        cam.data.ortho_scale=43
        cam.rotation_euler=(0,0,0)
bpy.context.window.scene=bpy.data.scenes[16]
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_casa.blend'),compress=True)
