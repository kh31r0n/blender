"""Abrir Valle_del_olivo.blend y ejecutar en segundo plano con Blender 5.2."""
from pathlib import Path
import sys, random, math
import bpy
import numpy as np
from mathutils import Vector
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
import valle, relieve as R, olivar, pintura as P, tema_anime as T
from nodos import lin
r=random.Random(243)
base=next(c for c in bpy.data.collections if c.name.startswith('VALLE '))
c=R.coleccion('09   Río y lago',base)
orilla=R.coleccion('10   Riberas y cascajo',base)
pueblos=R.coleccion('11   Aldeas de adobe',base)
P.BRUMA=bpy.data.node_groups['Valle · Perspectiva aérea']
def curva(a,b,t):
    q=np.clip((t-a)/(b-a),0,1)
    return q*q*(3-2*q)
def nivel(y):
    return -9.45+np.maximum(y-166,0)*.009
def cauce(x,y):
    # Distancia firmada a la unión del vaso lacustre, brazos del delta y meandros.
    t=(y-123)/29
    lago=22*(np.hypot((x-8-1.8*np.sin(y*.17))/21,t)-1)+.6*np.sin(.53*x+.29*y)+.4*np.cos(.84*y-.21*x)
    centro=9+11*np.sin((y-172)*.097)+3*np.sin((y-161)*.16)
    centro=centro*curva(160,181,y)+10*(1-curva(160,181,y))
    ancho=5.3+.74*np.sin(y*.37)+1.28*np.cos(y*.152)
    ancho=ancho*curva(160,177,y)+3.65*(1-curva(160,177,y))
    rio=np.maximum.reduce([np.abs(x-centro)-ancho,162-y,y-302])
    d=np.minimum(lago,rio)
    for a,b,w in [(-15,-1.9,1.65),(-5,-1.1,1.49),(3,1.25,1.52),(12,2.6,1.26)]:
        u=np.clip((169-y)/29,0,1)
        eje=10+u*a+b*np.sin(4*u)+.48*np.sin(.46*y+a)
        d=np.minimum(d,np.maximum(np.abs(x-eje)-w-.35*np.cos(.54*y+a),np.maximum(y-169,133-y)))
    return d+.15*np.sin(1.9*x+.75*y)+.10*np.sin(2.57*y-1.1*x)
# Conservar las filas originales junto al olivo y las montañas. Interpolar la zona de trabajo.
ter=bpy.data.objects['Sendero y cuenca']
me=ter.data
v=np.empty(len(me.vertices)*3,np.float32)
me.vertices.foreach_get('co',v)
v=v.reshape(-1,3)
nx=np.flatnonzero(v[:,1]!=v[0,1])[0]
v=v.reshape(-1,nx,3)
a,b=np.searchsorted(v[:,0,1],[80,324])
ys=np.arange(v[a,0,1],v[b,0,1]-.01,.25)
ix=np.searchsorted(v[:,0,1],ys).clip(1,len(v)-1)
alfa=((ys-v[ix-1,0,1])/(v[ix,0,1]-v[ix-1,0,1]))[:,None]
def interp(q):
    return q[ix-1]*(1-alfa)+q[ix]*alfa
x=interp(v[:,:,0])
y=np.broadcast_to(ys[:,None],x.shape)
z=interp(v[:,:,2])
d=cauce(x,y)
h=nivel(y)
# Conservar el recorrido hasta la playa. Las dos terrazas fluviales quedan por encima del agua.
peso=curva(80,94,y)*curva(324,300,y)*curva(96,51,np.abs(x-8))
ladera=.21*np.sin(.77*x+y*.28)+.32*np.sin(.26*x-y*.22)+.8*np.cos(.156*x+.13*y)
costa=h+.16*d+.03*np.sin(x*2+y)*curva(0,1,d)
bancal=h+.67+.128*d+ladera+1.7*curva(6,14,d)
nuevo=np.where(d<0,h-np.minimum(-d*.32,4),costa+curva(2,13,d)*(np.maximum(bancal,z)-costa))
z+=peso*(nuevo-z)
for xx,yy in [(-10,183),(35,196)]:
    radio=np.maximum(abs(x-xx)/9,abs(y-yy)/5)
    forja=h+5.25+.086*(y-yy)
    z+=(forja-z)*curva(1.65,.89,radio)*curva(3,7,d)

