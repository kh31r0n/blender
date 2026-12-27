"""Trazado, malla transitable, cantiles y sierras. Unidades en metros, el valle se abre hacia +Y."""
from math import sin, cos, exp, tau, sqrt
from random import Random
from bisect import bisect
from functools import lru_cache
from mathutils import Vector as V
import bpy
import tema_anime as T

def coleccion(n,padre=None):
    c=bpy.data.collections.new(n)
    if padre:
        padre.children.link(c)
    return c

def objeto(n,datos,c,centro=(0,0,0)):
    o=bpy.data.objects.new(n,datos)
    c.objects.link(o)
    o.location=centro
    return o

class Malla:
    def __init__(self,*nombres):
        self.vertices=[]
        self.caras=[]
        self.datos={k:[] for k in nombres or ["tono"]}
    def punto(self,p,*valores):
        i=len(self.vertices)
        self.vertices.append(tuple(p))
        for a,v in zip(self.datos.values(),valores):
            a.append(v)
        return i
    def une(self,a,b,cerrar=True):
        for j in range(0 if cerrar else 1,len(a)):
            self.caras.append((a[j-1],a[j],b[j],b[j-1]))
    def crear(self,n,c,mat,origen=(0,0,0),suave=False):
        me=bpy.data.meshes.new(n)
        me.from_pydata(self.vertices,[],self.caras)
        for nombre,valores in self.datos.items():
            if valores:
                me.attributes.new(nombre,"FLOAT","POINT").data.foreach_set("value",valores)
        if suave:
            me.shade_smooth()
        me.materials.append(mat)
        me.update()
        return objeto(n,me,c,origen)

def paso(a,b,x):
    x=min(1,max(0,(x-a)/(b-a)))
    return x*x*(3-2*x)

def perfil(datos):
    """Hermite con pendiente horizontal en los extremos de las curvas."""
    xs,ys=zip(*datos)
    def tang(i):
        if i==0 or i==len(xs)-1:
            return 0
        a,b,c=ys[i-1:i+2]
        return 0 if (c-b)*(b-a)<=0 else (c-a)/(xs[i+1]-xs[i-1])
    pendientes=list(map(tang, range(len(xs))))
    def en(y):
        i=min(len(xs)-2,max(0,bisect(xs,y)-1))
        d=xs[i+1]-xs[i]
        u=max(0,min(1,(y-xs[i])/d))
        return ys[i]+(ys[i+1]-ys[i])*u*u*(3-2*u)+d*u*(1-u)*((1-u)*pendientes[i]-u*pendientes[i+1])
    return lru_cache(maxsize=4096)(en)

eje=perfil([(-18,2),(-6,-.64),(2,-.64),(5,-.26),(9,.76),(11,.78),(17,-.45),
            (20,-.18),(26,3.82),(33,5.32),(41,4.35),(56,8.4),(73,3.1),(99,12.8),
            (134,-.9),(185,21),(262,1),(355,28),(491,-17),(600,5)])
rasante=perfil([(-18,-.24),(0,0),(14,0),(24,.12),(32,0),(44,-.65),(65,-3.3),
               (116,-10.55),(180,-15.6),(245,-17),(340,-15.6),(520,-12)])
def ancho(y):
    return 1.31+.06*sin(y*1.18)+.052*sin(y*2.14)+.22*paso(18,45,y)+1.03*paso(60,140,y)+1.6*paso(150,380,y)

def borde(x,y):
    return abs(x-eje(y))-ancho(y)

