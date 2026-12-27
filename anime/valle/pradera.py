"""Construye la versión verde desde Valle_del_olivo_rio.blend. Unidades en metros."""
from pathlib import Path
import math,random,sys
import bpy,numpy as np
from mathutils import Vector
from math import sin,cos,pi,exp
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
import relieve as R,olivar as O,tema_anime as T,pintura as P,valle
from nodos import lin
r=random.Random(4808)
base=next(c for c in bpy.data.collections if c.name.startswith('VALLE '))
prado=R.coleccion('12   Pradera de las amapolas',base)
pueblo=R.coleccion('13   Aldea de la orilla',base)
P.BRUMA=bpy.data.node_groups['Valle · Perspectiva aérea']
def smooth(a,b,t):
    k=np.clip((t-a)/(b-a),0,1)
    return k*k*(3-2*k)
def expand(x,y):
    k=smooth(92,116,y)*smooth(163,130,y)
    return x+89*np.tanh((x-8)/13)*k,y+216*np.clip((y-96)/48,0,1)
def montes(x,y):
    u=x+.19*(y-210)
    h=18+9*np.sin(.027*y)+7*np.sin(.048*y+.015*x)
    h+=3*np.sin(.093*y+.056*x)+2*np.cos(.18*y-.08*x)+1.3*np.sin(.27*y+.19*x)
    return smooth(116,202,u)*smooth(119,155,x)*smooth(305,210,x)*smooth(88,160,y)*smooth(424,300,y)*h
def cortar(x,y):
    return smooth(89,110,y)*smooth(170,135,y)
def malla(o):
    me=o.data
    p=np.empty(3*len(me.vertices),dtype='f')
    me.vertices.foreach_get('co',p)
    return p.reshape(-1,3)
def aplica(o,p):
    o.data.vertices.foreach_set('co',p.ravel())
    o.data.update()
def atributo(me,nom,v):
    a=me.attributes.new(nom,'FLOAT','POINT')
    a.data.foreach_set('value',np.asarray(v,dtype='f').ravel())
# La expansión se anula a la altura del delta. Cada grupo de cascajo conserva su tamaño.
ter=bpy.data.objects['Sendero y cuenca']
agua=bpy.data.objects['Río, brazos y lago']
for o in list(base.all_objects):
    n=o.name
    if o in (ter,agua) or n.startswith(('Sierra ·','Mesa norte','Mesa de los vientos','Cornisa de poniente','Último paso','Gravas y cantos','Juncales','Destellos')):
        p=malla(o)
        x,y,z=p.T
        a,b=expand(x,y)
        if o==ter:
            z+=montes(a,b)
            atributo(o.data,'verde',smooth(94,156,b)*smooth(392,314,b)*smooth(0,1.4,z+9.45)*smooth(408,184,np.abs(a)))
        elif n.startswith(('Mesa','Cornisa','Último')):
            z-=cortar(x,y)*48
        elif n.startswith(('Gravas','Juncales','Destellos')):
            # Aplicar una traslación rígida a cada elemento.
            starts=[0]
            if n.startswith('Gravas'):
                starts=[i for i,q in enumerate(o.data.polygons) if q.loop_total>=5]
                starts=[min(o.data.polygons[i].vertices) for i in starts]
            else:starts=np.arange(0,len(p),5 if n=='Juncales' else 4)
            ids=np.repeat(starts,np.diff(np.append(starts,len(p))))
            a=x+(a-x)[ids]
            b=y+(b-y)[ids]
        x[:]=a;y[:]=b
        aplica(o,p)
    elif o.location.y>87:
        x,y,z=o.location
        a,b=expand(x,y)
        if 'cornisa' in n:z-=48*cortar(x,y)
        else:z+=montes(a,b)
        o.location=(a,b,z)
# El agua mantiene el atributo de profundidad de la cuenca.
def mat(name,hex):
    m,g=P.mat(name,'Verde oliva')
    m.diffuse_color=lin(hex)
    return m,g
def fin(m,g,col,bruma=True):
    T._sale(g,g.grupo(P.BRUMA,Pigmento=col)[0] if bruma else col)
    valle.ordenar(m.node_tree)
    return m
def colores(g,v,stops):
    return P.banda(g,v,[(t,lin('#'+c)) for t,c in stops])
def tono_agua():
    m,g=mat('Lago · Azul de mediodía','#1e6095')
    pos=g.n('ShaderNodeNewGeometry').outputs['Position']
    x,y,z=g.xyz(pos)
    f=P.atributo(g,'calado')
    brisa=P.toque(g,g.vec(y,x,0),.063,3)
    ola=P.toque(g,g.vec(y,x,0),.39,8)
    col=colores(g,f,[(-.05,'becfb6'),(.12,'70b5b8'),(.76,'3b9cae'),(1.62,'2e81ac'),(2.9,'20689e'),(4,'185189')])
    col=P.escala(g,col,g.suma(g.rampa(brisa,.26,.72,.86,1.14),g.por(g.resta(ola,.5),.15)))
    sol=g.por(g.rampa(g.m('ABSOLUTE',g.resta(y,181)),16,88,1,.06),g.rampa(x,-100,60,.24,1))
    col=g.mezcla(g.por(sol,g.rampa(ola,.653,.746,0,1)),col,lin('#e8fffc'))
    col=g.mezcla(g.rampa(g.n('ShaderNodeCameraData').outputs['View Distance'],70,360,0,.15),col,lin('#6ebfe8'))
    return fin(m,g,col,False)
