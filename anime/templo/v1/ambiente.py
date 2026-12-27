"""Figuración de fondo a escala y pluma de humo del altar."""
from math import sin,cos,pi,tau,atan2
from random import Random
import bpy
from mathutils import Vector as V
from canteria import Obra,coleccion,PATIO,repetir
from pigmentos import M,G,t,mix,simple,escala,mat,toque
from ciudad import altura

def brazo(a,p,q,r,s,mat):
    d=(q-p).normalized()
    u=d.orthogonal().normalized()
    v=d.cross(u)
    n=10
    an=[u*cos(tau*i/n)+v*sin(tau*i/n) for i in range(n)]
    a.caras([p+h*r for h in an]+[q+h*s for h in an],
            [(i,(i+1)%n,(i+1)%n+n,n+i) for i in range(n)]+[tuple(range(n,2*n)),tuple(range(n-1,-1,-1))],mat)

def ropa(a,filas,mat,pliegue=.06,capa=0):
    vertices=[]
    caras=[]
    n=24
    for j,(z,an,fo,zdrop) in enumerate(filas):
        for i in range(n):
            t=tau*i/n
            r=1+pliegue*(sin(t*9+j*.48)+.61*cos(t*6))
            vertices.append((an*r*cos(t),fo*r*sin(t),z+zdrop*cos(t)*capa))
            if j:
                p=(j-1)*n+i
                q=(j-1)*n+(i+1)%n
                caras.append((p,q,q+n,p+n))
    caras.extend([tuple(range(n-1,-1,-1)),tuple(range(len(vertices)-n,len(vertices)))])
    a.caras(vertices,caras,mat)

def figura(c,r,j):
    a=Obra()
    tuni=r.choice(["Lino","Trigo","Lino","Arena","Azul","Crudo"])
    capa=r.choice(["Carmín","Cedro","Lino","Azul","Tierra","Crudo","Trigo"])
    pelo=r.choice(["Cedro","Vano","Junta"])
    for s in (-1,1):
        a.bloque(.106*s,.058*s-.026,.012,.119,.242,.071,"Cedro")
        a.torno(.106*s,.058*s,.063,[(0,.048),(.33,.064)],"Piel",9)
    ropa(a,[(.15,.277,.194,0),(.21,.28,.196,0),(.69,.229,.167,0),(.94,.162,.114,0),
            (1,.174,.14,0),(1.31,.218,.15,0),(1.41,.202,.119,0),(1.47,.10,.107,0)],tuni)
    ropa(a,[(.929,.186,.138,0),(.99,.189,.138,0)],"Cedro")
    for s in (-1,1):
        p=V((.185*s,0,1.35))
        b=V((.266*s,-.047,1.08))
        q=V((.12*s,-.214,1.04 if j%3==0 else .985)) if s==1 or j%2 else V((.28*s,-.114,.85))
        brazo(a,p,b,.105,.087,tuni)
        brazo(a,b,q,.103,.078,tuni)
        brazo(a,q,q+(q-b).normalized()*.13,.045,.034,"Piel")
    ropa(a,[(1.115,.386,.233,.13),(1.30,.372,.214,.075),(1.41,.326,.197,.02),(1.486,.145,.135,0)],capa,.036,1 if j%2 else -1)
    a.torno(0,0,1.431,[(0,.08),(.062,.08),(.101,.103),(.212,.12),(.297,.075),(.307,.02)],"Piel")
    a.torno(0,0,1.626,[(0,.123),(.069,.122),(.109,.091),(.132,.018)],pelo)
    a.bloque(0,-.116,1.558,.027,.046,.045,"Piel")
    for s in (-1,1):
        a.bloque(.044*s,-.114,1.61,.029,.012,.012,"Vano")
    if j%3!=1:
        a.torno(0,-.064,1.43,[(0,.019),(.038,.073),(.108,.093)],pelo,10)
    if j%4!=0:
        velo="Crudo" if j%2 else capa
        a.torno(0,0,1.642,[(0,.146),(.074,.151),(.129,.108),(.143,.038)],velo,14)
        a.torno(0,0,1.70,[(0,.16),(.032,.159)],"Cedro",14)
        a.bloque(0,.089,1.294,.394,.129,.391,velo,.71)
        for s in (-1,1):
            brazo(a,V((.13*s,.016,1.664)),V((.205*s,-.019,1.38)),.049,.077,velo)
    return a.montar("Peregrino %02d"%j,c,linea=.011)

