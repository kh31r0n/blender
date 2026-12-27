"""Dibuja el bordado del velo y los relieves de oro. Python 3 con Pycairo y NumPy: python3 ornamentos.py [velo cenefa palmera querubin]

Cada lámina es un mapa de datos. En el velo: R hilo de oro, G tinta, B color de la tela (0 violeta, 0,5 azul, 1 carmesí).
En los relieves: R y G normal, B tinta, A altura. Los colores los pone el material con la gama del proyecto.
"""
from math import sin,cos,pi,tau,hypot,atan2,radians
from pathlib import Path
import sys
import cairo
import numpy as np
from PIL import Image

TEX=Path(__file__).resolve().parent/"texturas"

def suaviza(a,r):
    """Desenfoque de caja en tres pasadas."""
    r=max(1,int(r))
    for _ in range(3):
        for eje in (0,1):
            b=np.pad(a,[(r+1,r) if k==eje else (0,0) for k in (0,1)],mode="edge").cumsum(axis=eje)
            n=a.shape[eje]
            a=(np.take(b,np.arange(2*r+1,2*r+1+n),eje)-np.take(b,np.arange(0,n),eje))/(2*r+1)
    return a

def pieza(pts,n=14):
    """Curva cerrada o abierta por puntos: Catmull-Rom muestreada."""
    out=[]
    m=len(pts)
    for i in range(m-1):
        a,b,c,d=pts[max(i-1,0)],pts[i],pts[i+1],pts[min(i+2,m-1)]
        for k in range(n):
            t=k/n
            out.append(tuple(.5*(2*b[q]+(c[q]-a[q])*t+(2*a[q]-5*b[q]+4*c[q]-d[q])*t*t+(3*b[q]-a[q]-3*c[q]+d[q])*t**3) for q in (0,1)))
    return out+[pts[-1]]