agua.data.materials[0]=tono_agua()
def hierba(g,cerca):
    pos=g.n('ShaderNodeNewGeometry').outputs['Position']
    x,y,z=g.xyz(pos)
    uv=g.vec(g.suma(x,g.por(z,.42)),y,0)
    macro=P.toque(g,uv,.23 if cerca else .037,1.21)
    pincel=P.toque(g,uv,2.9 if cerca else .31,1.5)
    v=g.suma(g.suma(g.por(P.luz(g),.56),g.por(macro,.54)),g.por(g.resta(pincel,.5),.33))
    col=colores(g,v,[(.12,'1e4043'),(.38,'2b5345'),(.51,'436836'),(.66,'608436'),(.74,'789b3c'),(.89,'90b73f'),(1.05,'bbca60')])
    if cerca:
        d=P.atributo(g,'paso')
        col=g.mezcla(g.rampa(g.suma(d,g.por(pincel,.53)),.84,1.58,.56,0),col,lin('#a6bd50'))
    else:
        dist=g.n('ShaderNodeCameraData').outputs['View Distance']
        col=g.mezcla(g.rampa(dist,65,360,0,.56),col,lin('#396784'))
    return col
# Mezclar pradera y terreno seco en el mismo material del valle.
from nodos import G
g=G.__new__(G)
g.x=0;g.paneles={}
ar=ter.data.materials[0].node_tree
em=next(n for n in ar.nodes if n.type=='EMISSION')
g.t=ar
col=hierba(g,False)
col=g.mezcla(P.atributo(g,'verde'),em.inputs[0].links[0].from_socket,col)
g.con(col,em.inputs[0])
valle.ordenar(ar)

# Ladera de poniente. Sendero diagonal que asciende hacia el norte.
def camino(y):
    return -146+.53*(y-220)+1.3*sin(.23*(y-220))
def loma(x,y):
    v=y-220
    u=x+146
    h=14.3+6.4*math.tanh(v/23)-.18*u-.010*max(u-3,0)**2
    h+=.25*sin(.22*u+.24*v)+.16*cos(.34*v-.11*u)
    h+=R.paso(1,6,abs(x-camino(y)))*(.48*sin(.35*u+.12*v)+.25*cos(.52*v))
    # Descanso de la pendiente entre la cresta y la playa.
    pie=4.8-.32*(u-22)+1.3*sin(.16*v+.17*u)+.57*cos(.27*v-.31*u)-.008*max(0,u-26)**2
    h+=R.paso(18,35,u)*(pie-h)
    return h-42*R.paso(25+4*sin(.11*u),66,abs(v))-48*R.paso(-18+4*cos(.18*v),-58,u)
a=R.Malla('paso')
prev=None
for y in np.arange(149,291,.36):
    row=[]
    for x in np.arange(-208,-91,.34):
        row.append(a.punto((x,y,loma(x,y)),abs(x-camino(y))))
    if prev:a.une(prev,row,False)
    prev=row
m,g=mat('Pradera · Hierba al sol','#719535')
a.crear('Ladera florida',prado,fin(m,g,hierba(g,True),False),suave=True)
print('Cuenca preparada',flush=True)
# Hierbas y pétalos en malla, sin texturas de cámara.
a=R.Malla()
flores=R.Malla()
for i in range(15600):
    x=r.uniform(-160,-114)
    y=220+r.uniform(-1,1)*min(28,(x+164)*.66)
    dist=abs(x-camino(y))
    if dist<1.07+r.random()*.43 and r.random()>.039:continue
    z=loma(x,y)
    if z<-5:continue
    v=.53+.21*sin(x*1.53+y*.86)+r.uniform(-.18,.18)
    tam=r.uniform(.09,.39)*min(1,dist*.68+.16)
    for j in range(7):
        t=r.random()*6.28
        u,w=cos(t),sin(t)
        xx,yy=x+.088*u,y+.088*w
        h=tam*r.uniform(.62,1.2)
        p=a.punto((xx,yy-.021,z-.063),v-.25)
        a.punto((xx+.02,yy+.024,z-.063),v-.19)
        a.punto((xx+h*u*.6,yy+h*w*.6,z+h*.73),v+.14)
        a.punto((xx+h*u*.27,yy+h*w*.27-.032,z+h*.54),v)
        a.caras.extend([(p,p+1,p+3),(p+3,p+1,p+2)])
    if dist>1.38 and sin(x*1.15+y*.68)+cos(.83*y-.39*x)+r.random()>1.71:
        tono=r.choice([.1,.12,.17,.16,.72,.95])
        for j in range(r.randint(2,5)):
            xx,yy=x+r.uniform(-.24,.24),y+r.uniform(-.24,.24)
            h=loma(xx,yy)+r.uniform(.15,.35)
            rad=r.uniform(.022,.058)
            q=flores.punto((xx,yy,h),tono-.066)
            for k in range(6):
                t=k*pi/3
                flores.punto((xx+rad*cos(t),yy+rad*sin(t),h+rad*(.62+.52*cos(t))),tono+.035)
                flores.caras.append((q,q+1+k,q+1+(k+1)%6))
