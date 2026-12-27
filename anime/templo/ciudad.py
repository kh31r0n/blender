"""Calles, casas, vegetación y lomas para los planos de establecimiento."""
import bpy
from math import cos,sin,pi,tau,sqrt,exp
from random import Random
from mathutils import Vector as V
from canteria import coleccion,Obra,arco,objeto,repetir
from relieve import Malla,paso,roca
import pigmentos as P
import pinceles as K
from pigmentos import M,t,G,mix,escala,mat,banda,fin,toque,atributo
import olivar

def altura(x,y):
    r=sqrt(x*x+y*y)
    col=10.6*sin(x*.028+y*.009)+6.6*sin(y*.046-.019*x)+3.6*cos(x*.064+y*.041)+1.5*cos(y*.14+x*.144)
    return paso(146,370,r)*(8.5+col*.54)+paso(254,680,r)*(6.0+4.8*sin(x*.015-y*.013))

def suelo(c):
    m,g=mat("Suelos · Polvo y hierba","Crema casa")
    p=g.n("ShaderNodeNewGeometry")
    x,y,z=g.xyz(p.outputs["Position"])
    uv=g.vec(x,y)
    cr=toque(g,uv,.12,1.12)
    fino=toque(g,uv,1.13,1.12)
    gr=toque(g,uv,.033,1.1)
    k=g.suma(gr,g.suma(g.por(g.resta(cr,.5),.64),g.por(g.resta(fino,.5),.33)))
    ladera=banda(g,k,[(.17,mix(t("Follaje bosque","Medio"),t("Abeto","Medio"),.35)),(.27,t("Follaje bosque","Medio")),(.30,mix(t("Follaje bosque"),t("Selva hoja"),.45)),
                     (.41,t("Follaje bosque")),(.44,mix(t("Prado dorado"),t("Crema casa"),.55)),(.53,mix(t("Crema casa"),t("Prado dorado"),.22)),
                     (.56,t("Crema casa")),(.74,t("Crema casa","Claro")),(.79,t("Piedra rosada"))])
    # Dos calles de trazado sinuoso que rodean el recinto.
    def calle(v,u,d):
        q=g.suma(d,g.por(g.m("SINE",g.por(u,.057)),1.13))
        return g.m("ABSOLUTE",g.resta(g.m("ABSOLUTE",v),q))
    f=g.m("MINIMUM",calle(x,y,87),calle(y,x,109))
    d=g.suma(f,g.suma(g.por(g.resta(cr,.5),3.5),g.por(g.resta(fino,.5),1.4)))
    f0=g.m("ABSOLUTE",g.suma(x,g.por(g.m("SINE",g.por(y,.097)),2.8)))
    d=g.m("MINIMUM",d,g.suma(f0,g.rampa(y,-114,-89,0,40)))
    camino=g.mezcla(g.rampa(g.suma(cr,g.por(g.resta(fino,.5),.5)),.47,.53),t("Piedra rosada"),mix(t("Crema casa","Claro"),t("Crema tapia"),.4))
    c0=g.mezcla(g.rampa(d,2.45,5.1),camino,ladera)
    lit=g.rampa(g.suma(P.luz(g),g.por(g.resta(fino,.5),.14)),.10,.16)
    c0=escala(g,c0,g.suma(1,g.por(g.rampa(fino,.44,.56,-.5,.5),.09)))
    c0=g.mezcla(lit,K.tinte(g,c0,mix(t("Lavanda","Medio"),t("Lavanda"),.45)),c0)
    fin("Tierra",m,g,P.sombra(g,c0,1.6,.38))
    s=Malla()
    filas=list(range(-850,-320,10))+list(range(-320,-150,4))+list(range(-150,151,2))+list(range(154,322,4))+list(range(324,860,10))
    prev=None
    for y0 in filas:
        fila=[]
        for x0 in filas:
            fila.append(s.punto((x0,y0,altura(x0,y0)-.03),.5))
        if prev:
            s.une(prev,fila,False)
        prev=fila
    s.crear("Calles de Jerusalén y colinas",c,m,suave=True)
    m,g=mat("Sierras · Polvo azul","Teja pizarra")
    l=g.vm("DOT_PRODUCT",g.n("ShaderNodeNewGeometry").outputs["Normal"],(-.36,-.86,.39))
    c0=g.mezcla(g.rampa(l,.34,.46),mix(t("Lavanda","Sombra"),t("Azul de sombra"),.5),mix(t("Crema casa","Medio"),t("Lavanda clara"),.35))
    fin("Sierras",m,g,c0)
    for nivel in range(2):
        s=Malla()
        for j in range(-11,8):
            fila=[]
            for i in range(800):
                a=tau*i/800
                d=652+nivel*193+j*8.5+36*sin(a*11)
                h=17+5*sin(a*17+nivel)+3.2*cos(a*32+3*nivel)+1.1*sin(a*82)+2.11*sin(a*51+j*.43)
                h+=7*nivel+4*sin(a*5)-abs(j)*6.2
                fila.append(s.punto((cos(a)*d,sin(a)*d,h),.5))
            if j>-11:
                s.une(fila,prev)
            prev=fila
        s.crear("Sierra del horizonte",c,m,suave=True)