def peregrinos(base):
    c=coleccion("09  Peregrinos · figuración",base)
    for n,b in [("Piel","Piel trigueña"),("Crudo","Crema cálida"),("Lino","Lino crudo"),
                ("Azul","Teja pizarra"),("Carmín","Manto teja"),("Tierra","Pardo oso"),("Trigo","Cuerda de yute")]:
        simple(n,b,t(b,"Medio",.72),t(b))
    r=Random(573)
    patrones=[]
    def grupo(x,y,z,cant):
        ang=r.random()*tau
        for i in range(cant):
            a=ang+i*tau/cant
            d=(.38+.108*cant)*r.uniform(.85,1.27)
            px,py=x+cos(a)*d,y+sin(a)*d
            if len(patrones)<15:
                o=figura(c,r,len(patrones))
                patrones.append(o)
            else:
                o=repetir(r.choice(patrones),c,"Peregrino",(0,0,0))
            o.rotation_euler.z=a-pi/2+r.uniform(-.71,.71)
            o.location=(px,py,z if z is not None else altura(px,py)-.027)
            o.scale=(r.uniform(.965,1.088),)*3
    for x,y,n in [(-16,-63,3),(-39,-44,2),(16,-54,2),(6,-64,3),(-4,-56,1),(24,-70,2),
                (41,-36,1),(47,-21,2),(49,14,3),(46,18,2),(38,23,1),(45,43,2),(40,52,2),
                (-47,-6,4),(-35,37,2),(-9,-28,3),(9,-16,2),(-12,-13,2),(14,-23,1),(-46,-20,2),(-45,-35,3),(10,-57,2),(28,-57,2),(34,-38,1),
                (38,-16,3),(41,8,2),(53,34,2),(57,54,2),(-31,-53,2),(-1,-53,3),(-50,-10,2)]:
        grupo(x,y,PATIO,n)
    for x,y,n in [(20,19,2),(-13,18,2)]:
        grupo(x,y,9.07,n)
    for x,y,n in [(-21,-107,3),(-34,-105,2),(28,-109,2),(35,-107,3),(76,-108,2),
                  (87,-65,2),(86,-50,3),(86,25,2),(88,32,1),(1,-117,3),(-2,-136,2),
                  (-11,-142,3),(8,-127,2)]:
        grupo(x,y,None,n)
    for x,y,n in [(39,-31,2),(50,-34,1),(38,-2,1),(55,-18,3),(38,48,3),
                  (48,57,2),(-21,-59,2),(0,-74,2),(25,-66,3),(-17,-74,2)]:
        grupo(x,y,PATIO,n)
    grupo(1,-97,4.7,2)
    grupo(77.3,1,4.7,2)

def incienso(base):
    c=coleccion("10  Altar · humo y brasas",base)
    m,g=mat("Altar · Incienso","Crema cálida")
    m.surface_render_method="BLENDED"
    p=g.n("ShaderNodeTexCoord").outputs["Object"]
    x,y,z=g.xyz(p)
    uv=g.vec(g.suma(x,g.por(y,.92)),z)
    grano=toque(g,uv,.64,1.12)
    v=g.n("ShaderNodeLayerWeight").outputs["Facing"]
    dens=g.por(g.rampa(z,1.3,42,.167,0),g.rampa(v,.94,.18,.025,1))
    dens=g.por(dens,g.rampa(grano,.21,.67,.03,1))
    e=g.n("ShaderNodeEmission")
    e.inputs[0].default_value=mix(t("Nieve lila"),t("Crema cálida"),.47)
    tr=g.n("ShaderNodeBsdfTransparent")
    a=g.n("ShaderNodeMixShader")
    g.con(dens,a.inputs[0])
    g.con(tr.outputs[0],a.inputs[1])
    g.con(e.outputs[0],a.inputs[2])
    g.con(a.outputs[0],g.n("ShaderNodeOutputMaterial").inputs[0])
    M["Humo"]=m
    a=Obra()
    for j in range(4):
        vs=[]
        fs=[]
        for k in range(109):
            z=k*.43
            x=sin(z*.44+j*.72)*(.33+z*.049)-.24*z
            y=.15*z+cos(z*.41+j)*.68
            for i in range(18):
                t0=i*tau/18
                w=(.81+.054*z)*(1+.29*sin(t0*4+z*.51)+.28*cos(t0*2-z*1.3+j))
                vs.append((x+w*cos(t0),y+w*sin(t0),z))
                if k:
                    u=(k-1)*18+i
                    v=(k-1)*18+(i+1)%18
                    fs.append((u,v,v+18,u+18))
        a.caras(vs,fs,"Humo")
    o=a.montar("Incienso · pluma",c,(-2,-18,10.84))
    o.visible_shadow=False
    o.data.shade_smooth()
    r=Random(604)
    m,g=mat("Altar · Rescoldo","Teja miel")
    import tema_anime as T
    T._sale(g,t("Teja miel","Sol",1.87))
    M["Ascua"]=m
    a=Obra()
    for j in range(52):
        a.torno(r.uniform(-1.75,1.75),r.uniform(-1.75,1.75),0,[(0,.22),(.21,.144),(r.uniform(.25,.71),.007)],"Ascua" if j%3 else "Cedro",5)
    a.montar("Fuego de la ofrenda",c,(-2,-18,10.77))