class Lamina:
    def __init__(self,w,h,ppm):
        self.w,self.h,self.k=w,h,ppm
        self.W,self.H=round(w*ppm),round(h*ppm)
        self.c={n:np.zeros((self.H,self.W),np.float32) for n in ("oro","tinta","zona","alto")}
        self.m=[(1,0,0,1,0,0)]
    # Transformación actual: escala con signo (para reflejar) y traslado.
    def en(self,x,y,s=1,espejo=False,giro=0):
        self.m.append((s*(-1 if espejo else 1),x,s,y,giro,0))
        return self
    def fuera(self):
        self.m.pop()
    def p(self,q):
        x,y=q
        if len(self.m)>1:
            sx,dx,sy,dy,g,_=self.m[-1]
            x,y=x*cos(g)-y*sin(g),x*sin(g)+y*cos(g)
            x,y=x*sx+dx,y*sy+dy
        return x*self.k,self.H-y*self.k
    def esc(self):
        return abs(self.m[-1][2]) if len(self.m)>1 else 1
    def mascara(self,pts,relleno=True,ancho=0,cierra=True):
        q=[self.p(a) for a in pts]
        g=ancho*self.k*self.esc()
        x0=max(0,int(min(a for a,_ in q)-g-3)); x1=min(self.W,int(max(a for a,_ in q)+g+4))
        y0=max(0,int(min(b for _,b in q)-g-3)); y1=min(self.H,int(max(b for _,b in q)+g+4))
        if x1<=x0 or y1<=y0:
            return None
        s=cairo.ImageSurface(cairo.FORMAT_A8,x1-x0,y1-y0)
        c=cairo.Context(s)
        c.set_line_join(cairo.LINE_JOIN_ROUND); c.set_line_cap(cairo.LINE_CAP_ROUND)
        c.translate(-x0,-y0)
        c.move_to(*q[0])
        for a in q[1:]:
            c.line_to(*a)
        if cierra:
            c.close_path()
        c.set_source_rgba(1,1,1,1)
        if relleno:
            c.fill()
        else:
            c.set_line_width(g); c.stroke()
        s.flush()
        a=np.frombuffer(s.get_data(),np.uint8).reshape(y1-y0,s.get_stride())[:,:x1-x0].astype(np.float32)/255
        return (slice(y0,y1),slice(x0,x1)),a
    def forma(self,pts,oro=1.,zona=None,tinta=.014,borde=0,sube=.03,bomba=.05):
        """Relleno opaco con contorno. borde: cordón de oro alrededor. sube y bomba: relieve en metros."""
        r=self.mascara(pts)
        if not r:
            return
        z,a=r
        self.c["oro"][z]=self.c["oro"][z]*(1-a)+oro*a
        self.c["tinta"][z]*=1-a
        if zona is not None:
            self.c["zona"][z]=self.c["zona"][z]*(1-a)+zona*a
        if sube:
            e=self.esc()
            bola=suaviza(np.pad(a,24),bomba*self.k*e*.5)[24:-24,24:-24]
            nivel=float(np.max(self.c["alto"][z]*(a>.5))) if (a>.5).any() else 0
            h=nivel*.55+sube*e*(.35+1.3*np.clip(bola-.35,0,1))
            self.c["alto"][z]=self.c["alto"][z]*(1-a)+h*a
        if borde:
            self.trazo(pts,borde,cierra=True,tinta=tinta*.8)
        elif tinta:
            self.linea(pts,tinta,True)
    def linea(self,pts,ancho=.012,cierra=False,f=1.):
        r=self.mascara(pts,False,ancho,cierra)
        if r:
            z,a=r
            self.c["tinta"][z]=np.maximum(self.c["tinta"][z],a*f)
            self.c["alto"][z]*=1-.22*a*f
    def trazo(self,pts,ancho=.03,cierra=False,oro=1.,tinta=.01,sube=.018):
        """Cordón de oro con contorno de tinta."""
        if tinta:
            self.linea(pts,ancho+2*tinta,cierra)
        r=self.mascara(pts,False,ancho,cierra)
        if r:
            z,a=r
            self.c["oro"][z]=self.c["oro"][z]*(1-a)+oro*a
            self.c["tinta"][z]*=1-a
            if sube:
                bola=suaviza(np.pad(a,16),max(1,ancho*self.k*self.esc()*.3))[16:-16,16:-16]
                self.c["alto"][z]=np.maximum(self.c["alto"][z],self.c["alto"][z]*(1-a)+(self.c["alto"][z]*.7+sube*self.esc()*bola)*a)
    def franja(self,x0,y0,x1,y1,**k):
        self.forma([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],**k)

def pluma(L,x,y,ang,largo,ancho,oro=1.,zona=None,borde=0,nervio=True,curva=.0,tinta=.012):
    """Pluma desde su raíz: punta redonda, raquis y barbas."""
    u,v=(cos(ang),sin(ang)),(-sin(ang),cos(ang))
    def q(t,s):
        d=curva*largo*t*t
        return x+u[0]*largo*t+v[0]*(s*ancho+d),y+u[1]*largo*t+v[1]*(s*ancho+d)
    lado=[(0,.10),(.18,.34),(.45,.47),(.72,.50),(.90,.36),(.975,.17),(1,0)]
    pts=pieza([q(t,s) for t,s in lado],6)+pieza([q(t,-s) for t,s in lado[::-1]],6)
    L.forma(pts,oro,zona,tinta,borde,sube=.022,bomba=ancho*.45)
    if nervio:
        L.linea([q(t,0) for t in (.05,.3,.6,.9)],.010)
        if largo>.8:
            for t in (.38,.52,.66,.79):
                for s in (-1,1):
                    L.linea([q(t,0),q(t+.075,s*.33)],.007,f=.75)

def curva_en(pts,t):
    c=pieza(pts,20)
    i=min(len(c)-2,int(t*(len(c)-1)))
    f=t*(len(c)-1)-i
    a,b=c[i],c[i+1]
    return a[0]+(b[0]-a[0])*f,a[1]+(b[1]-a[1])*f