def cota(x,y):
    z=rasante(y)
    d=borde(x,y)
    if d<-.30:
        return z
    b=max(0,d+.3)
    # Bancales bajos en el primer recodo. Al salir del paso se ensancha la cuenca.
    f=paso(22,74,y)
    loma=(.186+.054*sin(.54*y+x*.18)+.030*cos(x*.93-y*.63))*min(13,b)
    loma+=.088*min(28,max(b-12,0))
    loma+=.072*sin(2.51*x+.49*y)*sin(1.77*y)+.054*sin(4.51*x-3.3*y)
    loma+=.42*exp(-.19*(y-11.6)**2)*paso(0,2.4,b)
    valle=.11*b+min(1,b/16)*(.36*sin(.22*x+.17*y)+.35*sin(.12*x-.27*y)+.23*sin(x*.75+y*.49))
    valle+=min(1,b/26)*(.79*cos(.067*y-.16*x)+1.3*sin(y*.044+.18*x))
    valle+=.024*b*sin(.098*y+.12*x)
    alto=z+paso(-.3,.93,d)*((1-f)*loma+f*valle)
    if 7<y<16:
        # Mesetas para el arranque de las raíces en las dos versiones del plano.
        lado=1 if x>0 else -1
        px,py=(3.85,10.52) if lado==1 else (-3.42,11.6)
        radio=sqrt((x-px)**2+(y-py)**2)
        peso=paso(2.41,.66,radio)*paso(-.3,.51,d)
        alto+=peso*(.25+.076*(x-px)*lado-alto)
    return alto

def suelo(c,mt):
    m=Malla("margen","desgaste")
    # La densidad sigue la curva y disminuye hacia el horizonte.
    bandas=[i*.092 for i in range(95)]
    bandas.extend([8.75+i*.28 for i in range(52)])
    bandas.extend([23.5+i*.81 for i in range(66)])
    bandas.extend([78+i*2.25 for i in range(82)])
    bandas.extend([267+i*6 for i in range(53)])
    bandas=[-j for j in bandas[:0:-1]]+bandas
    y=-19
    prev=None
    while y<591:
        fila=[]
        for u in bandas:
            x=eje(y)+u
            d=abs(u)/ancho(y)
            k=exp(-((d-.435)/.155)**2)-.46*exp(-(d/.22)**2)
            fila.append(m.punto((x,y,cota(x,y)),d,k))
        if prev:
            m.une(prev,fila,False)
        prev=fila
        y+=.11 if y<24 else .20 if y<48 else .49 if y<107 else 1.28 if y<225 else 3.7
    m.crear("Sendero y cuenca",c,mt["suelo"],suave=True)
    guia=bpy.data.curves.new("Recorrido a pie","CURVE")
    guia.dimensions="3D"
    guia.path_duration=480
    sp=guia.splines.new("POLY")
    sp.points.add(1600)
    for i,p in enumerate(sp.points):
        y=i*.1
        p.co=(eje(y),y,rasante(y)+.003,1)
    o=objeto("Guía de pasos · 160 m en Y",guia,c)
    o.hide_render=True
    o.show_in_front=True
    return o

def montanas(c,mt):
    # Cuatro macizos volumétricos, con crestas desfasadas y surcos de escorrentía.
    for i,(D,H,picos) in enumerate([
      (284,21,[(-230,.6),(-97,1),(-34,.4),(-14,.27),(11,.12),(57,.54),(84,1),(195,.6)]),
      (383,35,[(-280,.5),(-141,.96),(-61,.73),(-30,1),(21,.46),(52,.54),(86,.34),(160,.98),(300,.35)]),
      (492,44,[(-305,.66),(-118,1),(-4,.55),(57,.33),(101,.79),(132,.67),(215,1.1),(370,.57)]),
      (649,56,[(-460,.7),(-214,1.05),(-112,.62),(-48,.58),(19,.89),(72,.76),(168,.79),(300,.97),(450,.7)])]):
        m=Malla()
        prev=None
        t=perfil(picos)
        for j in range(-40,23):
            fila=[]
            for k in range(-245,246):
                x=k*D*.0044
                y=D+j*H*.102+8*sin(.053*x+i)+3*sin(.15*x)
                a=x+7*sin(j*.077+x*.046)+.33*sin(x*2+j)+j*.61*cos(x*.055)
                h=H*t(a)+2.3*sin(a*.137+i)+1.24*cos(a*.31+i*2)+.21*sin(a*1.54+i)
                h+=.45*sin(a*.65+.32*j)+.18*sin(a*1.26-.22*j)
                h+=min(1,abs(j)*.17)*(1.3*cos(a*.27-j*.04)+1.35*sin(a*.46+j*.08))
                h+=1.5*sin(j*.5+a*.08)+.95*sin(j*.22-a*.24)
                h=h*.62-abs(j)*H*.025
                fila.append(m.punto((x,y,h-12-i*1.7),.5))
            if prev:
                m.une(prev,fila,False)
            prev=fila
        m.crear("Sierra · "+str(i+1),c,mt["Sierra"],suave=True)