def unir(q,m):
    return np.concatenate([q[:a],m,q[b:]])
coords=unir(v,np.stack((x,y,z),axis=2))
def grid(nombre,co,mask,attrs):
    rows,cols=co.shape[:2]
    ids=np.arange(rows*cols,dtype=np.int32).reshape(rows,cols)[:-1,:-1]
    if mask is not None:ids=ids[mask]
    faces=ids.reshape(-1,1)+np.array([0,1,cols+1,cols],dtype=np.int32)
    mesh=bpy.data.meshes.new(nombre)
    mesh.vertices.add(rows*cols)
    mesh.vertices.foreach_set('co',np.ascontiguousarray(co,dtype=np.float32).ravel())
    mesh.loops.add(faces.size)
    mesh.loops.foreach_set('vertex_index',faces.ravel())
    mesh.polygons.add(len(faces))
    mesh.polygons.foreach_set('loop_start',np.arange(len(faces),dtype=np.int32)*4)
    for name,val in attrs.items():
        mesh.attributes.new(name,'FLOAT','POINT').data.foreach_set('value',np.asarray(val,dtype=np.float32).ravel())
    mesh.update(calc_edges=True)
    mesh.shade_smooth()
    return mesh
attrs={}
for nom,final in [('margen',4),('desgaste',0)]:
    q=np.empty(len(me.vertices),np.float32)
    me.attributes[nom].data.foreach_get('value',q)
    q=q.reshape(-1,nx)
    m=interp(q)
    m+=(final-m)*curva(94,101,y)
    attrs[nom]=unir(q,m)
suelo=grid('Cuenca excavada',coords,None,attrs)
suelo.materials.append(me.materials[0])
ter.data=suelo
def sample(tab,px,py):
    j=max(0,min(len(ys)-2,int((py-ys[0])*4)))
    u=(py-ys[j])*4
    return float((1-u)*np.interp(px,x[j],tab[j])+u*np.interp(px,x[j+1],tab[j+1]))
def altura(px,py):return sample(z,px,py)
for o in list(base.all_objects):
    px,py,pz=o.location
    if o.name.startswith(('Derrubios 3','Piedras del sendero 3')):
        bpy.data.objects.remove(o,do_unlink=True)
    elif 81<py<322 and (o.name.startswith(('Paja del camino','Matorral','Acebuche'))):
        if sample(d,px,py)<.54:bpy.data.objects.remove(o,do_unlink=True)
        else:o.location.z=altura(px,py)-.024
guia=next(o for o in base.all_objects if o.name.startswith('Guía de pasos'))
sp=guia.data.splines[0]
for i,p in enumerate(sp.points):
    t=i*94/(len(sp.points)-1)
    px=R.eje(t)
    p.co=(px,t,(altura(px,t) if t>81 else R.rasante(t))+.004,1)
guia.data.path_duration=282
guia.name='Guía de pasos · Hasta la playa'
def pigmento(nombre,hexcolor):
    mat,g=P.mat(nombre,'Bruma azul')
    mat.diffuse_color=lin(hexcolor)
    return mat,g
def fin(mat,g,col):
    T._sale(g,g.grupo(P.BRUMA,Pigmento=col)[0])
    valle.ordenar(mat.node_tree)
    return mat
