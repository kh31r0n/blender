"""Construir la carpintería sobre Valle_del_olivo_casa.blend."""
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
casa=R.coleccion('16   Carpintería y patio',base)
bpy.data.collections['Valle · Tarde en el patio'].children.link(casa)
X,Y,Z=101,47,7.36
def pos(x,y,z):return Vector((X+x,Y+y,Z+z))
def color(key,hex,scale=2,wood=False):
    m,g=P.mat('Carpintería · '+key,'Crema casa')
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
for k,h in [('Cal blanca','f8e6c5'),('Azul','345d78'),('Hierro','47515c'),('Agua','325571'),('Pino','da9856'),('Nogal','8c5026'),('Olmo','ad682e'),('Cuero','8c3f1d')]:color(k,h,3,k in ['Pino','Olmo','Nogal'])
solar=R.coleccion('01 · Terraza y tapias',casa)
taller=R.coleccion('02 · Cobertizo',casa)
obra=R.coleccion('03 · Bancos, tablones y caballetes',casa)
util=R.coleccion('04 · Herramientas y virutas',casa)
c=R.coleccion('05 · Vivienda y patio',casa)
jardin=R.coleccion('06 · Huerto y olivar',casa)
a=Obra()
a.bloque(0,.94,-6,14,12,5.91,'Tierra')
for j in range(22):
    x=-7
    while x<6.999:
        w=min(7-x,r.uniform(.46,1.02))
        if 7-x-w<.24:w=7-x
        y=-5.06+(j+.5)*12/22
        a.bloque(x+w/2,y,-.1,w-.007,12/22-.005,.10+r.uniform(-.003,.003),r.choice(['0','1','3','5']) if x>1 or y<-3.7 else r.choice(['0','2','Adobe','4']))
        x+=w
montar(a,'Plaza enlosada',solar,.009,0)
a=Obra()
for x,w in [(-3.98,6.05),(3.98,6.05)]:muro(a,x,-4.96,-1.6,w,2.24,.33,0,8)
muro(a,6.85,.85,-3,11.42,3.68,.33,1,13)
muro(a,-6.85,.85,-3,11.42,3.68,.33,1,13)
muro(a,0,6.76,-5,14,5.65,.36,0,19)
for j in range(4):a.bloque(0,-5.13-j*.32,-2,1.92,.33,2-j*.158,'1')
montar(a,'Tapia de entrada y escalones',solar,.012)
a=Obra()
muro(a,-3.21,2.6,0,6.99,3.28,.38,0,11)
muro(a,-6.55,-.57,0,5.99,3.19,.35,1,11)
a.bloque(-3.19,2.39,.87,6.76,.083,2.31,'3')
for j in range(18):
    x,y=r.uniform(-6.2,-.2),r.uniform(1.0,2.85)
    a.bloque(x,2.344,y,r.uniform(.21,.42),.024,.16,'2')
montar(a,'Pared del taller y revoco',taller,.014,.003)
a=Obra()
for x in [-6.25,.19]:
    for y in [-3.59,2.20]:
        h=2.69 if y<0 else 3.35
        a.bloque(x,y,0,.224,.236,h,'Cedro')
        a.bloque(x,y,0,.35,.36,.3,'2')
        viga(a,(x,y,h-.82),(x,y+(.68 if y<0 else -.68),h-.15),.14)
        viga(a,(x,y,h-.84),(x+(.68 if x<0 else -.68),y,h-.13),.15)
    viga(a,(x,-3.91,2.55),(x,2.77,3.31),.19,'Viga')
for y in [-3.59,-.76,2.2]:
    a.bloque(-3.05,y,2.61+(y+3.59)*.114,6.99,.22,.21,'Cedro')
for i in range(16):
    x=-6.66+i*.475
    viga(a,(x,-4.02,2.76),(x,2.94,3.55),.122,'Nogal')
for i in range(132):
    y=-3.96+i*.052
    if i%7==0:continue
    a.bloque(-3.08,y,2.82+(y+3.96)*.114,7.42+r.uniform(-.09,.12),r.uniform(.038,.049),.05,r.choice(['Caña','Mimbre','Olmo']))
for i in range(7):
    x=-6.52+i*1.13
    viga(a,(x,-4.04,2.89),(x,2.95,3.69),.08,'Cedro')
