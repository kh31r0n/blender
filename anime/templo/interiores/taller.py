"""Trazado local de los interiores. Eje +Y desde la puerta al fondo."""
from math import pi,tau,sin,cos,sqrt
from random import Random
import bpy
from mathutils import Vector as V,Matrix
from canteria import Obra,coleccion,objeto,arco,boveda,escalera,repetir
from pintura import t
from pigmentos import M
import tema_anime as T

class Pieza(Obra):
    def tubo(self,puntos,r,m="Latón",n=12):
        v=[]
        f=[]
        e=None
        puntos=list(map(V,puntos))
        for i,p in enumerate(puntos):
            d=(puntos[min(i+1,len(puntos)-1)]-puntos[max(0,i-1)]).normalized()
            if not i:
                e=d.orthogonal()
            e=(e-d.dot(e)*d).normalized()
            b=d.cross(e)
            for j in range(n):
                a=tau*j/n
                v.append(p+r*(cos(a)*e+sin(a)*b))
                if i:
                    k=(i-1)*n+j
                    h=(i-1)*n+(j+1)%n
                    f.append((k,h,h+n,k+n))
        f.extend([tuple(reversed(range(n))),tuple(range(len(v)-n,len(v)))])
        self.caras(v,f,m)
    def palo(self,p,q,r,m="Latón",n=12):
        self.tubo([p,q],r,m,n)
    def bola(self,x,y,z,r,m="Oro fino",n=12):
        self.torno(x,y,z,[(sin(i*pi/14)*r,max(.02,cos(i*pi/14))*r) for i in range(-7,8)],m,n)
    def sector(self,x,y,z,r,w,h,u,v,m,n=18):
        for i in range(n):
            p=u+(v-u)*i/n
            q=u+(v-u)*(i+1)/n
            self.prisma([(x+rr*cos(a),y+rr*sin(a)) for rr,a in [(r,p),(r+w,p),(r+w,q),(r,q)]],z,z+h,m,"z")
    def llama(self,x,y,z,h,anch=.19,dir=1):
        """Lengua de fuego en gota, con la punta en S. La altura va al atributo «tono» para el color."""
        n=16
        k=h*anch*1.22
        filas=[.0,.05,.13,.23,.34,.46,.58,.70,.80,.89,.96,1.]
        v=[]
        tono=[]
        for u in filas:
            w=k*max(.012,(sin(pi*min(1,.16+u*.84)**.80))**.85*(1-.55*u))
            dx=dir*k*(1.05*u*u*sin(u*4.6+.5)+.16*sin(u*9))
            dy=k*.30*u*sin(u*5+dir)
            v.extend((x+dx+w*cos(i*tau/n),y+dy+w*sin(i*tau/n),z+h*u) for i in range(n))
            tono.extend([u]*n)
        caras=[(j*n+i,j*n+(i+1)%n,(j+1)*n+(i+1)%n,(j+1)*n+i) for j in range(len(filas)-1) for i in range(n)]
        self.caras(v,caras+[tuple(reversed(range(n)))],"Fuego",tono=tono)
    def sumar(self,b,p=(0,0,0),giro=0,tam=1):
        mat=Matrix.Rotation(giro,3,"Z")
        v=len(self.v)
        self.uv.update((len(self.f)+k,q) for k,q in b.uv.items())
        self.tono.update((v+k,q) for k,q in b.tono.items())
        self.v.extend([V(p)+mat@(V(x)*tam) for x in b.v])
        self.f.extend([tuple(j+v for j in cara) for cara in b.f])
        slots=[self.claves.setdefault(k,len(self.claves)) for k in b.claves]
        self.ind.extend(slots[i] for i in b.ind)

