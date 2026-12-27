"""Abrir Valle_del_olivo_pradera.blend y ejecutar con Blender 5.2."""
from pathlib import Path
import sys,random,math
import bpy,numpy as np
from math import sin,cos,pi
from mathutils import Vector
from mathutils.bvhtree import BVHTree
D=Path(__file__).resolve().parent
sys.path[:0]=[str(D),str(D.parent)]
import valle,relieve as R,pintura as P,tema_anime as T
from nodos import lin
P.BRUMA=bpy.data.node_groups['Valle · Perspectiva aérea']
base=next(c for c in bpy.data.collections if c.name.startswith('VALLE '))
c=R.coleccion('14   Playa de cantos · Sureste',base)
r=random.Random(881)
b=BVHTree.FromObject(bpy.data.objects['Sendero y cuenca'],bpy.context.evaluated_depsgraph_get())
def xy(u,v):return 50+.72*u-.694*v,125+.694*u+.72*v
def peso(u,v):
    return R.paso(1,.73,math.hypot(u/29,(v+1.5)/9)+.035*sin(.86*u)+.024*cos(2*v))
def suelo(u,v):
    x,y=xy(u,v)
    z=b.ray_cast((x,y,120),(0,0,-1))[0].z
    altura=.108+.041*sin(u*1.12+.5*v)+.036*sin(v*1.37-u*.3)+.013*sin(5*u+2*v)
    return z-.086+(.086+altura)*peso(u,v)
def col(g,f,puntos):
    return P.banda(g,f,[(a,lin('#'+h)) for a,h in puntos])
def fin(m,g,pig):
    T._sale(g,g.grupo(P.BRUMA,Pigmento=pig)[0])
    valle.ordenar(m.node_tree)
    return m
# Retirar únicamente las cañas previas cubiertas por la playa. El resto del río sigue intacto.
import bmesh
juncos=bpy.data.objects['Juncales'].data
bm=bmesh.new()
bm.from_mesh(juncos)
verts=list(bm.verts)
quitar=[]
for j in range(0,len(verts),5):
    px,py,_=verts[j].co
    u=.72*(px-50)+.694*(py-125)
    v=-.694*(px-50)+.72*(py-125)
    if peso(u,v)>.05:quitar.extend(verts[j:j+5])
bmesh.ops.delete(bm,geom=quitar,context='VERTS')
bm.to_mesh(juncos)
bm.free()
# Base ondulada hundida en la cuenca a lo largo del perímetro.
m=R.Malla()
prev=None
for v in np.linspace(-11,8,143):
    row=[]
    for u in np.linspace(-30,30,471):
        x,y=xy(u,v)
        row.append(m.punto((x,y,suelo(u,v)),peso(u,v)))
    if prev:m.une(prev,row,False)
    prev=row
mat,g=P.mat('Playa · Basalto molido','Carbón')
pos=g.n('ShaderNodeNewGeometry').outputs['Position']
f=P.toque(g,pos,7.2,1.4)
f=g.suma(f,g.por(g.resta(P.toque(g,pos,1.06),.5),.56))
pig=col(g,f,[(.1,'222632'),(.41,'363747'),(.58,'545461'),(.617,'756d66'),(.8,'b59a70')])
pig=g.mezcla(g.rampa(P.atributo(g),.24,.84),lin('#937955'),pig)
m.crear('Lecho de grava',c,fin(mat,g,P.sombra(g,pig,.15,.72)),suave=True)
# Cantos elipsoidales irregulares. Dos coronas de caras y una cara superior facetada.
def piedras(n,nombre,grande):
    a=R.Malla()
    for j in range(n):
        u,v=r.uniform(-28,28),r.uniform(-10,7)
        if peso(u,v)<r.random()*.84+.13:continue
        z=suelo(u,v)
        if z<-9.56:continue
        x,y=xy(u,v)
        t=r.random()*6.28
        rx=(.11+.51*r.random()**3) if grande else .024+.093*r.random()**1.5
        if grande and abs(u)<6 and abs(v)<4:continue
        ry=rx*r.uniform(.52,.93)
        h=rx*r.uniform(.31,.65)
        tint=r.random()
        z-=.18*h
        ca,sa=cos(t),sin(t)
        k=len(a.vertices)
        for i in range(6):
            ang=i*pi/3+r.uniform(-.16,.16)
            xx,yy=rx*cos(ang),ry*sin(ang)
            dx,dy=ca*xx-sa*yy,sa*xx+ca*yy
            a.punto((x+dx,y+dy,z+h*r.uniform(-.22,.45)),tint)
            s=r.uniform(.41,.78)
            a.punto((x+s*dx,y+s*dy,z+h*r.uniform(.76,1)),tint)
            p=k+i*2;q=k+(i*2+2)%12
            a.caras.append((p,q,q+1,p+1))
        a.caras.append(tuple(range(k+1,k+12,2)))
        a.caras.append(tuple(range(k+10,k-1,-2)))
    mat,g=P.mat(nombre,'Gris piedra')
    tone=P.atributo(g)
    l=g.suma(g.por(P.luz(g),.6),g.por(tone,.63))
    p=col(g,l,[(.1,'161e2b'),(.31,'292e3c'),(.50,'3f4758'),(.59,'525968'),(.77,'696c70'),(.89,'a18e77'),(1.05,'d5bb92'),(1.26,'f7d897')])
    a.crear(nombre,c,fin(mat,g,P.sombra(g,p,.09,.52)))