def casa(c,r,n):
    a=Obra()
    w=r.uniform(6.25,9.5)
    d=r.uniform(6.24,9.47)
    h=r.choice((4.12,4.67,5.41,6.13,7.68,8.37))
    material=r.choice(["Caliza","Caliza","Muro","Arena","Basamento"])
    a.bloque(0,0,-3,w,d,h+3,material)
    a.bloque(0,0,h-.34,w+.18,d+.18,.23,"Arena")
    a.bloque(0,0,h,w+.24,d+.24,.19,"Alabastro")
    for s in (-1,1):
        a.bloque(0,s*(d/2-.16),h+.19,w,.32,.63,"Muro")
        a.bloque(s*(w/2-.16),0,h+.19,.32,d-.64,.63,"Muro")
        a.bloque(0,s*(d/2-.16),h+.82,w+.08,.42,.14,"Alabastro")
        a.bloque(s*(w/2-.16),0,h+.82,.42,d-.30,.14,"Alabastro")
        for k in range(3):
            x=w*.27*(k-1)
            y=d*.27*(k-1)
            if k!=1 or h>6.8:
                a.bloque(x,s*(d/2+.03),h-2.18,.61,.084,1.0,"Vano")
                a.bloque(x,s*(d/2+.10),h-2.21,.80,.32,.14,"Arena")
            if k!=1 or r.random()<.55:
                a.bloque(s*(w/2+.044),y,h-2.13,.119,.56,.89,"Vano")
                a.bloque(s*(w/2+.07),y,h-2.22,.29,.69,.15,"Alabastro")
    a.bloque(0,-d/2-.08,0,1.73,.24,2.52,"Vano")
    a.bloque(0,-d/2-.21,0,1.56,.10,2.34,"Cedro")
    if n%2:
        a.prisma([(.835*cos(i*pi/14),2.5+.835*sin(i*pi/14)) for i in range(15)],-d/2-.20,-d/2,"Vano")
        arco(a,0,-d/2-.24,2.47,.84,.25,.31,"Muro",11)
    else:
        a.bloque(0,-d/2-.21,2.48,2.51,.48,.34,"Alabastro")
    for s in (-1,1):
        a.bloque(s*.961,-d/2-.16,0,.25,.35,2.53,"Muro")
    if n%3==0:
        for s in (-1,1):
            a.bloque(2.1*s,-d/2-2.32,0,.15,.15,3.08,"Cedro")
        for i in range(13):
            a.bloque(-2.35+.39*i,-d/2-1.32,3,.38,2.75,.16,"Cedro" if i%2 else "Savia")
    if n%4==1:
        a.bloque(-w*.23,d*.16,h+.18,w*.45,d*.51,2.82,"Muro")
        a.bloque(-w*.23,d*.16,h+3,w*.46+.24,d*.51+.34,.17,"Alabastro")
        a.bloque(-w*.23,-d*.099,h+1.21,.66,.26,1.08,"Vano")
    if n%3==1:
        for i in range(5):
            a.torno(r.uniform(.46,1.72),r.uniform(.31,2.09),h+.19,[(0,.17),(.38,.28),(.59,.14),(.72,.17)],"Barro",9)
    return a.montar("Casa de azotea %02d"%n,c,linea=.024)