def ala(L,hueso,angs,largos,n=11,ancho=.21):
    """Tres órdenes de plumas sobre el hueso del ala, de la punta al cuerpo."""
    def tramo(k,na,f,w,**kw):
        for i in range(na):
            t=1-i/(na-1)
            t=.05+.95*t
            x,y=curva_en(hueso,t)
            a=radians(angs[0]+(angs[1]-angs[0])*t**1.15)
            la=(largos[0]+(largos[1]-largos[0])*t**.8)*f
            pluma(L,x,y,a,la,w,**kw)
    tramo(0,n,1,ancho,oro=1.,curva=-.05)
    tramo(1,n,.60,ancho*.92,oro=0.,zona=.5,borde=.018,nervio=False,curva=-.03)
    tramo(2,n+1,.33,ancho*.84,oro=.82,nervio=False)
    tramo(3,n+3,.16,ancho*.70,oro=1.,nervio=False)
    c=[curva_en(hueso,k/40) for k in range(41)]
    L.trazo(c,.105,tinta=.014,sube=.05)
    for k in range(1,40,3):
        x,y=c[k]
        circulo(L,x,y,.022,oro=0.,zona=1.,tinta=.006,sube=0)

def circulo(L,x,y,r,n=20,**k):
    k.setdefault("bomba",r)
    L.forma([(x+r*cos(i*tau/n),y+r*sin(i*tau/n)) for i in range(n)],**k)

def roseta(L,x,y,r,n=8,oro=1.,centro=1.,giro=0,zona=None):
    for i in range(n):
        a=giro+i*tau/n
        pluma(L,x+cos(a)*r*.16,y+sin(a)*r*.16,a,r*.86,r*5.2/n*.86,oro=oro,zona=zona,nervio=r>.16,tinta=.010)
    circulo(L,x,y,r*.24,oro=0. if centro!=1 else .8,zona=centro,tinta=.012)
    circulo(L,x,y,r*.10,oro=1.,tinta=.006)