def agua():
    mat,g=pigmento('Agua · Azul de lago y jade','#347f9c')
    uv=g.n('ShaderNodeTexCoord').outputs['Object']
    fondo=P.atributo(g,'calado')
    manchas=P.toque(g,uv,.35,1.7)
    ondas=P.toque(g,uv,1.32,7)
    orla=g.suma(fondo,g.por(g.resta(manchas,.5),.64))
    col=P.banda(g,orla,[(n,lin(hx)) for n,hx in [(-.07,'#d8e1bd'),(.08,'#9bb4a0'),(.45,'#72b7ab'),(1.1,'#479ca3'),(1.72,'#388caf'),(3.1,'#246b96'),(4.2,'#174c77')]])
    col=P.escala(g,col,g.suma(g.rampa(manchas,.14,.83,.76,1.21),g.por(g.resta(ondas,.5),.39)))
    col=g.mezcla(g.rampa(ondas,.776,.818,0,.54),col,lin('#d0f5fa'))
    col=P.escala(g,col,g.rampa(P.luz(g),.02,.9,.53,1))
    return fin(mat,g,col)
i,j=np.where(d<1.6)
sl=np.s_[i.min()-1:i.max()+2,j.min()-1:j.max()+2]
co=np.stack((x[sl],y[sl],h[sl]),axis=2)
water=grid('Espejo del agua',co,d[sl][:-1,:-1]<1.42,{'calado':(h-z)[sl]})
water.materials.append(agua())
R.objeto('Río, brazos y lago',water,c)
print('Cauce listo',flush=True)
# Selección por distancia a la lámina, con zonas despejadas para caminar.
def puntos(lo,hi,n):
    ii,jj=np.where((d>lo)&(d<hi)&(y>93)&(y<268))
    for k in r.choices(range(len(ii)),k=n):
        i,j=ii[k],jj[k]
        px,py=x[i,j]+r.uniform(-.13,.13),ys[i]+r.uniform(-.14,.14)
        yield float(px),float(py),altura(px,py)
m=R.Malla()
for px,py,pz in puntos(-.66,4.3,10800):
    if 95<py<111 and abs(px-10)<4:continue
    if math.cos(px*.67+py*.23)>.25 and r.random()<.86:continue
    w=.06+.49*r.random()**3
    R.roca(m,r,(px,py,pz-.15*w),w,w*.76,w*r.uniform(.42,.88),r.random()*6.28,'chica')
stone,g=pigmento('Grava · pizarra y pedernal','#a28d74')
value=g.suma(g.por(P.luz(g),.6),g.por(P.atributo(g),.86))
col=P.banda(g,value,[(0,lin('#393436')),(.54,lin('#62514a')),(.65,lin('#82746c')),(.99,lin('#a4937b')),(1.15,lin('#d3c2a2')),(1.56,lin('#f5e1bd'))])
stone=fin(stone,g,col)
o=m.crear('Gravas y cantos rodados',orilla,stone)
T.linea(o,'Castaño',.005)
m=R.Malla()
for px,py,pz in puntos(.12,2.7,1650):
    if py<101 or math.sin(py*.4+px*.23)<-.11:continue
    for j in range(21):
        u,v=px+r.uniform(-.29,.29),py+r.uniform(-.29,.29)
        t=r.uniform(0,6.28)
        w=r.uniform(.013,.038)
        l=r.uniform(.22,.99)
        dx,dy=w*math.sin(t),w*math.cos(t)
        i=m.punto((u-dx,v-dy,pz-.15),.08)
        m.punto((u+dx,v+dy,pz-.15),.14)
        m.punto((u+dx*3+dy*4,v+dy*3-dx*4,pz+l*.61),.5)
        m.punto((u+dy*10,v-dx*10,pz+l),r.uniform(.71,1))
        m.punto((u-dx*2+dy*4,v-dy*2-dx*4,pz+l*.61),.5)
        m.caras.extend([(i,i+1,i+2,i+4),(i+4,i+2,i+3)])
mat,g=pigmento('Carrizo · verdes y pajizos','#909b42')
col=P.banda(g,P.atributo(g),[(0,lin('#2b4734')),(.47,lin('#687637')),(.76,lin('#a9b951')),(1,lin('#efe09a'))])
m.crear('Juncales',orilla,fin(mat,g,col))
for px,py,pz in puntos(1.2,5,275):
    if py>103 and math.sin(py*.3+px*.21)>.05:
        olivar.plantar(orilla,bpy.data.collections['Lentisco 17'],'Lentisco de ribera',px,py,r.uniform(.53,1.59),r.random()*6.28,pz-.04)