def roca(m,r,p,rx,ry,h,giro,modo="roca",sesgo=(0,0),tinta=None):
    """Poliedro de base fracturada. Los salientes, juntas y desconchados siguen las mismas aristas."""
    cliff=modo=="pared"
    cerca=modo!="chica"
    n=r.choice((7,8,9,10)) if cerca else r.choice((5,6,7))
    tono=r.uniform(.14,.83)
    inclin=r.uniform(-.14,.14)
    tilt=r.uniform(-.12,.12)
    a0=r.random()*tau
    planta=[]
    for k in range(n):
        a=a0+(k+r.uniform(-.22,.22))*tau/n
        def ch(q):
            return (1 if q>0 else -1)*abs(q)**(.65 if cliff else .82)
        x=ch(cos(a))*r.uniform(.86,1.13)
        y=ch(sin(a))*r.uniform(.88,1.10)
        planta.append((x,y,r.uniform(-.075,.075),r.uniform(-.118,.118)))
    franjas=[(-.65,1.13),(0,1.04)] if cliff else [(-.55,1.02),(.08,1)]
    if cliff:
        for jj in range(r.choice((1,2,2,3))):
            a=.15+jj*.245+r.uniform(.012,.19)
            ancho=r.uniform(.92,1.10)-a*.19
            franjas.extend([(a-.032,ancho+.04),(a,ancho-.045),(a+.018,ancho+.02)])
    elif cerca:
        franjas.append((r.uniform(.38,.59),r.uniform(.91,1.06)))
    franjas.extend([(.87 if cliff else .76,.84 if cliff else .79),(1,.68 if cliff else .52)])
    ca,sa=cos(giro),sin(giro)
    anterior=None
    tops=[]
    for i,(z,an) in enumerate(franjas):
        fila=[]
        pts=[]
        for x,y,dh,fac in planta:
            s=an+r.uniform(-.055,.055)
            u=x*rx*s
            v=y*ry*s
            l=z+dh+(inclin*x+tilt*y)*(.36 if cliff else 1)*z
            if i==0:
                l=z
            pt=V((p[0]+u*ca-v*sa+sesgo[0]*z,p[1]+v*ca+u*sa+sesgo[1]*z,p[2]+h*l))
            pts.append(pt)
            fila.append(m.punto(pt,tono+fac+r.uniform(-.08,.08)))
        if anterior:
            for k in range(n):
                a,b,d,e=anterior[k-1],anterior[k],fila[k],fila[k-1]
                if r.random()<.39:
                    m.caras.extend(((a,b,e),(e,b,d)))
                else:
                    m.caras.append((a,b,d,e))
        else:
            m.caras.append(tuple(fila[::-1]))
        anterior=fila
        tops.append(pts)
    centro=sum(pts,V())/n+V((0,0,h*.023))
    j=m.punto(centro,tono+.1)
    m.caras.extend((fila[k-1],fila[k],j) for k in range(n))
    if tinta is not None:
        # Cuñas de tinta en los bordes astillados y pequeñas fisuras verticales.
        for k in range(n):
            if r.random()<.45:
                a,b=tops[-1][k-1],tops[-1][k]
                d=tops[-2][k]
                i=tinta.punto(a.lerp(b,r.uniform(.14,.73))+V((0,0,h*.0015)),.5)
                j=tinta.punto(b+V((0,0,h*.002)),.5)
                l=tinta.punto(b.lerp(centro,r.uniform(.018,.067))+V((0,0,h*.003)),.5)
                tinta.caras.append((i,j,l))
                ext=(b-centro).normalized()*rx*.003
                i=tinta.punto(b+ext,.5)
                j=tinta.punto(b.lerp(a,.043)+ext,.5)
                l=tinta.punto(b.lerp(d,.74)+ext,.5)
                tinta.caras.append((i,j,l))

