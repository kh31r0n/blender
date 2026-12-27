"""Olivar de la ladera oriental. Ejecutar sobre Jerusalen_interiores_v2.blend."""
from pathlib import Path
import bpy,sys,math,random
from math import sin,cos,exp,pi,hypot
from mathutils import Vector
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent),str(D.parents[1]),str(D.parents[1]/'valle')]
import templo,ciudad,olivar,relieve as R,pintura as P,tema_anime as T
from canteria import Obra,M
r=random.Random(224)
S=R.paso
X,Y=-72,-348
old=bpy.data.collections['JERUSALÉN  ·  Decorado']
base=R.coleccion('JERUSALÉN · Vista desde el olivar')
for c in old.children:
    if c.name[:2] not in ('06','07','08'):base.children.link(c)
for o in old.objects:base.objects.link(o)
huerto=R.coleccion('20  Olivar oriental',base)
tierra=R.coleccion('01  Barranco y camino',huerto)
piedra=R.coleccion('02  Bancales, entrada y gradas',huerto)
arboles=R.coleccion('03  Olivos y sotobosque',huerto)
ciud=R.coleccion('04  Ladera de Jerusalén',huerto)
for m in bpy.data.materials:
    if m.name.startswith('Templo · '):M[m.name.split(' · ')[1]]=m
mt=P.preparar()
def centro(y):return 1.38*sin(y*.19)+.026*y+S(23,68,y)*11*sin(y*.101)
def franja(x):return .012*x*x+.48*sin(x*.46)
def nivel(x,y):
    return y+franja(x)*S(0,6,abs(x))*S(36,19,abs(x))
def fuerza(x,y):
    return S(191,113,abs(x))*S(-92,-45,y)*S(148,119,y)
def altura(x,y):
    w=fuerza(x,y)
    if w==0:return ciudad.altura(x+X,y+Y)-.03
    u=nivel(x,y)
    j=16-.077*u
    for t in [-12,-4,4,12,20,28]:
        j-=1.06*(S(t-.68,t+.68,u)-(1 if t<0 else 0))
    hoya=69+8*sin(x*.052)+3*cos(x*.124)
    col=2.3*sin(x*.093+y*.027)+1.64*cos(x*.066-y*.14)+.79*sin(.28*x-.23*y)
    l=17-.15*y+col+2.7*sin(x*.064)
    f=S(22,49,abs(x))
    j=j*(1-f)+l*f
    j+=.088*sin(x*.91+y*1.15)+.038*cos(3*x+.53*y)
    if -6<y<30 and abs(x-centro(y))<1.38:
        t=round((y+4)/8)*8-4
        if -4<=t<=28 and abs(y-t)<1.48:
            j+=S(1.44,.85,abs(y-t))*S(1.37,1.04,abs(x-centro(t)))*(16-.077*t-1.06*((t+4)/8)-.28-j)
    j+=.18*sin(.37*x+.51*y)*S(1,4,abs(x-centro(y)))
    j+=(col*.46-17-j)*S(26,hoya,y)
    j+=(3.4+col*.37-j)*S(hoya,112,y)
    return j if w==1 else j*w+(1-w)*(ciudad.altura(x+X,y+Y)-.03)
def loc(x,y,h=0):return Vector((X+x,Y+y,altura(x,y)+h))
def montar(a,n,c,linea=.004):
    o=a.montar(n,c,(X,Y,0))
    be=o.modifiers.new('Bordes de caliza','BEVEL')
    be.width=.012;be.segments=1
    if linea:T.linea(o,'Castaño',linea)
    return o
# Versión de la malla de calles con una depresión bajo el nuevo relieve.
for o in bpy.data.collections['06  Caminos y colinas'].objects:
    if not o.name.startswith('Calles'):tierra.objects.link(o);continue
    q=o.copy();q.data=o.data.copy();tierra.objects.link(q)
    for v in q.data.vertices:
        x,y,z=v.co
        v.co.z-=56*fuerza(x-X,y-Y)
    q.data.update()