class Sala:
    def __init__(self,base,n,p=(0,0,0),giro=0):
        self.p=V(p)
        self.ang=giro
        self.rot=Matrix.Rotation(giro,3,"Z")
        self.col=coleccion(n,base)
        self.luces=coleccion(n[:2]+" · Luces",self.col)
        self.tomas=[]
    def loc(self,p):
        return self.p+self.rot@V(p)
    def poner(self,a,n,p=(0,0,0),giro=0,l=.006):
        return a.montar(n,self.col,self.loc(p),self.ang+giro,l)
    def luz(self,p,w,r=.6,c="Teja miel",nombre="Resplandor",sombra=True,alc=10):
        d=bpy.data.lights.new(nombre,"POINT")
        d.color=t(c)[:3]
        d.energy=w
        d.shadow_soft_size=r
        d.use_shadow=sombra
        d.shadow_maximum_resolution=.023
        d.use_custom_distance=True
        d.cutoff_distance=alc
        return objeto(nombre,d,self.luces,self.loc(p))
    def camara(self,n,p,fin,mm,suelo,shift=0):
        self.tomas.append((n,self.loc(p),self.loc(fin),mm,self.loc(suelo),shift))
    def lampara(self,x,y,z,techo,w=185,s=1):
        a=Pieza()
        a.torno(0,0,0,[(-.23,.03),(-.12,.08),(-.07,.23),(.026,.31),(.071,.33),(.092,.31)],"Latón",24)
        for h,r in [(.064,.342),(-.046,.255),(-.111,.12)]:
            a.torno(0,0,h,[(0,r),(.028,r)],"Oro fino",24)
        a.torno(0,0,.082,[(0,.286),(.057,.218),(.081,.13)],"Interior del fuego")
        for j in range(3):
            u=tau*j/3
            a.palo((.28*cos(u),.28*sin(u),.04),(0,0,.95),.014,"Hierro")
            a.llama(.116*cos(u),.116*sin(u),.136,.215)
        a.palo((0,0,.93),(0,0,(techo-z)/s),.018,"Hierro")
        for h in (.93,1.04,(techo-z)/s-.076):
            a.bola(0,0,h,.061,"Latón")
        o=self.poner(a,"Lámpara de aceite",(x,y,z),l=.004)
        o.scale=(s,)*3
        self.luz((x,y,z-.235*s),w,.46,"Teja miel","Luz de aceite",False,7)
    def humo(self,x,y,z,s=1):
        a=Pieza()
        for j in range(3):
            for i in range(60):
                u=i/60
                h=u*4
                r=(.029+.19*u)*(1+.32*cos(h*5+j))
                v=[]
                for k in range(12):
                    ang=tau*k/12
                    v.append((r*cos(ang)+(.051+.22*u)*sin(h*3+j*.73),r*sin(ang)+.08*cos(h*4+j),h))
                if i:
                    a.caras(prev+v,[(k,(k+1)%12,12+(k+1)%12,k+12) for k in range(12)],"Humo blanco")
                prev=v
        o=self.poner(a,"Volutas de incienso",(x,y,z),l=0)
        o.scale=(s,)*3
        o.visible_shadow=False
    def rayo(self,p,dir,w,alto):
        a=Pieza()
        n=28
        vs=[(cos(tau*i/n)*w*.66,sin(tau*i/n)*alto*.56,z) for z in (0,1.47) for i in range(n)]
        a.caras(vs,[(i,(i+1)%n,(i+1)%n+n,i+n) for i in range(n)],"Rayo")
        o=self.poner(a,"Haz de luz",p,l=0)
        o.data.shade_smooth()
        o.rotation_euler=(self.rot@V(dir)).to_track_quat('Z','Y').to_euler()
        o.scale.z=V(dir).length/1.47
        o.visible_shadow=False

def pilar(a,x,y,z,h,r):
    a.bloque(x,y,z,2.91*r,2.91*r,r*.46,"Sillar")
    a.torno(x,y,z,[(.44*r,1.39*r),(.69*r,1.39*r),(.77*r,1.18*r),(.92*r,1.27*r),(1.07*r,1.02*r),(1.29*r,r),(h-1.94*r,r*.86)],"Marfil",24)
    a.torno(x,y,z,[(h-2*r,.9*r),(h-1.81*r,r),(h-1.56*r,r*.91),(h-.82*r,r*1.21),(h-.68*r,r*1.35),(h-.45*r,r*1.35)],"Sillar",24)
    a.torno(x,y,z+h-1.72*r,[(0,r*.98),(.16*r,.96*r)],"Canto")
    for i in range(12):
        u=tau*i/12
        a.torno(x+r*cos(u),y+r*sin(u),z+h-r*1.57,[(0,.096*r),(.58*r,.22*r),(.76*r,.17*r)],"Marfil",7)
    a.bloque(x,y,z+h-.49*r,2.93*r,2.93*r,.5*r,"Marfil")