piedras(49500,'Cantos oscuros · Sílex y pizarra',False)
piedras(320,'Piedras de la ribera',True)
# Bordes de esparto. Se mantiene libre el paso central.
a=R.Malla()
for j in range(5400):
    u,v=r.uniform(-27,27),r.uniform(-9,7)
    if peso(u,v)<.18:continue
    limite=3.12+.71*sin(.87*u)+.39*cos(u*.48)
    if abs(v)<limite and (abs(u)<6 or r.random()>.05):continue
    if .74*sin(.54*u+.81*v)+.42*cos(v*2-.22*u)+r.random()<.19:continue
    x,y=xy(u,v)
    z=suelo(u,v)
    if z<-9.41:continue
    tam=r.uniform(.24,.63)*(.48 if abs(v)<2 else 1)
    color=r.uniform(-.15,.16)
    for i in range(17):
        t=r.random()*6.28
        h=tam*r.uniform(.56,1.35)
        dx,dy=h*cos(t),h*sin(t)
        w=r.uniform(.009,.024)
        xx,yy=x+.19*dx,y+.19*dy
        k=len(a.vertices)
        for f,e,an,valor in [(0,-.06,1,.09),(.16,h*.65,.82,.44),(.39,h*.92,.52,.73)]:
            for lado in (-1,1):
                a.punto((xx+f*dx+lado*w*an*sin(t),yy+f*dy+-lado*w*an*cos(t),z+e),valor+color)
        a.punto((xx+.68*dx,yy+.68*dy,z+h*r.uniform(.84,1.09)),.91+color)
        a.caras.extend([(k,k+1,k+3,k+2),(k+2,k+3,k+5,k+4),(k+4,k+5,k+6)])
mat,g=P.mat('Esparto · Oro seco','Crema casa')
pig=col(g,P.atributo(g),[(0,'4a3728'),(.21,'79512d'),(.43,'b27b35'),(.67,'e2a949'),(.84,'f4c668'),(1,'fff0ad')])
a.crear('Matas doradas',c,fin(mat,g,pig))
for n,p,t,f in [
('14  Playa de cantos',(52,123,-7.8),(13,193,-13.8),35),
('15  El pedregal',(65,107,5),(49,128,-8),35),
('16  Orilla y espigas',(47,119,-7.7),(33,145,-8.92),34)]:
    s=bpy.data.scenes.new(n)
    s.collection.children.link(base)
    T.render(s,1920,1080,32)
    s.world=bpy.data.scenes[0].world
    s.frame_end=240;s.render.fps=24
    s.render.filepath='//renders/'+n[:2]+'_'
    s.cursor.location=(50,125,suelo(0,0)+.04)
    cam=valle.camara(s,s.collection,'Cámara '+n,*p,1100,378)
    cam.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    cam.data.lens=f
bpy.context.window.scene=bpy.data.scenes[13]
bpy.context.preferences.filepaths.save_version=0
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(D/'legacy'/'Valle_del_olivo_playa.blend'),compress=True)