for k in ['07  Ciudad','08  Olivos, cipreses y palmeras']:
    for o in bpy.data.collections[k].objects:
        x,y,z=o.location
        if fuerza(x-X,y-Y)<.01:ciud.objects.link(o)
        elif k.startswith('07') and y-Y>106:
            q=o.copy();q.location.z=altura(x-X,y-Y)-.07;ciud.objects.link(q)
m=R.Malla('margen','desgaste')
def eje(n,lim):
    return sorted(set([i*.178 for i in range(-n,n+1)]+[i*.73 for i in range(-123,123) if abs(i*.73)>n*.178]+[i*2.0 for i in range(-lim,lim+1) if abs(i)>44]))
prev=None
for y in eje(200,79):
    fila=[]
    for x in eje(158,102):
        d=abs(x-centro(y))/(1.19+.2*cos(y*.43))
        if y>46:d=min(d,abs(y-69-8*sin(x*.052)-3*cos(x*.124))/4.1)
        if y>69:d=min(d,abs(x-11-11*sin((y-115)*.16))/2.1)
        if -5<y<5:d=min(d,hypot((x+5)*.27,y*.45))
        f=fuerza(x,y)
        z=altura(x,y)-.52*S(.18,0,f)
        fila.append(m.punto((x,y,z),d,.4*sin(d*6)))
    if prev:m.une(prev,fila,False)
    prev=fila
m.crear('Sendero a la vaguada',tierra,mt['suelo'],(X,Y,0),suave=True)
print('Relieve listo',flush=True)
# Los muros siguen las curvas de nivel y dejan un paso entre terrazas.
def tramo(a,p,q,z,h,w,clave):
    x,y=p;u,v=q
    L=hypot(u-x,v-y)
    dx,dy=-(v-y)/L*w*.5,(u-x)/L*w*.5
    a.prisma([(x-dx,y-dy),(u-dx,v-dy),(u+dx,v+dy),(x+dx,y+dy)],z,z+h,clave,'z')
def silleria(a,func,lo,hi,filas,z,w=.43):
    for k in range(filas):
        u=lo
        while u<hi-.002:
            v=min(hi,u+r.uniform(.42,.81))
            if hi-v<.24:v=hi
            p,q=func(u),func(v-.006)
            h=z((u+v)*.5)
            tramo(a,p,q,h+.237*k,.231,w+r.uniform(-.035,.027),r.choice(['Arena','Caliza','Muro','Caliza']))
            u=v
for j,t in enumerate([-4,4,12,20,28]):
    a=Obra()
    cx=centro(t)
    for lo,hi in [(-23,cx-1.12),(cx+1.12,24)]:
        silleria(a,lambda x:(x,t+.36-franja(x)*S(0,6,abs(x))),lo,hi,7,lambda x:16-.077*t-1.06*j-.26)
    for k in range(7):
        y=t-.85+k*.298
        z=16-.077*t-1.06*j+1.114-k*.188
        a.bloque(cx,y,z-.68,2.27,.297,.68,'Caliza')
    montar(a,'Bancal %02d y escalera'%(j+1),piedra)
# Cerca con jambas y dintel de piedra.
a=Obra()
def linea(x):return (x,.83+.025*(x+8))
for lo,hi in [(-17,-9.05),(-7.43,-3.85)]:
    silleria(a,linea,lo,hi,6,lambda x:altura(*linea(x))-.18,.46)
for x in [-9.23,-7.25]:
    for k in range(9):a.bloque(x,.83,15.64+.28*k,.47,.63,.276,'Caliza')
a.bloque(-8.24,.83,18.16,2.76,.73,.36,'Arena')
montar(a,'Entrada adintelada del huerto',piedra)
# Restos de tapia siguiendo los bordes del camino
for j in [-1,1]:
    a=Obra()
    silleria(a,lambda y:(centro(y)+j*(2.32+.11*y),y),-2.9,2.9 if j>0 else .44,2,lambda v:altura(centro(v)+j*2.32,v)-.12,.38)
    montar(a,'Borde del camino',piedra)