def paredes(c,mt):
    rr=Random(148)
    # Centros de los escarpes, semiancho de los bloques, altura de la cornisa.
    grupos=[
        ("Paso del olivo",-1,[(-14,11,2.2,4.6),(-9.9,14,1.8,4.13),(-8.2,16.1,1.68,3.85),
         (-6.4,17.7,1.45,3.46),(-4.7,18.9,1.26,3.15),(-3.44,21,1.48,2.84),
         (-2.82,23,1.5,2.92),(-1.4,25.4,1.66,2.64),(.02,27.2,1.61,2.48),(.75,29,1.48,1.65)]),
        ("Alto de levante",1,[(17,18,2.1,4.3),(17.7,22,2,3.1),(18,25,1.9,3.28),(18,29,2.8,3.4)]),
        ("La garganta",-1,[(-16,44,4,7.6),(-11,46,3.2,7.4),(-8,48,3.6,7.1),(-6,51,3.3,6.4),(-5.8,56,3.5,6.7),
         (-6.1,61,3.6,6.15),(-6.4,65,3.77,5.26),(-6.8,69.2,3.4,5.6),(-6.95,74,3,4.7),(-6.45,78,2.6,2.8)]),
        ("Pared de sol",1,[(23.4,48,4,8.1),(22,51,3.9,8.6),(22.15,55,3.46,7.6),(21,59,3.8,7.85),
         (20.5,64,3.44,7.65),(20,68,3.2,7.09),(20.4,72,3.9,6.8),(21.5,77,3.9,5.6),(22,81,3.4,4.1)]),
        ("Mesa norte",-1,[(-38,80,6,12),(-31,85,5.5,11.2),(-28,92,5,11.58),(-24,96,5.3,10.7),(-22,102,6.7,9.5),
                      (-20,109,5.7,9.8),(-21,119,6.25,9.9),(-21,127,5.9,7.6),(-21,134,5,6.4),(-25,140,6,5.5)]),
        ("Mesa de los vientos",1,[(57,73,6,13),(47,79,6,12),(42,86,6.2,11.5),(39,93,5.9,10.77),(39,101,6.3,11.33),
                       (38,109,6.5,10.6),(36,119,6,9.4),(38,128,6,7.6),(40,138,6,6.2)]),
        ("Cornisa de poniente",-1,[(-46,145,10,8),(-37,151,10,7),(-34,167,11,5),(-30,184,12,4),(-30,200,11,3)]),
        ("Último paso",1,[(71,143,12,12),(66,159,11,9),(60,170,11,8),(58,184,10,7),(56,192,11,6),(58,213,11,4)])]
    for name,side,columnas in grupos:
        m=Malla()
        for x,y,w,altura in columnas:
            if name=="Pared de sol" and y>=59:
                x+=2.13
            base=cota(x,y)-w*.68
            h=altura-base-(1.98 if 40<y<84 else 0)
            roca(m,rr,(x,y,base),w,w*1.16,h,rr.uniform(-.34,.34),"pared",(side*w*.59,w*.21))
            # Plataforma detrás de los pilares y contrafuertes que se pierden en la tierra.
            roca(m,rr,(x+side*2.47*w,y,base),w*2.45,w*1.74,h*.96,0,"pared",(side*w*.62,0))
            for k in range(4):
                px=x-side*rr.uniform(.62,1.4)*w
                py=y+rr.uniform(-1,1)*w
                if borde(px,py)<.48*w:
                    continue
                z=cota(px,py)-.29*w
                roca(m,rr,(px,py,z),w*rr.uniform(.25,.67),w*.62,(altura-z)*rr.uniform(.13,.68),rr.uniform(-.75,.75),"roca",(side*.29*w,0))
        o=m.crear(name,c,mt["Cantiles"])
        tallar(o,columnas[-1][2]*.58,len(name))