def mesa(a,x,y,z,w,d,h,m="Roble"):
    for i in (-1,1):
        for j in (-1,1):
            a.bloque(x+i*(w/2-.114),y+j*(d/2-.10),z,.114,.114,h-.042,m)
        a.bloque(x+i*(w/2-.114),y,z+.18,.076,d-.11,.092,m)
        a.bloque(x,y+i*(d/2-.09),z+h-.204,w-.15,.074,.145,"Nogal")
    for j in range(4):
        a.bloque(x,y+(j-1.5)*d/4,z+h-.08,w,d/4-.005,.08,m)

def cofre(a,x,y,z,w=1,d=.59,h=.61):
    a.bloque(x,y,z,w,d,h,"Roble")
    for zz in [z+.057,z+h-.16,z+h-.055]:
        a.bloque(x,y,zz,w+.041,d+.028,.065,"Nogal")
    for i in (-1,1):
        a.bloque(x+i*w*.37,y,z+.018,.048,d+.058,h+.009,"Hierro")
    a.bloque(x,y-d/2-.03,z+h-.246,.143,.053,.168,"Latón")
    a.bola(x,y-d/2-.077,z+h-.14,.031,"Oro fino")

def jarra(a,x,y,z,h,m="Greda"):
    a.torno(x,y,z,[(u*h,v*h) for u,v in [(0,.19),(.05,.22),(.29,.29),(.59,.33),(.72,.3),(.85,.15),(.94,.15),(.96,.19),(1,.19),(1,.139),(.90,.128),(.79,.13)]],m,18)
    for u,v in [(.675,.321),(.73,.29),(.924,.154)]:
        a.torno(x,y,z+u*h,[(0,v*h),(.028*h,v*h)],"Canto" if m=="Greda" else "Latón")
    for i in (-1,1):
        a.tubo([(x+i*b*h,y,z+c*h) for b,c in [(.14,.88),(.29,.91),(.36,.83),(.316,.646)]],.032*h,m)

def estante(a,x,y,z,w,d,h,filas):
    a.bloque(x,y+d*.45,z,w,.074,h,"Nogal")
    for i in (-1,1):
        a.bloque(x+i*(w/2-.05),y,z,.114,d,h,"Roble")
    for j in range(filas+1):
        a.bloque(x,y,z+.12+(h-.12)*j/filas,w+.08,d+.045,.079,"Roble")
    a.bloque(x,y,z,w,d,.136,"Nogal")

def atril(a,x,y,z):
    a.bloque(x,y,z,.58,.43,.059,"Nogal")
    a.torno(x,y,z,[(.04,.18),(.12,.175),(.21,.057),(1.07,.057),(1.18,.177)],"Roble")
    a.prisma([(y-.25,z+.99),(y+.24,z+1.24),(y+.24,z+1.306),(y-.25,z+1.056)],x-.41,x+.41,"Roble","x")
    a.bloque(x,y-.241,z+1.02,.82,.045,.10,"Talla")

def pergamino(a,x,y,z,s=1):
    a.bloque(x,y,z,.52*s,.35*s,.009*s,"Marfil")
    for i in (-1,1):
        a.palo((x+i*.26*s,y-.19*s,z+.047*s),(x+i*.26*s,y+.19*s,z+.047*s),.046*s,"Lino",15)
        a.palo((x+i*.26*s,y-.227*s,z+.047*s),(x+i*.26*s,y+.227*s,z+.047*s),.016*s,"Roble")