m,g=mat('Brote · Hierba','#779835')
col=colores(g,P.atributo(g),[(.05,'203d27'),(.33,'385a25'),(.54,'5b812b'),(.82,'98ba38'),(1,'c9d856')])
a.crear('Pastos de primavera',prado,fin(m,g,col))
m,g=mat('Flores · Amapola y margarita','#ba2723')
col=colores(g,P.atributo(g),[(.035,'87211f'),(.14,'c02d21'),(.21,'f04c2d'),(.69,'f3c345'),(.9,'fff7cf')])
flores.crear('Amapolas y margaritas',prado,fin(m,g,col))
piedra=R.Malla()
for i in range(75):
    x,y=r.uniform(-155,-117),r.uniform(194,245)
    if abs(x-camino(y))<2:continue
    w=r.uniform(.08,.57)
    R.roca(piedra,r,(x,y,loma(x,y)-.18*w),w,w*.85,w*.74,0,'chica')
x,y=-146,225
R.roca(piedra,r,(x,y,loma(x,y)-.19),1.84,.54,.74,.57)
piedra.crear('Losas del prado',prado,P.piedra('Pedernal'))
for i in range(155):
    x,y=r.uniform(-149,-115),r.uniform(180,262)
    if abs(x-camino(y))<2 or loma(x,y)<-6 or (x<-135 and abs(y-220)<8):continue
    O.plantar(prado,bpy.data.collections['Lentisco 17'],'Mata de la pradera',x,y,r.uniform(.32,1.05),r.random()*6.28,loma(x,y)-.13)
# Poblado y arbolado sobre la ribera opuesta.
from mathutils.bvhtree import BVHTree
tree=BVHTree.FromPolygons([v.co for v in ter.data.vertices],[p.vertices[:] for p in ter.data.polygons])
def suelo(x,y):
    p=tree.ray_cast((x,y,145),(0,0,-1))[0]
    return p.z
casas=list(bpy.data.collections['11   Aldeas de adobe'].objects)
for i in range(44):
    x,y=121+r.uniform(0,12),166+r.gauss(0,18)
    z=suelo(x,y)
    if z<-8.9:continue
    o=casas[i%len(casas)].copy()
    pueblo.objects.link(o)
    o.location=(x,y,z-.37)
for i in range(680):
    x,y=r.choice([r.uniform(103,164),r.uniform(-126,-82)]),r.uniform(125,316)
    z=suelo(x,y)
    if z<-9.35 or z>0:continue
    O.plantar(pueblo,bpy.data.collections['Lentisco 17'],'Arboleda',x,y,r.uniform(.72,2.15),r.random()*6.28,z-.18)
for i in range(275):
    x,y=r.uniform(-126,-105),r.uniform(180,246)
    z=loma(x,y)
    if z<suelo(x,y)+.1:continue
    O.plantar(prado,bpy.data.collections['Lentisco 17'],'Retama',x,y,r.uniform(.55,1.39),r.random()*6.28,z-.15)
del tree
# Actualizar tomas del río y sumar los encuadres de la pradera.
def apuntar(sc,p,t,f):
    cam=sc.camera
    cam.location=p
    cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f
for sc in list(bpy.data.scenes):
    i=int(sc.name[:2])
    if i in (7,10):sc.camera.location.y+=216
    if i==5:apuntar(sc,(12,77,42),(8,244,-3),32)
    if i==8:apuntar(sc,(36,329,33),(9,372,-9),34)
    if i==9:
        sc.camera.location.y=278
        sc.camera.data.ortho_scale=872
for n,p,t,f in [
 ('11  Pradera sobre el lago',(-159,220,18.77),(-100,220,11.6),34),
 ('12  Camino de las amapolas',(-158,210,16.4),(-117,225,10.6),34),
 ('13  Lago desde lo alto',(-228,161,122),(3,231,-6),30)]:
    sc=bpy.data.scenes.new(n)
    sc.collection.children.link(base)
    T.render(sc,1920,1080,32)
    sc.world=bpy.data.scenes[0].world
    sc.frame_end=240
    sc.render.fps=24
    sc.render.filepath='//renders/'+n[:2]+'_'
    sc.cursor.location=(camino(220),220,loma(camino(220),220))
    valle.camara(sc,sc.collection,'Cámara '+n,*p,1100,378)
    apuntar(sc,p,t,f)
bpy.context.window.scene=bpy.data.scenes[10]
bpy.context.preferences.filepaths.save_version=0
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_pradera.blend'),compress=True)