m=R.Malla()
for px,py,pz in puntos(-12,-.39,2150):
    if py>220:continue
    l=r.uniform(.055,.56)
    w=r.uniform(.006,.037)
    p=nivel(py)+.016
    i=m.punto((px-l,py,p),.03)
    m.punto((px,py-w,p),.65)
    m.punto((px+l,py+w,p),.1)
    m.punto((px,py+w,p),.79)
    m.caras.append((i,i+1,i+2,i+3))
mat,g=pigmento('Reflejos rotos','#b4e4ed')
m.crear('Destellos',c,fin(mat,g,g.mezcla(P.atributo(g),lin('#62b0bf'),lin('#f3fffb')))).visible_shadow=False
# Las casas de azotea conservan los materiales pintados de Jerusalén.
with bpy.data.libraries.load(str(D.parent/'templo/Templo_de_Jerusalen_v2.blend')) as (src,dst):
    dst.meshes=[n for n in src.meshes if n.startswith('Casa de azotea')]
for mm in {m for mesh in dst.meshes for m in mesh.materials}:
    for node in list(mm.node_tree.nodes):
        if node.type=='EMISSION' and node.inputs[0].is_linked:
            ar=mm.node_tree
            tint=ar.nodes.new('ShaderNodeVectorMath')
            tint.operation='MULTIPLY'
            tint.inputs[1].default_value=(.93,.72,.46)
            tint.location=(node.location.x,node.location.y-210)
            ar.links.new(node.inputs[0].links[0].from_socket,tint.inputs[0])
            ar.links.new(tint.outputs[0],node.inputs[0])
for lado,cx,cy in [('Oeste',-10,180),('Este',35,193)]:
    for i in range(-2,3):
        for j in range(3):
            px,py=cx+i*3.39+j*.74,cy+j*3.31+math.cos(i)
            if sample(d,px,py)<6:continue
            o=R.objeto('Aldea '+lado,r.choice(dst.meshes),pueblos,(px,py,altura(px,py)-.14))
            o.rotation_euler.z=r.uniform(-.33,.29)
            o.scale=(.35,.35,r.uniform(.35,.49))
            T.linea(o,'Castaño',.056)
# Las escenas comparten el decorado. La planta se orienta con el norte arriba.
tomas=[
('05  El lago y el delta',(12,85,13),(8,161,-3.4),33),
('06  A ras del agua',(9,98,-7.87),(8,155,-6.39),31),
('07  Los meandros',(-3,151,4.7),(11,199,-8),32),
('08  La desembocadura',(30,114,28),(9,156,-9),34),
('09  Planta del cauce',(9,177,160),(9,177,0),345),
('10  Junto al río',(10,163,-7.6),(15,187,-7.15),32)]
for nombre,pt,fin,f in tomas:
    sc=bpy.data.scenes.new(nombre)
    sc.collection.children.link(base)
    T.render(sc,1920,1080,32)
    sc.world=bpy.data.scenes[0].world
    sc.render.fps=24
    sc.frame_end=240
    sc.unit_settings.system='METRIC'
    sc.render.filepath='//renders/'+nombre[:2]+'_'
    sc.cursor.location=(10,94,altura(10,94))
    cam=valle.camara(sc,sc.collection,'Cámara '+nombre,*pt,1100,378)
    cam.rotation_euler=(Vector(fin)-Vector(pt)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f
    if nombre.startswith('09'):
        cam.data.type='ORTHO'
        cam.data.ortho_scale=f
        cam.rotation_euler=(0,0,0)
    sc.view_layers[0].update()
    guia.hide_set(True,view_layer=sc.view_layers[0])
bpy.context.window.scene=bpy.data.scenes[4]
bpy.data.orphans_purge(do_recursive=True)
bpy.ops.file.pack_all()
bpy.context.preferences.filepaths.save_version=0
bpy.ops.wm.save_as_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_rio.blend'),compress=True)