montar(a,'Techo calado de cañas y entramado',taller,.006,.002)
def banco(x,y,w,d,h,n):
    a=Obra()
    for i in [-1,1]:
        xx=x+i*(w/2-.26)
        for j in [-1,1]:
            viga(a,(xx,y+j*d*.54,.02),(xx,y+j*d*.29,h-.075),.102,'Cedro')
        a.bloque(xx,y,h-.18,.145,d,.1,'Nogal')
        a.bloque(xx,y,.23,.1,d,.068,'Olmo')
    a.bloque(x,y,.21,w-.22,.123,.104,'Nogal')
    for j in range(4):
        a.bloque(x,y+(j-1.5)*d/4,h-.098,w,d/4-.005,.098,'Pino' if j%2 else 'Olmo')
        for i in [-1,1]:a.torno(x+i*(w/2-.26),y+(j-1.5)*d/4,h,[(0,.014),(.004,.013)],'Viga',8)
    montar(a,n,obra,.006,.002)
banco(-3.61,-1.62,4.19,.61,.81,'Banco de cepillado')
banco(-1.78,.99,3.02,.94,.88,'Banco de ensamblaje')
banco(-3.62,.81,.49,.43,.46,'Taburete')
for i in [-1,1]:banco(-3.65+i*.95,-4.12,.84,.38,.64,'Caballete')
a=Obra()
for i in range(7):
    viga(a,(-5.84+i*.2,1.42+r.uniform(-.35,.23),0),(-5.87+i*.21,2.29,r.uniform(1.62,2.97)),.144,r.choice(['Cedro','Pino','Nogal']),.068)
for i in range(7):
    viga(a,(-5.92,-3.37+i*.46,.01),(-6.3,-3.34+i*.46,r.uniform(1.45,2.65)),.25,r.choice(['Olmo','Cedro']),.07)
for x,y,z,w in [(-5.22,-2.26,0,2.4),(-1.68,.97,.33,2.46),(-4.92,-4.25,0,2.1)]:
    for j in range(5):
        a.bloque(x+.03*j,y,z+.082*j,w+r.random()*.34,.24,.077,r.choice(['Pino','Nogal','Olmo']))
a.bloque(-3.47,-1.57,.81,4.33,.237,.09,'Pino')
for x in [-1.13,-.55]:viga(a,(x,1.49,0),(x,2.23,3.21),.082)
for j in range(9):a.bloque(-.84,1.57+.077*j,.31+.326*j,.63,.055,.063,'Olmo')
montar(a,'Reserva de tablones y escalera',obra,.006,.002)
# Herramientas con hojas, mangos y cuñas independientes del mobiliario.
a=Obra()
a.bloque(-3.32,2.25,2.06,2.37,.1,.145,'Cedro')
for j in range(8):
    x=-4.3+j*.269
    a.bloque(x,2.15,2.09,.044,.21,.05,'Nogal')
    if j<4:
        a.bloque(x,2.05,1.686,.041,.038,.285,'Hierro')
        a.torno(x,2.05,1.96,[(-.168,.037),(-.13,.061),(.076,.058),(.127,.073)],'Olmo',12)
    elif j<6:
        a.bloque(x,2.05,1.51,.048,.051,.6,'Nogal')
        a.bloque(x,2.05,1.99,.243,.096,.112,'Hierro')
    else:
        a.bloque(x,2.06,1.45,.163,.016,.52,'Hierro')
        for k in range(18):a.bloque(x-.087,2.06,1.45+k*.028,.02,.017,.014,'Hierro')
        a.bloque(x,2.06,1.97,.196,.077,.125,'Cedro')
for i in range(9):
    a.bloque(-2.31+.024*i,2.04+.016*cos(i*1.8),1.26+.025*sin(i*.7),.026,.032,.91,'Azul' if i%4 else 'Lino')
montar(a,'Formones, martillos y serruchos',util,.003,.0015)
a=Obra()
for x,y,z in [(-3.87,-1.58,.90),(-1.22,1,.88)]:
    a.bloque(x,y,z,.286,.103,.075,'Cedro')
    viga(a,(x,y,z+.01),(x+.069,y,z+.16),.057,'Hierro',.007)
    a.bloque(x+.07,y,z+.08,.04,.235,.041,'Pino')
viga(a,(-2.65,-1.42,.847),(-2.29,-1.49,.866),.043,'Mimbre')
a.bloque(-2.27,-1.5,.844,.114,.208,.11,'Nogal')
for j in range(3):
    a.bloque(-2.27,-1.56+.061*j,.954,.086,.011,.002,'Pino')
montar(a,'Cepillos de madera',util,.004,.001)
a=Obra()
for j in range(4):a.bloque(-2.47,.94,.88+.058*j,.66,.395,.055,'Lino' if j!=2 else 'Paño')
for j in range(3):
    a.bloque(-.64,1.06+.09*j,.88,.394,.035,.034,'Hierro')
    a.bloque(-.39,1.06+.09*j,.88,.146,.061,.056,'Nogal')