def barrio(c):
    r=Random(278)
    prototipos=[]
    def colocar(x,y,giro,s=1):
        if len(prototipos)<14:
            o=casa(c,r,len(prototipos))
            prototipos.append(o)
        else:
            o=repetir(r.choice(prototipos),c,"Casa", (x,y,0))
        o.location=(x,y,altura(x,y)-.08)
        o.scale=(s,s,s*r.uniform(.86,1.12))
        o.rotation_euler.z=giro
    for x,y,giro in [(46,-124,0),(63,-132,.1),(76,-125,pi/2),(98,-93,0),(101,-79,-pi/2),
                     (102,-62,-pi/2),(108,-71,0),(101,-111,pi),(30,-124,.05),(-41,-122,pi)]:
        colocar(x,y,giro)
    for x,y in [(77,-137),(54,-125),(95,-108),(64,-119),(99,-98),(111,-106),(99,-120),
                (49,-135),(90,-131),(104,-127),(78,-147),(-29,-137),(-24,-159),(22,-150)]:
        colocar(x,y,r.uniform(-.2,.20),.89)
    for i in range(-18,19):
        for j in range(-19,20):
            x=i*12.31+r.uniform(-1.22,1.22)
            y=j*12.16+r.uniform(-1.45,1.45)
            d=sqrt(x*x+y*y)
            if x<-113 and -71<y<54:
                continue
            if abs(x)<98 and abs(y)<121 or d>235:
                continue
            if abs(x)<21 and y<0 or 0<x<118 and -152<y<-53:
                continue
            if abs(y)<9 or abs(y-86)<8 or abs(y+87)<8 and x<-71:
                continue
            if d<155 and r.random()<.21 or d>=155 and r.random()<.49:
                continue
            colocar(x,y,r.randint(0,3)*pi/2+r.uniform(-.18,.18),r.uniform(.78,1.09))
    for i in range(8):
        for j in range(7):
            x=-121-i*13.1
            y=-65+j*14.26+i*4.1
            colocar(x,y,r.uniform(-.24,.24),r.uniform(.88,1.22))
    for _ in range(23):
        a=r.uniform(0,tau)
        d=r.uniform(270,423)
        for j in range(r.randint(4,12)):
            colocar(cos(a)*d+r.gauss(0,14),sin(a)*d+r.gauss(0,12),r.random()*pi,r.uniform(.64,.94))

def palma(c):
    r=Random(172)
    a=Obra()
    a.torno(0,0,0,[(-.49,.46),(.71,.34),(4.2,.235),(7.52,.29),(7.94,.48),(8.44,.33)],"Savia",10)
    for i in range(24):
        a.torno(0,0,.35+i*.30,[(0,.284),(.084,.318)],"Cedro",10)
    a.montar("Estípite",c)
    m=Malla()
    for i in range(28):
        t=i*2.4
        d=V((cos(t),sin(t),0))
        v=V((-sin(t),cos(t),0))
        n=V((0,0,1))
        largo=r.uniform(2.68,3.97)
        alto=r.uniform(1.64,3.22)
        caida=r.uniform(2.02,5.41)
        for j in range(24):
            u=j/23
            p=V((0,0,8.02))+d*largo*u+n*(alto*u*1.78-caida*u*u)
            an=.37*(.18+sin(u*pi)**.45)
            lados=[]
            for s in (-1,1):
                b=p+v*s*an-n*an*.46
                lados.append(m.punto(b,.41+u*.47))
                if j>0:
                    i0=m.punto(p,.72)
                    i1=m.punto(b,.48+u*.35)
                    i2=m.punto(b+v*s*an*.47+d*.39-n*r.uniform(.19,.46),.47)
                    i3=m.punto(p+d*.102,.53)
                    m.caras.append((i0,i1,i2,i3))
            if j:
                m.une(ant,lados,False)
            ant=lados
    m.crear("Pencas",c,M["Olivo"])