def querubin(L):
    """Figura alada de perfil, en adoración. Mira hacia -x. Los pies están en el origen y mide 3,3 m."""
    ala(L,[(.10,2.38),(.44,3.02),(.74,3.82),(.86,4.70)],(-34,80),(.98,1.30),13,.23)
    ala(L,[(.14,2.34),(.56,2.34),(1.00,1.98),(1.28,1.36)],(-92,-72),(1.42,1.22),10,.22)
    # Brazo del fondo
    L.forma(pieza([(-.06,2.42),(-.38,2.20),(-.66,2.34),(-.90,2.62),(-.80,2.72),(-.60,2.52),(-.40,2.46),(-.10,2.60)],8),0.,1.,borde=.02)
    L.forma(pieza([(-.82,2.60),(-.94,2.76),(-1.02,2.95),(-.97,2.98),(-.90,2.88),(-.86,2.96),(-.82,2.94),(-.79,2.78),(-.74,2.70)],6),.96,tinta=.011,bomba=.04)
    # Túnica
    for x in (-.30,.02):
        L.forma(pieza([(x-.24,.0),(x-.20,.10),(x+.02,.14),(x+.12,.08),(x+.12,.0),(x-.24,.0)],6),.8,tinta=.012)
    tunica=pieza([(-.20,2.62),(-.27,2.30),(-.22,1.86),(-.30,1.30),(-.42,.62),(-.50,.13),(-.20,.07),(.10,.13),(.38,.07),(.66,.15),(.54,.66),(.42,1.28),(.30,1.86),(.33,2.32),(.24,2.66),(.02,2.72),(-.20,2.62)],8)
    L.forma(tunica,0.,1.,borde=.024,sube=.06,bomba=.16)
    for a,b,c in ((-.14,-.24,-.34),(-.06,-.10,-.15),(.02,.05,.06),(.10,.18,.26),(.18,.30,.46)):
        L.linea(pieza([(a,1.78),(b,1.1),(c,.42)],8),.014)
        L.trazo(pieza([(a+.035,1.62),(b+.045,1.0),(c+.05,.50)],8),.012,oro=.8,tinta=0,sube=0)
    dobl=[(-.475,.34),(-.18,.27),(.11,.33),(.37,.27),(.625,.35)]
    L.trazo(pieza(dobl,8),.05,tinta=.010)
    for k in range(11):
        x,y=curva_en(dobl,(k+.5)/11)
        circulo(L,x,y-.115,.032,oro=1.,tinta=.007)
    # Peto y ceñidor
    L.forma(pieza([(-.24,2.30),(-.10,2.14),(.12,2.12),(.31,2.28),(.24,2.60),(.02,2.68),(-.18,2.58),(-.24,2.30)],8),0.,.5,borde=.020)
    for k in range(3):
        for j in range(4):
            x,y=-.12+.105*j+.02*k,2.26+.115*k
            L.forma([(x-.036,y),(x,y-.042),(x+.036,y),(x,y+.042)],1.,tinta=.006,bomba=.02)
    L.trazo(pieza([(-.245,1.90),(.03,1.84),(.32,1.92)],8),.115,tinta=.012,sube=.05)
    for k in range(5):
        circulo(L,-.17+.10*k,1.875+.004*(k-2)**2,.026,oro=0.,zona=1.,tinta=.006,sube=0)
    L.forma(pieza([(-.02,1.82),(-.10,1.30),(-.07,.98),(.05,.96),(.10,1.32),(.10,1.82)],8),.9,tinta=.012)
    for k in range(4):
        L.linea([(-.075,1.05+.17*k),(.075,1.06+.17*k)],.010)
    # Cuello, cabeza y pelo
    L.forma(pieza([(-.10,2.56),(-.085,2.84),(.10,2.88),(.13,2.62),(.02,2.56),(-.10,2.56)],6),.96,tinta=.011,bomba=.07)
    L.trazo(pieza([(-.15,2.60),(.02,2.54),(.18,2.62)],8),.042,tinta=.009)
    cara=pieza([(-.10,3.27),(-.205,3.18),(-.228,3.10),(-.300,2.995),(-.246,2.965),(-.262,2.925),(-.244,2.895),(-.250,2.86),(-.222,2.800),(-.10,2.768),(.04,2.86),(.08,3.05),(.02,3.24),(-.10,3.27)],8)
    L.forma(cara,1.,tinta=.013,bomba=.10,sube=.05)
    L.linea(pieza([(-.215,3.075),(-.165,3.095),(-.115,3.07),(-.165,3.052),(-.215,3.072)],6),.010)
    circulo(L,-.170,3.073,.014,oro=.1,tinta=.006,sube=0)
    L.linea(pieza([(-.226,3.128),(-.165,3.152),(-.095,3.125)],6),.013)
    L.linea([(-.255,2.927),(-.20,2.922)],.009)
    pelo=pieza([(-.215,3.21),(-.15,3.33),(.02,3.385),(.19,3.30),(.25,3.10),(.27,2.86),(.36,2.66),(.33,2.46),(.20,2.50),(.12,2.66),(.07,2.82),(.045,2.98),(-.02,3.12),(-.12,3.19),(-.215,3.21)],8)
    L.forma(pelo,0.,.5,borde=.018,sube=.05,bomba=.08)
    for a in (0,.05,.10):
        L.trazo(pieza([(-.08+a*.4,3.27-a*.5),(.09+a*.5,3.17-a*.3),(.13+a*.7,2.92),(.20+a*.8,2.68),(.23+a*.8,2.54)],8),.012,oro=.9,tinta=0,sube=0)
    L.trazo(pieza([(-.225,3.205),(-.06,3.235),(.10,3.19),(.225,3.09)],8),.042,tinta=.009)
    circulo(L,-.09,3.232,.030,oro=0.,zona=1.,tinta=.007)
    # Brazo delantero
    L.forma(pieza([(.10,2.56),(-.02,2.20),(-.32,1.92),(-.62,2.08),(-.92,2.36),(-.86,2.54),(-.58,2.34),(-.36,2.24),(-.20,2.42),(-.12,2.62)],8),0.,1.,borde=.022,sube=.055,bomba=.08)
    L.linea(pieza([(-.10,2.40),(-.26,2.16),(-.44,2.12)],6),.012)
    L.trazo(pieza([(-.945,2.35),(-.90,2.46),(-.84,2.55)],6),.050,tinta=.009)
    L.forma(pieza([(-.89,2.42),(-1.02,2.52),(-1.13,2.70),(-1.15,2.82),(-1.09,2.80),(-1.05,2.72),(-1.03,2.83),(-.98,2.80),(-.96,2.68),(-.88,2.56),(-.89,2.42)],6),1.,tinta=.012,bomba=.04)