def bloque(c,mt,x,y,w,d,h,semilla,n="Caliza",partes=4):
    r=Random(semilla)
    m=Malla()
    tinta=Malla()
    roca(m,r,(0,0,-.06*h),w*.87,d*.87,h,r.uniform(-.55,.55),sesgo=(w*r.uniform(-.27,.30),0),tinta=tinta)
    for i in range(partes):
        a=(i+r.uniform(-.19,.19))*tau/partes-.8
        s=r.uniform(.23,.65)
        roca(m,r,(cos(a)*w*.67,sin(a)*d*.66,-h*.11),w*s,d*s,h*r.uniform(.42,.92),
             r.uniform(-1,1),sesgo=(-cos(a)*w*.19,-sin(a)*d*.13),tinta=tinta)
    p=(x,y,cota(x,y))
    o=m.crear(n,c,mt["Pedernal"],p)
    if h>.24:
        tallar(o,min(h,w,d)*.64,semilla)
    if h>.36:
        T.linea(o,"Castaño",min(.004,h*.004),1.12)
    if tinta.vertices and h<=.24:
        o2=tinta.crear("Fisuras · "+n,c,mt["tinta"])
        o2.parent=o
    return o

def pedregal(c,mt):
    r=Random(5)
    # Primer plano y rimas de escala a lo largo del camino.
    grupos=[
        (-3.00,5.69,1.16,.92,1.06),(-2.79,4.99,.69,.61,.70),(-2.08,6.23,.63,.64,.56),
        (-2.92,6.75,.66,.45,.59),(-1.22,8.78,.45,.51,.48),(-.57,9.87,.26,.28,.20),
        (2.71,5.55,.65,.49,.42),(2.22,6.73,.35,.51,.25),(2.48,8.91,.41,.48,.29),
        (3.94,7.57,.45,.36,.28),(1.039,4.64,.18,.15,.12),
        (-2.6,13.2,.65,.67,.38),(3.6,13,.59,.55,.34),(2.59,15,.32,.25,.27),
        (-2.46,34.9,1.66,.69,.74),(3.06,33.82,.48,.35,.18),(3.32,35.45,.57,.39,.32),
        (7.32,36.91,.72,.89,.64),(7.55,35.57,.51,.42,.42),(7.32,35.98,.42,.6,.26),
        (7.29,34.61,.26,.4,.16),(3.41,37.86,.51,.48,.32),(2,42.3,.87,.78,.71),
        (10.71,39.1,1.45,1.05,.95),(-.94,41.9,.89,1.1,.56),(1.4,44.7,1.19,.96,1.16),
        (14.53,72,3.63,3.77,1.45),(-3.7,77,1.9,1.27,1.01)]
    for i,dim in enumerate(grupos):
        o=bloque(c,mt,*dim,327+i if i<=2 else 105+i,n="Caliza %02d"%(i+1),partes=r.choice((3,4,5)))
        if i==0:
            o.asset_mark()
            o.asset_data.description="Afloramiento de caliza fracturada. Malla de primer término."
    for j,(ymin,ymax,cant) in enumerate([(-4,31,870),(31,62,960),(62,130,570)]):
        m=Malla()
        for i in range(cant):
            y=r.uniform(ymin,ymax)
            u=r.uniform(.68,1.62) if r.random()<.68 else r.random()
            x=eje(y)+r.choice([-1,1])*u*ancho(y)
            w=r.uniform(.021,.13 if u>.78 else .078)*(.86+paso(42,108,y)*2)
            if u<.51:
                w*=.56
            for k in range(r.randint(1,4)):
                px=x+r.gauss(0,w)
                py=y+r.gauss(0,w*.8)
                f=w*(1 if k==0 else r.uniform(.24,.67))
                roca(m,r,(px,py,cota(px,py)-.021*f),f,f*r.uniform(.58,.95),f*r.uniform(.24,.68),r.uniform(-2,2),"chica")
        m.crear("Piedras del sendero %d"%(j+1),c,mt["Gravilla"])
    m=Malla()
    for x,y,w in [(-1.05,4.53,.102),(-.41,5.27,.095),(.22,5.26,.069),(.66,5.62,.115),
                  (.93,4.99,.063),(.51,4.37,.046),(-1.38,5.07,.12),(-1,6.81,.064),
                  (-.17,9.53,.107),(1.14,7.23,.076),(1.44,7.02,.09),(.36,7.89,.054),
                  (4.45,34.38,.147),(5.76,34.44,.14),(5.81,33.94,.053),(5.03,34.36,.057)]:
        rr=Random(x)
        for k in range(5):
            s=w*(1 if k==0 else rr.uniform(.09,.43))
            px=x+rr.gauss(0,w*.82)
            py=y+rr.gauss(0,w*.72)
            roca(m,rr,(px,py,cota(px,py)),s,s*.83,s*.50,rr.random()*tau,"roca")
    o=m.crear("Lascas de caliza",c,mt["Gravilla"])
    T.linea(o,"Castaño",.002,1.22)
    for j,(ymin,ymax,ext,cant,radio) in enumerate([(0,41,8,245,.52),(40,89,17,560,1.27),(89,229,38,870,1.97)]):
        m=Malla()
        for k in range(cant):
            y=r.uniform(ymin,ymax)
            x=eje(y)+r.choice((-1,1))*(ancho(y)+r.uniform(.4,ext))
            w=min(borde(x,y)*.69,r.uniform(.06,.94)**2*radio+.059)
            if y>54:
                w*=.50 if borde(x,y)<9 else .78
            if y<12 or 30<y<39:
                w*=.46
            for i in range(r.choice([1,2,3,5])):
                px=x+r.gauss(0,w*1.35)
                py=y+r.gauss(0,w*.92)
                if borde(px,py)<.85*w:
                    continue
                s=w*(1 if i==0 else r.uniform(.22,.81))
                roca(m,r,(px,py,cota(px,py)-.17*s),s,s*r.uniform(.63,1.27),s*r.uniform(.58,1.33),r.random()*tau,"roca")
        m.crear("Derrubios %d"%(j+1),c,mt["Pedernal" if j<2 else "Cantiles"])