# Cerco exterior de la ciudad con torres y puerta en el camino.
a=Obra()
for i in range(-4,8):
    x=i*22
    y=113.5+4*sin(x*.046)
    y2=113.5+4*sin((x+22)*.046)
    z=altura(x,y)-2.2
    a.bloque(x,y,z-5,6.6,6.7,16.2,'Basamento')
    a.bloque(x,y,z+10.96,7.04,7.04,.52,'Caliza')
    for k in range(5):
        for signo in [-1,1]:a.bloque(x+(k-2)*1.42,y+signo*3.04,z+11.48,.93,.69,1.02,'Muro')
    if i==7:break
    for k in range(15):
        u=x+22*(k+.5)/15
        v=y+(y2-y)*(k+.5)/15
        h=altura(u,v)+5.4
        if not (i==0 and 5<=k<=8):
            a.bloque(u,v,-5,1.48,3.4,h+5,'Muro')
        else:a.bloque(u,v,h-1.24,1.48,3.4,1.24,'Muro')
        a.bloque(u,v,h,1.49,3.68,.32,'Caliza')
        a.bloque(u,v-1.38,h+.31,.85,.67,.84,'Arena')
montar(a,'Muralla del valle',ciud,0)
# Caliza expuesta en el lado opuesto del barranco.
m=R.Malla()
for i in range(600):
    x=r.uniform(-128,160);y=r.uniform(81,108)
    if abs(x-11-11*sin((y-115)*.16))<3:continue
    w=r.uniform(.42,2.8)
    R.roca(m,r,(x,y,altura(x,y)-w*.34),w,w*.68,w*r.uniform(.47,1.28),.08,'pared')
m.crear('Cortados de la muralla',tierra,mt['Cantiles'],(X,Y,0))
def plantar(modelo,x,y,t,n):
    return olivar.plantar(arboles,modelo,n,x+X,y+Y,t,r.uniform(-pi,pi),altura(x,y)-.063*t)
olivo=olivar.olivo(mt,True)
bajo=bpy.data.collections['Acebuche · Ladera']
mata=olivar.lentisco(mt,73,0)
cipres=bpy.data.collections['Ciprés']
for j,t in enumerate([-8,0,8,16,24]):
    for x in [-19,-12,-5,5,12,19]:
        y=t-franja(x)+r.uniform(-.43,.43)
        if t==0 and x==-5:continue
        if t==-8 and x in (-5,5):continue
        if t==8 and x==-5:x=-6.5
        plantar(olivo,x,y,r.uniform(.61,.93),'Olivo del bancal')
for i in range(315):
    x=r.uniform(-109,121);y=r.uniform(-39,48)
    if abs(x)<25 and y<32:continue
    if abs(x-centro(y))<4:continue
    plantar(cipres if i%10==1 else bajo,x,y,r.uniform(.42,.84),'Arboleda')
for i in range(710):
    x=r.uniform(-132,161);y=r.uniform(-38,112)
    if abs(x-centro(y))<2 or abs(x)<21 and y<30 or abs(x)<65 and y<95 and i%19==0:continue
    plantar(cipres if i%19==0 else mata,x,y,r.uniform(.38,.84) if i%19==0 else r.uniform(.75,2.6),'Matorral de ladera')
for i in range(230):
    x=r.uniform(-112,118);y=70+8*sin(x*.052)+3*cos(x*.124)+r.choice([-1,1])*r.uniform(5,10)
    plantar(mata,x,y,r.uniform(.66,2.2),'Matorral del camino')
for i in range(370):
    x=r.uniform(-26,26);y=r.uniform(-15,35)
    if abs(x-centro(y))>2.2 and hypot(x+5,y)>3 and abs(nivel(x,y)%8-4)>1:
        plantar(mata,x,y,r.uniform(.25,.82),'Lentisco')
m=R.Malla()
for i in range(2300):
    x=r.uniform(-23,24);y=r.uniform(-13,31)
    if abs(nivel(x,y)%8-4)<1.14:continue
    w=.03+r.random()**4*(.055 if abs(x-centro(y))<1.1 else .46)
    R.roca(m,r,(x,y,altura(x,y)-.18*w),w,w*.74,w*.69,r.random()*6.28,'chica')