def palmera(L,alto=4.1,r=1.2,mitad=0,w=.12):
    """Palmera datilera con pencas, dátiles y estípite escamado, sobre x=0."""
    lados=[mitad] if mitad else [-1,1]
    for k,(a,l) in enumerate([(-58,.86),(-34,.98),(-10,1.05),(14,1.06),(38,1.04),(62,1.0),(84,.98)]):
        for s in lados:
            x0,y0=s*.05,alto
            a0=radians(a if s>0 else 180-a)
            eje=[]
            for q in range(9):
                u=q/8
                eje.append((x0+(cos(a0)*u+.16*s*sin(radians(max(a,0)))*u*u)*r*l,y0+(sin(a0)*u-(.10+.34*abs(cos(a0)))*u*u)*r*l))
            m=19
            for q in range(1,m+1):
                u=q/m
                x,y=curva_en(eje,u)
                xx,yy=curva_en(eje,max(0,u-.05))
                d=atan2(y-yy,x-xx)
                la=r*.33*(sin(pi*min(1,u*.80+.14))**.8)
                for h in (1,-1):
                    pluma(L,x,y,d+h*(.80-.45*u),la,.058*r,oro=1. if h>0 else .80,nervio=False,tinta=.007)
            L.trazo(pieza(eje[:-1],5),.026*r,tinta=.008,sube=.03)
    for s in lados:
        for q in range(9):
            x=s*(.17+.055*(q%3)+.03*(q//3))*r
            y=alto-(.18+.085*(q//3)+.03*(q%3))*r
            circulo(L,x,y,.047*r,oro=0.,zona=1.,tinta=.009,borde=.010)
    n=int((alto-.10)/.155)
    for q in range(n):
        z=.08+q*(alto-.10)/n
        for s in lados:
            u=w*(1.25-.4*q/n)
            L.forma(pieza([(0,z-.02),(s*u,z+.05),(s*u*1.12,z+.17),(s*u*.45,z+.15),(0,z+.19)],5)+[(0,z-.02)],.86 if q%2 else 1.,tinta=.011,bomba=.05)

def azucena(L,x,y,s,alto=1.6,inclina=.25):
    """Tallo con hojas y una flor abierta. s indica hacia dónde se inclina."""
    c=[(x,y),(x+s*inclina*.15,y+alto*.4),(x+s*inclina*.55,y+alto*.75),(x+s*inclina,y+alto)]
    L.trazo(pieza(c,8),.036,tinta=.010)
    for t,k,l in ((.16,1,.52),(.30,-1,.48),(.48,1,.40)):
        px,py=curva_en(c,t)
        pluma(L,px,py,radians(90-k*s*46),l*alto/1.6,.15,oro=.86,curva=.12*k*s)
    fx,fy=c[-1]
    for a,l in ((-78,.30),(78,.30),(-48,.40),(48,.40),(-20,.44),(20,.44),(0,.46)):
        pluma(L,fx,fy-.03,radians(90+a),l*alto/1.6,.17*alto/1.6,oro=1.,tinta=.011)
    circulo(L,fx,fy+.02,.065*alto/1.6,oro=.8,tinta=.011)

def loto(L,x,y,s=1.,oro=1.,zona=None):
    for a,l in ((-64,.30),(64,.30),(-36,.38),(36,.38),(0,.42)):
        pluma(L,x,y,radians(90+a),l*s,.155*s,oro=oro,zona=zona,nervio=False,tinta=.010,borde=0 if oro else .012)
    L.forma(pieza([(x-.10*s,y+.03*s),(x,y-.06*s),(x+.10*s,y+.03*s),(x,y+.09*s),(x-.10*s,y+.03*s)],5),.8,tinta=.010)

def granada(L,x,y,s=1.):
    for a in (-24,0,24):
        pluma(L,x,y+.13*s,radians(90+a),.13*s,.07*s,oro=1.,nervio=False,tinta=.008)
    circulo(L,x,y,.145*s,26,oro=0.,zona=1.,borde=.018,tinta=.012)
    for i in range(3):
        circulo(L,x-.05*s+.05*s*i,y-.01+.03*s*(i%2),.017*s,12,oro=1.,tinta=.005)

def velo():
    """Media anchura del velo (5 m, con la costura en x=0) y un registro de 7,1875 m que se repite en altura."""
    A=7.1875
    L=Lamina(5,A,390)
    c=L.c
    # Orla exterior: carmesí con rombos, azul con palmetas.
    L.franja(4.12,-.2,4.62,A+.2,oro=0.,zona=.5,tinta=0,sube=0)
    L.franja(4.68,-.2,5.1,A+.2,oro=0.,zona=1.,tinta=0,sube=0)
    for x,w in ((4.12,.035),(4.19,.014),(4.65,.045),(4.97,.05)):
        L.trazo([(x,-.2),(x,A+.2)],w,tinta=.010)
    n=10
    for i in range(n):
        z=(i+.5)*A/n
        loto(L,4.41,z-.14,.74)
        L.trazo([(4.41,z-.36),(4.41,z-.18)],.022,tinta=.008)
        for d in (-1,1):
            L.trazo(pieza([(4.41,z-.33),(4.41+.10*d,z-.27),(4.41+.145*d,z-.12),(4.41+.10*d,z-.05)],6),.018,tinta=.007)
    for i in range(20):
        z=(i+.5)*A/20
        L.forma([(4.70,z),(4.81,z-.145),(4.92,z),(4.81,z+.145)],0.,.5,borde=.018,tinta=.010)
        circulo(L,4.81,z,.034,oro=1.,tinta=.007)
    # Suelo de cada registro
    L.franja(-.1,.0,4.09,.40,oro=0.,zona=.5,tinta=0,sube=0)
    for z,w in ((.03,.045),(.10,.014),(.34,.014),(.41,.045)):
        L.trazo([(-.1,z),(4.09,z)],w,tinta=.010)
    for i in range(12):
        x=.17+i*.34
        if i%2:
            roseta(L,x,.22,.095,6,zona=None)
        else:
            L.forma([(x-.10,.22),(x,.135),(x+.10,.22),(x,.305)],0.,1.,borde=.014,tinta=.008)
    # Palmera de la costura y querubín
    L.en(0,.43); palmera(L,3.95,1.18,1,.13); L.fuera()
    L.en(2.22,.44,1.0); querubin(L); L.fuera()
    # Cielo del registro: rosetas grandes y estrellas de ocho puntas
    roseta(L,1.36,5.98,.38,8,centro=1.)
    roseta(L,2.02,4.62,.17,8,centro=1.)
    for x,z,r in ((.42,6.72,.12),(.52,5.72,.10),(2.30,6.74,.12),(2.18,5.60,.10),(1.28,6.78,.08),(3.10,6.60,.10),(3.82,6.86,.10),(3.84,5.98,.09),(.98,2.05,.06),(3.86,3.1,.08),(3.84,.86,.08),(1.62,3.98,.07),(.55,1.55,.08),(.92,.92,.06),(1.72,5.24,.06),(.98,5.32,.06),(2.62,6.20,.06),(3.90,5.2,.06)):
        estrella=[(x+r*(1 if k%2==0 else .42)*cos(k*pi/8),z+r*(1 if k%2==0 else .42)*sin(k*pi/8)) for k in range(16)]
        L.forma(estrella,1.,tinta=.009,bomba=.04)
    guarda(L,"velo.png")

def cenefa():
    """Remate inferior del velo: 5 x 1,25 m."""
    L=Lamina(5,1.25,390)
    L.franja(-.1,-.1,5.1,1.3,oro=0.,zona=1.,tinta=0,sube=0)
    L.franja(-.1,.98,5.1,1.3,oro=0.,zona=.5,tinta=0,sube=0)
    L.franja(-.1,-.1,5.1,.24,oro=0.,zona=.5,tinta=0,sube=0)
    for z,w in ((.04,.05),(.24,.045),(.31,.014),(.92,.014),(.98,.045),(1.21,.05)):
        L.trazo([(-.1,z),(5.1,z)],w,tinta=.010)
    n=8
    for i in range(n+1):
        x=i*5/n
        L.trazo(pieza([(x-5/n/2,.40),(x-.20,.50),(x,.42),(x+.20,.50),(x+5/n/2,.40)],8),.024,tinta=.009)
    for i in range(n):
        x=(i+.5)*5/n
        granada(L,x,.60,1.25)
    for i in range(n+1):
        loto(L,i*5/n,.46,.66)
    for i in range(20):
        x=(i+.5)*.25
        L.forma([(x-.085,.14),(x,.075),(x+.085,.14),(x,.205)],1.,tinta=.009,bomba=.03)
        circulo(L,x,1.095,.045,oro=1.,tinta=.009)
    guarda(L,"velo_cenefa.png")

def guarda(L,n):
    a=np.stack([L.c["oro"],L.c["tinta"],L.c["zona"]],-1)
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),"RGB").save(TEX/n,optimize=True)
    print(n,a.shape,(TEX/n).stat().st_size//1024,"KB")

def guarda_relieve(L,n,fuerza=1.):
    h=suaviza(L.c["alto"],1)
    gy,gx=np.gradient(h*L.k*fuerza)
    d=np.sqrt(gx*gx+gy*gy+1)
    a=np.stack([-gx/d*.5+.5,gy/d*.5+.5,np.clip(L.c["tinta"],0,1),np.clip(h/.16,0,1)],-1)
    Image.fromarray((np.clip(a,0,1)*255+.5).astype(np.uint8),"RGBA").save(TEX/n,optimize=True)
    print(n,a.shape,"altura máx %.3f"%h.max(),(TEX/n).stat().st_size//1024,"KB")

def panel(dibuja,n):
    """Paño de 3,31 x 5,32 m. Las molduras son de malla. Aquí solo va la talla."""
    L=Lamina(3.31,5.32,380)
    L.en(1.655,.30)
    dibuja(L)
    L.fuera()
    guarda_relieve(L,n)

def talla_palmera(L):
    # Suelo de roleos, palmera al centro y dos azucenas por lado.
    for s in (-1,1):
        azucena(L,s*.46,.12,s,2.05,.42)
        azucena(L,s*.66,.12,s,1.15,.46)
    L.trazo(pieza([(-1.28,.10),(-.7,.17),(0,.10),(.7,.17),(1.28,.10)],8),.06,tinta=.012)
    palmera(L,3.55,1.12,0,.17)
    for s in (-1,1):
        roseta(L,s*1.05,4.30,.19,8)
        roseta(L,s*1.16,2.62,.12,6)

def talla_querubin(L):
    m=L.m[-1]
    L.trazo(pieza([(-1.28,.10),(-.7,.15),(0,.10),(.7,.15),(1.28,.10)],8),.06,tinta=.012)
    L.fuera()
    L.en(1.655-.20,.42,.80); querubin(L); L.fuera()
    L.m.append(m)
    azucena(L,-1.02,.12,-1,1.25,.08)
    azucena(L,1.16,.12,1,.95,.04)
    roseta(L,-.72,3.85,.24,8)
    roseta(L,-1.10,4.32,.11,6)
    roseta(L,-.10,4.30,.11,6)
    
if __name__=="__main__":
    TEX.mkdir(exist_ok=True)
    pide=sys.argv[1:] or ["velo","cenefa","palmera","querubin"]
    if "velo" in pide: velo()
    if "cenefa" in pide: cenefa()
    if "palmera" in pide: panel(talla_palmera,"relieve_palmera.png")
    if "querubin" in pide: panel(talla_querubin,"relieve_querubin.png")