for j in range(460):
    x,y=r.gauss(-3.36,1),r.gauss(-1.56,.61)
    z=.903 if abs(y+1.57)<.105 and abs(x+3.47)<2.1 else .008
    if -6<x<-.4:
        viga(a,(x,y,z),(x+r.uniform(-.07,.075),y+r.uniform(.01,.075),z+.006),.009,r.choice(['Caña','Pino','Mimbre']),.018)
montar(a,'Linos, gubias y viruta',util,0,0)
a=Obra()
for x in [.58,6.46]:a.bloque(x,4.65,0,.35,4.46,3.14,'Cal blanca')
a.bloque(3.51,6.69,0,5.81,.36,3.16,'Cal blanca')
for x,w in [(1.68,1.94),(5.14,2.34)]:a.bloque(x,2.62,0,w,.36,3.15,'Cal blanca')
a.bloque(3.31,2.62,2.28,1.34,.36,.87,'Cal blanca')
a.bloque(3.52,4.65,3.15,6.36,4.67,.21,'Cal blanca')
for x in [.52,6.52]:a.bloque(x,4.65,3.36,.20,4.58,.21,'Cal blanca')
for y in [2.44,6.86]:a.bloque(3.53,y,3.36,5.89,.2,.21,'Cal blanca')
for j in range(9):a.bloque(.83+j*.67,2.38,2.86,.124,.55,.16,'Cedro')
for j in range(33):
    x=r.choice([r.uniform(.83,2.4),r.uniform(4.2,6.14)])
    a.bloque(x,2.432,r.uniform(.13,2.61),r.uniform(.18,.32),.044,.135,r.choice(['1','3','5']))
for j in range(8):a.bloque(2.74+j*.162,2.61,.27,.156,.098,2,'Azul')
for z in [.48,1.76]:a.bloque(3.31,2.53,z,1.3,.079,.093,'Azul')
for x in [2.64,3.98]:a.bloque(x,2.442,.24,.116,.23,2.07,'Viga')
a.bloque(3.31,2.43,2.26,1.82,.31,.148,'Cedro')
for j in range(2):a.bloque(3.32,2.01+j*.29,0,1.74,.305,.14*(1+j),'1')
montar(a,'Vivienda encalada · Puerta azul',c,.012,.003)
a=Obra()
for x in [1.1,5.63]:
    a.bloque(x,.96,.04,.116,.116,2.29,'Cedro')
    viga(a,(x,.74,2.33),(x,2.61,2.7),.12,'Cedro')
a.bloque(3.36,.95,2.2,4.93,.12,.145,'Nogal')
for j in range(45):
    x=.79+j*.116
    viga(a,(x,.68,2.41),(x,2.49,2.77),.102,'Mimbre' if j%3 else 'Caña',.064)
a.bloque(1.59,2.12,0,1.29,.6,.51,'1')
a.bloque(1.59,2.12,.51,1.37,.66,.082,'Cal')
for x,y,h in [(4.54,1.69,.72),(4.92,1.97,.98),(5.35,1.6,.53),(1.54,2,.35),(-4.54,1.18,.55)]:
    a.torno(x,y,.59 if x==1.54 else 0,[(k*h,w*h) for k,w in [(0,.17),(.22,.31),(.52,.35),(.74,.29),(.89,.14),(.96,.17),(1,.18),(1,.128),(.82,.118),(.67,.22)]],'Tinaja',16)
for j in range(7):a.torno(-4.12,.81,.064*j,[(0,.19+.008*j),(.059,.20+.008*j)],'Mimbre')
montar(a,'Alero, poyo, cántaros y espuerta',c,.005,.002)
a=Obra()
for j in range(3):
    for i in range(14):
        t=2*pi*(i+.5*j)/14
        v=2*pi*(i+.5*j+.98)/14
        R1=.767 if j==2 else .716
        a.prisma([(2+rad*cos(ang),-1.17+rad*sin(ang)) for rad,ang in [(.515,t),(R1,t),(R1,v),(.515,v)]],j*.221,j*.221+.215,str(r.randrange(6)),eje='z')