def tallar(o,radio,semilla):
    """Mella salientes y aristas. La concavidad dibuja el fondo de las junturas."""
    import bmesh
    from mathutils import noise
    bm=bmesh.new()
    bm.from_mesh(o.data)
    bm.normal_update()
    aristas=[e for e in bm.edges if e.is_manifold and e.calc_face_angle()>.62]
    bmesh.ops.bevel(bm,geom=aristas,offset=10,segments=1,clamp_overlap=True,
                    offset_type="PERCENT",affect="EDGES",profile=.5)
    bmesh.ops.triangulate(bm,faces=list(bm.faces))
    bmesh.ops.subdivide_edges(bm,edges=list(bm.edges),cuts=2,use_grid_fill=True)
    bm.normal_update()
    despl=V((semilla*.51,semilla,semilla*.35))
    for v in bm.verts:
        p=v.co*(3.6/radio)+despl
        v.co+=noise.noise_vector(p)*(.026*radio)
    bm.normal_update()
    attr=bm.verts.layers.float.new("corte")
    for e in bm.edges:
        if not e.is_manifold:
            continue
        a=e.calc_face_angle_signed(0)
        if abs(a)<.32:
            continue
        for v in e.verts:
            v[attr]+=min(.33,max(-.78,a*.48))
    bm.to_mesh(o.data)
    bm.free()
    o.data.update()