def jardines(c):
    r=Random(321)
    mt={"tronco":M["Savia"],"Olivo":M["Olivo"],"Mata":M["Olivo"]}
    arbol=olivar.olivo(mt,False)
    arbusto=olivar.lentisco(mt,58,0)
    palmera=coleccion("Palmera datilera")
    palma(palmera)
    cipres=coleccion("Ciprés")
    a=Obra()
    a.torno(0,0,-.52,[(0,.19),(3,.10)],"Savia",8)
    for i in range(14):
        a.torno(r.uniform(-.37,.37),r.uniform(-.37,.37),.56,[(0,.15),(2,.56),(4,.49),(r.uniform(5.6,8.36),.025)],"Ciprés",8)
    a.montar("Agujas",cipres)
    hojas=Malla()
    rb=Random(891)
    for i in range(480):
        z=rb.uniform(1.1,8.35)
        a0=rb.random()*tau
        d=V((cos(a0),sin(a0),0))
        t0=V((-sin(a0),cos(a0),0))
        ancho=(.87-.046*z)*min(1,(8.4-z)*.65,(z-.56)*1.14)
        p=d*(ancho*rb.uniform(.52,1.14))+V((0,0,z))
        val=.11+.34*(z/8.35)+rb.uniform(-.08,.09)
        for j in (-1,0,1):
            u=p+d*.25+V((0,0,rb.uniform(.38,.91)))+t0*j*.19
            i0=hojas.punto(p-t0*.13,val)
            i1=hojas.punto(p+t0*.13,val)
            i2=hojas.punto(u,val+.35)
            hojas.caras.append((i0,i1,i2))
    hojas.crear("Ramillas de ciprés",cipres,M["Ciprés"])
    barrios={}
    for o in bpy.data.collections["07  Ciudad"].objects:
        xx,yy,_=o.location
        barrios.setdefault((int(xx//15),int(yy//15)),[]).append((xx,yy))
    def poner(tipo,x,y,s):
        giro=r.uniform(0,tau)
        # Evitar troncos y matorrales que atraviesen las azoteas.
        for a0 in range(int(x//15)-1,int(x//15)+2):
            for b0 in range(int(y//15)-1,int(y//15)+2):
                if any(abs(x-x0)<5.8 and abs(y-y0)<5.8 for x0,y0 in barrios.get((a0,b0),[])):
                    return
        olivar.plantar(c,tipo,tipo.name,x,y,s,giro,altura(x,y)-.09)
    for x,y,s in [(57,-117,.93),(93,-84,.96),(27,-115,.82),(-52,-102,1.07),(97,-55,.92),(-89,58,.88),(97,36,.87)]:
        poner(palmera,x,y,s)
    for x,y,s in [(55,-97,.75),(77,-68,.92),(77,-56,.86),(78,26,.75),(78,45,.67),(-37,-99,.74),(-54,-98,.53)]:
        poner(arbol,x,y,s)
    for x,y in [(75,-65),(76,41),(-42,-122),(-46,-122),(77,-78),(-93,-101)]:
        poner(cipres,x,y,r.uniform(.66,1.2))
    for j in range(410):
        x,y=r.uniform(-138,138),r.uniform(-143,143)
        if abs(x)<76 and abs(y)<97 or (abs(x)<18 and y<0) or abs(y)<9:
            continue
        if (abs(abs(x)-87)<4 or abs(abs(y)-109)<5):
            continue
        poner(arbusto,x,y,r.uniform(.6,2.3))
        if j%6==0 and abs(x)>98:
            poner(r.choice((cipres,palmera,arbol)),x,y,r.uniform(.6,1.11))
    for x,y in [(45,-119),(69,-123),(80,-124),(48,-118),(62,-122),(44,-111),(95,-114),
                (90,-93),(115,-92),(86,-119),(91,-112),(-34,-120),(-22,-126),(41,-146)]:
        poner(arbol,x,y,r.uniform(.94,1.39))
        for i in range(5):
            poner(arbusto,x+r.uniform(-3,3),y+r.uniform(-3,3),r.uniform(1.05,2.19))
    for j in range(1100):
        a=r.random()*tau
        d=r.uniform(160,470)
        x=cos(a)*d
        y=sin(a)*d
        poner(cipres if j%5==0 else arbusto,x,y,r.uniform(.55,1.34) if j%5==0 else r.uniform(1.45,4.22))
    m=Malla()
    for j in range(240):
        x,y=r.choice((-1,1))*r.uniform(75,82),r.uniform(-91,90)
        if j%2:
            x,y=y*.79,r.choice((-1,1))*r.uniform(95,102)
        if abs(x)<18 or abs(y)<9:
            continue
        radio=r.uniform(.29,1.47)
        roca(m,r,(x,y,-.14),radio,radio*.89,radio*r.uniform(.51,.99),r.random()*tau)
    m.crear("Piedra suelta",c,M["Arena"])

def exterior(base):
    suelo(coleccion("06  Caminos y colinas",base))
    barrio(coleccion("07  Ciudad",base))
    jardines(coleccion("08  Olivos, cipreses y palmeras",base))

