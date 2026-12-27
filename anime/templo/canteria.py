"""Piezas en metros. Las fachadas se levantan en X, con el exterior hacia -Y."""
from math import sin,cos,pi,tau
import bpy
from mathutils import Vector
import tema_anime as T
from pinceles import aristas
from pigmentos import M
from relieve import coleccion,objeto

PATIO=7.2
ANCHO=144
FONDO=184

class Obra:
    def __init__(self):
        self.v=[]
        self.f=[]
        self.ind=[]
        self.claves={}
        self.uv={}
        self.tono={}

    def caras(self,vertices,caras,mat,uv=None,tono=None):
        """uv: una lista de coordenadas por cara. tono: un valor por vértice, para el atributo «tono»."""
        i=len(self.v)
        if uv:
            self.uv.update((len(self.f)+k,u) for k,u in enumerate(uv))
        if tono:
            self.tono.update((i+k,x) for k,x in enumerate(tono))
        self.v.extend(vertices)
        k=self.claves.setdefault(mat,len(self.claves))
        for cara in caras:
            self.f.append(tuple(i+a for a in cara))
            self.ind.append(k)

    def bloque(self,x,y,z,an,fo,h,m="Caliza",tapa=1):
        # El origen en planta queda en el centro, la cota corresponde a la cara inferior.
        if min(an,fo,h)<=0:
            raise ValueError((x,y,z,an,fo,h))
        self.caras([(x+i*an*.5*k,y+j*fo*.5*k,zz) for zz,k in ((z,1),(z+h,tapa))
                    for i,j in ((-1,-1),(1,-1),(1,1),(-1,1))],
                   [(3,2,1,0),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],m)

    def prisma(self,perfil,desde,hasta,m,eje="y"):
        # Perfil antihorario sobre XZ, YZ o XY.
        if eje=="y":
            vertices=[(u,q,v) for q in (desde,hasta) for u,v in perfil]
        elif eje=="x":
            vertices=[(q,u,v) for q in (hasta,desde) for u,v in perfil]
        else:
            vertices=[(u,v,q) for q in (hasta,desde) for u,v in perfil]
        n=len(perfil)
        caras=[tuple(range(n)),tuple(range(2*n-1,n-1,-1))]
        for i in range(n):
            j=(i+1)%n
            caras.append((i,i+n,j+n,j))
        self.caras(vertices,caras,m)

    def torno(self,x,y,z,radios,m,n=16,canal=0,facetas=False):
        """Pieza de revolución. Las chicas se quedan en n lados. Las demás se redondean, salvo con facetas."""
        puntos=[]
        caras=[]
        grande=max(r for _,r in radios)
        estrias=n//2 if canal>=.03 else 0
        if not facetas and grande>.03:
            n=estrias*6 if estrias else min(64,max(16 if grande<.12 else 26,2*n))
        for j,(h,r) in enumerate(radios):
            for i in range(n):
                a=tau*i/n
                if estrias:
                    # Estrías cóncavas con aristas vivas, como las de un fuste clásico.
                    rr=r*(1-canal*1.5*abs(sin(estrias*a/2)))
                elif canal:
                    rr=r*(1+canal*(.7*sin(3*a+1.1)+.6*sin(5*a+2.7)+.35*sin(9*a)))
                else:
                    rr=r
                puntos.append((x+rr*cos(a),y+rr*sin(a),z+h))
                if j:
                    k=(j-1)*n+i
                    l=(j-1)*n+(i+1)%n
                    caras.append((k,l,l+n,k+n))
        k=(len(radios)-1)*n
        caras.extend([tuple(range(n-1,-1,-1)),tuple(range(k,k+n))])
        self.caras(puntos,caras,m)

    def cambia(self,**mapa):
        """Sustituye materiales ya asignados: cambia(Sillar="Muro")."""
        orden=list(self.claves)
        nuevas={}
        paso=[nuevas.setdefault(mapa.get(m,m),len(nuevas)) for m in orden]
        self.ind=[paso[i] for i in self.ind]
        self.claves=nuevas
        return self

    def montar(self,nombre,col,p=(0,0,0),giro=0,linea=0):
        me=bpy.data.meshes.new(nombre)
        me.from_pydata(self.v,[],self.f)
        for m in self.claves:
            me.materials.append(M[m])
        me.polygons.foreach_set("material_index",self.ind)
        if self.uv:
            capa=me.uv_layers.new(name="UV")
            for k,uv in self.uv.items():
                for l,q in zip(me.polygons[k].loop_indices,uv):
                    capa.uv[l].vector=q
        if self.tono:
            at=me.attributes.new("tono","FLOAT","POINT")
            at.data.foreach_set("value",[self.tono.get(k,.5) for k in range(len(self.v))])
        me.update()
        # Curvas continuas y aristas vivas donde la forma dobla más de 34°.
        me.shade_smooth()
        me.set_sharp_from_angle(angle=.60)
        aristas(me)
        o=objeto(nombre,me,col,p)
        o.rotation_euler.z=giro
        if linea:
            T.linea(o,"Castaño",linea,1.04)
        return o