a.torno(2,-1.17,.1,[(0,.52),(.03,.52)],'Agua',24)
montar(a,'Brocal del pozo',c,.008,.002)
O.plantar(jardin,bpy.data.collections['Olivo viejo · Raíz, cruz y copa'],'Olivo del taller',X+5.37,Y-3.29,.83,.56,Z)
a=Obra()
for x in [4.15,6.48]:a.bloque(x,-3.27,0,.12,2.24,.13,'1')
for y in [-4.43,-2.11]:a.bloque(5.32,y,0,2.46,.12,.13,'1')
a.bloque(5.32,-3.28,0,2.26,2.17,.054,'Tierra')
montar(a,'Alcorque',jardin)
def tierra(x,y):
    return -.16-.19*max(0,y-2)-.32*max(0,abs(x)-6)-.12*max(0,-y-5)-.023*(max(0,abs(x)-11)**2+max(0,y-10)**2)+.13*sin(x*.67)*cos(y*.96)
m=R.Malla('margen','desgaste')
prev=None
for i in range(156):
    y=-17+i*.26
    row=[]
    for j in range(172):
        x=-22+j*.26
        camino=min(abs(x+sin(.43*y)*1.38),abs(y+8+.6*sin(.4*x)))
        row.append(m.punto((x,y,tierra(x,y)),camino,.04))
    if prev:m.une(prev,row,False)
    prev=row
m.crear('Era y senda',jardin,bpy.data.objects['Sendero y cuenca'].data.materials[0],pos(0,0,0),suave=True)
from mathutils.bvhtree import BVHTree
b=BVHTree.FromObject(bpy.data.objects['Sendero y cuenca'],bpy.context.evaluated_depsgraph_get())
for i in range(193):
    x,y=r.uniform(-18,18),r.uniform(-14,19)
    if abs(x)<7.8 and -5.6<y<7.3 or abs(x+sin(.43*y)*1.38)<1.7 or abs(y+8+.6*sin(.4*x))<1.46:continue
    z=max(tierra(x,y)+Z,b.ray_cast((x+X,y+Y,150),(0,0,-1))[0].z)
    O.plantar(jardin,bpy.data.collections['Lentisco 17'],'Mata de la era',x+X,y+Y,r.uniform(.33,1.23),i,z-.055)
del b
# Tres iluminaciones locales, manteniendo el decorado común.
def escena(n,p,t,f,modo):
    sc=bpy.data.scenes.new(n)
    for grupo in base.children:sc.collection.children.link(grupo)
    for obj in base.objects:
        if obj.type!='LIGHT':sc.collection.objects.link(obj)
    luz=bpy.data.objects['Sol'].copy()
    luz.data=luz.data.copy()
    luz.name='Luz '+n[:2]
    luz.rotation_euler=Vector((.79,-.86,.57) if modo!=2 else (1,.27,.66)).to_track_quat('Z','Y').to_euler()
    luz.data.energy=[4.45,3.4,4.2][modo]
    luz.data.angle=.023
    sc.collection.objects.link(luz)
    T.render(sc,1920,1080,32)
    sc.world=bpy.data.scenes[16 if modo==0 else 0].world
    sc.render.fps=24
    sc.frame_end=240
    sc.render.filepath='//renders/'+n[:2]+'_'
    sc.cursor.location=pos(-2.73,-.62,0)
    cam=valle.camara(sc,sc.collection,'Cámara '+n,*pos(*p),1100,378)
    cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f
    if n.startswith('28'):
        cam.data.type='ORTHO'
        cam.data.ortho_scale=24.5
        cam.rotation_euler=(0,0,0)
    if modo:
        sc.view_settings.use_curve_mapping=True
        cm=sc.view_settings.curve_mapping
        for ch,v in enumerate((.39,.48,.68) if modo==1 else (.22,.365,.73)):
            cm.curves[ch].points[-1].location=(1,v)
        cm.update()
        sc.view_settings.exposure=-.56 if modo==1 else -.62
    return sc
inicio=escena('22  El taller de carpintería',(-4.83,-5.69,1.59),(-2.31,.28,1.27),25,0)
escena('23  Taller y vivienda',(-12,-21,15),(.1,.58,1.08),36,0)
escena('24  El patio al anochecer',(.86,-4.79,1.62),(3.66,1.98,1.29),22,1)
escena('25  El taller de noche',(-5.46,-4.86,1.42),(-1.36,.14,1.28),23,2)
escena('26  Oficio y herramientas',(-3.12,-1.13,1.92),(-2.12,1.6,1.36),25,0)
escena('27  Entrada desde el camino',(-.92,-12,2.64),(.04,.6,1.37),28,0)
escena('28  Planta del taller',(0,1,28),(0,1,0),35,0)
bpy.context.window.scene=inicio
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_carpinteria.blend'),compress=True)