m.crear('Lajas y cantos del camino',piedra,mt['Pedernal'],(X,Y,0))
plantas=[olivar.mata(mt,i,False) for i in range(16,20)]
for i in range(1500):
    x=r.uniform(-20,20);y=r.uniform(-13,29)
    if abs(x-centro(y))<1.21 or abs(nivel(x,y)%8-4)<.68:continue
    o=R.objeto('Esparto',r.choice(plantas),arboles,loc(x,y,-.025))
    o.scale=(r.uniform(.2,.66),)*3
    o.rotation_euler.z=r.random()*6.28
def camara(n,p,t,f,ortho=False):
    sc=bpy.data.scenes.new(n)
    sc.collection.children.link(base)
    T.render(sc,1920,1080,32)
    sc.render.fps=24
    sc.view_settings.exposure=-.32
    sc.frame_end=240
    sc.world=bpy.data.scenes[0].world
    sc.cursor.location=loc(0,0)
    sc.render.filepath='//renders/'+n[:2]+'_'
    d=bpy.data.cameras.new(n)
    o=R.objeto('Cámara · '+n,d,sc.collection,Vector(p)+Vector((X,Y,0)))
    o.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    d.clip_start=.04;d.clip_end=1700
    d.lens=f
    if ortho:
        d.type='ORTHO';d.ortho_scale=f
        if p[:2]==t[:2]:o.rotation_euler=(0,0,0)
    sc.camera=o
    return sc
inicio=camara('22  El olivar frente a Jerusalén',(4,-15,24.3),(-3,25,15.95),27)
camara('23  La puerta del huerto',(-4.2,-3.1,17.94),(-8.8,1.8,17.04),28)
camara('24  Sendero entre olivos',(0,-2.9,17.93),(1,22,14.62),28)
camara('25  El barranco y la muralla',(-17,39,23),(35,77,-3.8),29)
camara('26  Planta del olivar',(0,7,49),(0,7,0),84,True)
camara('27  Alzado de los bancales',(2,37,17.4),(0,4,15.4),36,True)
camara('28  Vista del conjunto',(-74,-59,78),(-7,51,3),33)
# Sección de estudio exclusiva de esta cámara, mirando al sur.
sec=camara('29  Sección de la ladera',(62,9,12),(0,9,12),58,True)
sec.camera.data.clip_start=59.72
sec.camera.data.clip_end=86
corte=R.coleccion('Sección · Estratos del terreno',sec.collection)
from nodos import lin
for indice,hx in enumerate(['#876443','#ae8962','#886a51','#66503e']):
    mat,g=P.mat('Subsuelo '+str(indice),'Castaño')
    p=g.n('ShaderNodeNewGeometry').outputs['Position']
    u,v,w=g.xyz(p)
    tinta=P.escala(g,lin(hx)[:3],g.rampa(P.toque(g,g.vec(v,w,0),1.4),.24,.74,.76,1.2))
    T._sale(g,tinta)
    templo.ordenar(g.t)
    m=R.Malla()
    for i in range(801):
        y=-23+i*.08
        h=altura(2.22,y)
        bordes=[h+.01,h-.65+.14*sin(y*1.12),h-2.42+.28*sin(y*.47),h-4.54+.55*sin(y*.29),-37]
        m.punto((2.22,y,bordes[indice]),.5)
        m.punto((2.22,y,bordes[indice+1]),.5)
        if i:m.caras.append((2*i-2,2*i-1,2*i+1,2*i))
    m.crear('Estrato '+str(indice),corte,mat,(X,Y,0))

templo.vista_inicial(inicio)
for a in bpy.context.screen.areas:
    if a.type=='VIEW_3D':
        a.spaces.active.camera=inicio.camera
        a.spaces.active.region_3d.view_perspective='CAMERA'
        a.spaces.active.region_3d.view_location=inicio.cursor.location
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'Jerusalen_olivar.blend'),compress=True)