def repetir(o,col,nombre,p,giro=0):
    copia=o.copy()
    copia.name=nombre
    copia.location=p
    copia.rotation_euler.z=giro
    col.objects.link(copia)
    return copia

def arco(a,x,y,z,r,ancho,fondo,m="Alabastro",n=17):
    for k in range(n):
        u=pi*(k+.012)/n
        v=pi*(k+.988)/n
        radio=r+ancho*(1.21 if k==n//2 else 1)
        def xy(ang,d):
            return x+d*cos(ang),z+d*sin(ang)
        a.prisma([xy(u,r),xy(u,radio),xy(v,radio),xy(v,r)],y-fondo/2,y+fondo/2,m)

def boveda(a,x,y,z,r,h,fondo,m="Muro"):
    # Una sola pieza: así el muro sobre el arco no muestra cortes verticales.
    n=24
    v=[]
    for yy in (y-fondo/2,y+fondo/2):
        for alto in (0,1):
            v.extend((x-r*cos(pi*j/n),yy,z+(h if alto else r*sin(pi*j/n))) for j in range(n+1))
    k=n+1
    caras=[(0,k,3*k,2*k),(k-1,3*k-1,4*k-1,2*k-1)]
    for j in range(n):
        caras+=[(j,j+1,k+j+1,k+j),(2*k+j+1,2*k+j,3*k+j,3*k+j+1),(j+1,j,2*k+j,2*k+j+1),(k+j,k+j+1,3*k+j+1,3*k+j)]
    a.caras(v,caras,m)

def almenas(a,x,y,z,l,f=.48,h=.54,paso=1.45,angulo=False):
    n=max(2,round(l/paso))
    for i in range(n):
        d=l*((i+.5)/n-.5)
        a.bloque(x if angulo else x+d,y+d if angulo else y,z,
                 f if angulo else .51*l/n,.51*l/n if angulo else f,h,"Muro")
        a.bloque(x if angulo else x+d,y+d if angulo else y,z+h-.086,
                 f+.068 if angulo else .55*l/n,.55*l/n if angulo else f+.068,.1,"Alabastro")

def almenar(a,x,y,z,an,fo,h=.54):
    for s in (-1,1):
        a.bloque(x,y+s*(fo/2-.28),z,an,.56,.57,"Muro")
        a.bloque(x+s*(an/2-.28),y,z,.56,fo-1.12,.57,"Muro")
        almenas(a,x,y+s*(fo/2-.28),z+.57,an,.49,h)
        almenas(a,x+s*(an/2-.28),y,z+.57,fo-1.13,.49,h,angulo=True)

def escalera(a,x,y,z,w,l,h,n,m="Grada",pretil=True):
    # Se asciende en +Y hasta y. Huellas y contrahuellas independientes.
    for i in range(n):
        zz=z+i*h/n
        a.bloque(x,y-l+(i+.5)*l/n,zz-.065,w,l/n+.006,h/n+.065,m)
        a.bloque(x,y-l+i*l/n,zz+h/n-.042,w,.086,.052,"Alabastro")
    a.prisma([(y-l,z-.03),(y,z-.03),(y,z+h-h/n)],x-w/2,x+w/2,"Caliza","x")
    if pretil:
        for s in (-1,1):
            xx=x+s*(w/2+.225)
            a.prisma([(y-l,z-.045),(y,z-.045),(y,z+h+.50),(y-l,z+.50)],xx-.23,xx+.23,"Muro","x")
            a.prisma([(y-l,z+.49),(y,z+h+.49),(y,z+h+.635),(y-l,z+.635)],xx-.31,xx+.31,"Alabastro","x")

def torre(a,x,y,z,w,h,fortin=False):
    a.bloque(x,y,z,w+.7,w+.7,h*.30,"Basamento",w/(w+.7))
    a.bloque(x,y,z+.30*h,w,w,h*.70,"Caliza")
    for d,an,alto,mat in ((-.56,.16,.23,"Arena"),(-.33,.45,.18,"Alabastro"),(-.15,.54,.18,"Caliza")):
        a.bloque(x,y,z+h+d,w+an,w+an,alto,mat)
    almenar(a,x,y,z+h+.03,w+.31,w+.31,.70 if fortin else .50)
    for s in (-1,1):
        for i in ([-.27,0,.27] if fortin else [-.18,.18]):
            for t in ([2,5.96] if fortin else [2.02]):
                a.bloque(x+i*w,y+s*(w/2+.022),z+h-t-.64,.56,.074,1.0 if fortin else .83,"Vano")
                a.bloque(x+s*(w/2+.022),y+i*w,z+h-t-.64,.074,.56,1.0 if fortin else .83,"Vano")

def puerta(a,x,y,z,w,h,fondo,portada=True):
    """Paso abovedado, impostas, dovelas y puertas abiertas contra las jambas."""
    r=2.69 if portada else 2.12
    base=z+(.52*h)
    for s in (-1,1):
        a.bloque(x+s*(w/2+r)/2,y,z,w/2-r,fondo,h,"Caliza")
        for cara in (-1,1):
            yy=y+cara*(fondo/2+.14)
            a.bloque(x+s*(r+.28),yy,z,.56,.35,base-z,"Alabastro")
            a.bloque(x+s*(r+.31),yy,z,.77,.59,.54,"Muro")
            a.bloque(x+s*(r+.33),yy,base-.23,.94,.70,.36,"Alabastro")
        a.bloque(x+s*(r-.11),y-fondo*.20,z,.18,r,base-z-.18,"Cedro")
        for v in (.24,.72,.88):
            a.bloque(x+s*(r-.20),y-fondo*.20,z+v*(base-z),.06,r,.13,"Bronce")
    boveda(a,x,y,base,r,h*.48,fondo,"Caliza")
    for cara in (-1,1):
        yy=y+cara*(fondo/2+.16)
        arco(a,x,yy,base,r,.52,.44,"Alabastro",21)
        arco(a,x,yy-.035,base,r+.54,.13,.38,"Junta")
        a.bloque(x,yy,base-.29,2*r+.62,.54,.30,"Arena")
        a.bloque(x,yy,base,2*r+.84,.57,.13,"Alabastro")
        for v in (h-.52,h-.18):
            a.bloque(x,yy,z+v,w+.66,.57,.19,"Alabastro")
    for j in range(7):
        d=(j-3)*r*.22
        a.bloque(x+d,y-fondo/2-.023,base+.09,.072,.1,(r*r-d*d)**.5-.06,"Bronce")

def muralla(c,l,p,angulo,nombre,lateral=False):
    a=Obra()
    alto=15.43
    vano=12.8
    ancho=(l-vano)/2
    for s in (-1,1):
        x=s*(l+vano)/4
        a.bloque(x,0,-.48,ancho,3.12,7.53,"Basamento")
        a.bloque(x,0,7,ancho,2.53,alto-7,"Caliza")
        a.bloque(x,-1.42,6.61,ancho,.5,.47,"Muro")
        n=round((ancho-4)/5.25)
        for k in range(n+1):
            d=s*(vano/2+(ancho-3.4)*k/n)
            a.bloque(d,-1.42,6.98,.74,.39,7.11,"Muro")
            a.bloque(d,-1.48,13.77,.89,.41,.27,"Alabastro")
        for zz,fo,h,m in [(14,3.11,.95,"Muro"),(14.91,3.30,.18,"Arena"),(15.09,3.47,.34,"Alabastro")]:
            a.bloque(x,0,zz,ancho,fo,h,m)
        almenas(a,x,-1.19,alto,ancho,h=.53)
    for s in (-1,1):
        a.bloque(s*6.2,-.25,-.4,3.24,5.25,17.1,"Caliza")
        a.bloque(s*6.2,-.25,0,3.76,5.86,4.11,"Basamento",.88)
        a.bloque(s*6.2,-.25,16.28,3.60,5.62,.48,"Alabastro")
        almenar(a,s*6.2,-.25,16.72,3.41,5.5,.43)
    a.bloque(0,0,-.36,9.34,4.35,5.06,"Basamento")
    puerta(a,0,0,4.70,9.35,11.44,4.31)
    a.bloque(0,0,16.08,9.33,4.38,.22,"Alabastro")
    almenas(a,0,-1.78,16.3,9.1,.47,.44)
    a.montar(nombre,c,p,angulo,.028)
    b=Obra()
    b.bloque(0,-5.03,0,11.1,6.16,4.69,"Basamento")
    b.bloque(0,-5.03,4.44,11.36,6.20,.26,"Enlosado")
    escalera(b,0,-8.10,0,9.12,9.81,4.7,26)
    escalera(b,0,2.23,4.70,6.00,4.38,2.5,14,pretil=False)
    b.montar("Gradas · "+nombre,c,p,angulo,.017)
    if not lateral:
        for s in (-1,1):
            b=Obra()
            escalera(b,0,0,0,4.82,11.95,4.7,26)
            dx,dy=s*5.55,-5.08
            b.montar("Escalinata transversal",c,(p[0]+dx*cos(angulo)-dy*sin(angulo),p[1]+dx*sin(angulo)+dy*cos(angulo),0),angulo+s*pi/2,.017)

def perimetro(base):
    c=coleccion("01  Explanada y murallas",base)
    a=Obra()
    # La explanada deja hueco a los cuatro tramos de gradas en el espesor de la muralla.
    a.bloque(0,0,-.50,ANCHO-2,FONDO-2,5.20,"Basamento")
    a.bloque(0,0,4.7,139.54,179.54,2.5,"Enlosado")
    for s in (-1,1):
        for t in (-1,1):
            a.bloque(s*70.31,t*46.5,4.7,1.08,87,2.5,"Caliza")
            a.bloque(s*36.5,t*90.31,4.7,67,1.08,2.5,"Caliza")
    a.montar("Monte del Templo · plaza pavimentada",c)
    for x in (-72,72):
        for y in (-92,92):
            a=Obra()
            torre(a,0,0,-.53,7.78,17.63)
            a.montar("Torre angular",c,(x,y,0),0,.035)
    for n,l,p,ang,lat in [("Puerta oriental",144,(0,-92,0),0,False),("Acceso norte",184,(72,0,0),pi/2,True),
                          ("Acceso oeste",144,(0,92,0),pi,True),("Acceso sur",184,(-72,0,0),-pi/2,True)]:
        muralla(c,l,p,ang,n,lat)
