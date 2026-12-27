"""Olivo de raíces vistas, lentiscos y esparto. Todo el follaje se construye con hojas en volumen."""
import bpy
from math import cos, sin, tau, sqrt
from random import Random
from mathutils import Vector as V
from relieve import Malla, coleccion, objeto, borde, cota, ancho, eje
import tema_anime as T
Z=V((0,0,1))

def polar(a,z=0):
    return V((cos(a),sin(a),z))

def brote(r):
    return polar(tau*r.random(),r.uniform(-.88,1.55)).normalized()

def suave(pasos,n):
    pts=[V(p) for p in pasos]
    res=[]
    for j in range(len(pts)-1):
        a,b,c,d=pts[max(0,j-1)],pts[j],pts[j+1],pts[min(j+2,len(pts)-1)]
        for i in range(n):
            s=i/n
            res.append(b+(c-a)*(.5*s)+(a*2-b*5+c*4-d)*(.5*s*s)+(b*3-a-c*3+d)*(.5*s*s*s))
    return res+[pts[-1]]

def rama(m,r,contorno,lados=8,sub=2):
    """Sección acanalada con torsión. Se transporta un eje perpendicular a lo largo de cada rama."""
    pts=suave(contorno,sub) if sub>1 else [V(p) for p in contorno]
    eje_anterior=None
    ang=r.random()*tau
    arranque=r.random()
    lon=0
    for i,p in enumerate(pts):
        d=(pts[min(len(pts)-1,i+1)]-pts[max(0,i-1)]).xyz.normalized()
        if eje_anterior is None:
            u=d.orthogonal().normalized()
        else:
            u=(eje_anterior-d*d.dot(eje_anterior)).normalized()
            lon+=(p-pts[i-1]).xyz.length
        eje_anterior=u
        v=d.cross(u)
        anillo=[]
        avance=i/(len(pts)-1)
        trenza=.54*avance+.17*sin(4*avance+ang)+.082*sin(10*avance+ang)
        for k in range(lados):
            h=tau*k/lados+ang
            a=h+trenza
            b=h+.035*sin(lon*6+h*6)+.03*cos(h*9-lon*3)
            veta=.72*sin(7*b)+.53*sin(13*b+ang)+.39*sin(23*b+1)+.17*cos(31*b+lon)
            tono=.51+veta*.24+r.uniform(-.06,.06)
            radio=p.w*(1+veta*.104+.062*cos(h*3-2*avance))
            q=p.xyz+(u*cos(a)+v*sin(a))*radio
            anillo.append(m.punto(q,tono,arranque+k/lados*tau*contorno[0][3],lon))
        if i:
            m.une(prev,anillo)
        else:
            m.caras.append(tuple(anillo[::-1]))
        prev=anillo
    m.caras.append(tuple(anillo))

def vara(m,r,p,q,rad,curva=.20,lados=5):
    medio=p.lerp(q,.55)+brote(r)*(q-p).length*curva
    rama(m,r,[(*p,rad),(*medio,rad*.58),(*q,rad*.095)],lados,1)
    return medio

def hoja(m,p,eje,lateral,largo,ancho,tono,fina):
    # Dos caras y pliegue central por hoja, con el borde y el nervio de diferente valor.
    v=eje*largo
    a=lateral*ancho
    punta=p+v
    i=m.punto(p,tono-.105)
    j=m.punto(p+v*.44+a,tono-.06)
    k=m.punto(punta,tono+.12)
    l=m.punto(p+v*.44-a,tono+.03)
    if fina:
        q=p+v*.54+eje.cross(lateral)*ancho*.43
        h=m.punto(q,tono+.13)
        b=m.punto(p+v*.71+a*.72,tono)
        d=m.punto(p+v*.71-a*.72,tono+.09)
        m.caras.extend(((i,j,b,h),(b,k,h),(k,d,h),(h,d,l,i)))
    else:
        m.caras.append((i,j,k,l))

def espiga(m,r,p,q,largo,tono,fina,olivo=True):
    d=(q-p).normalized()
    a=d.orthogonal().normalized()
    b=d.cross(a)
    g=r.random()*tau
    n=5 if fina else 4
    for i in range(n):
        g+=r.uniform(.82,1.46)
        u=(i+.46)/n
        inicio=p.lerp(q,u)
        lateral=a*cos(g)+b*sin(g)
        for s in (-1,1):
            e=(d*r.uniform(.53,.94)+lateral*(s*(.96-u*.55))+brote(r)*.16).normalized()
            la=(d.cross(lateral)+brote(r)*.62).normalized()
            long=largo*r.uniform(.74,1.28)
            rad=r.uniform(.132,.195) if olivo else r.uniform(.21,.31)
            hoja(m,inicio,e,la,long,rad*long,tono+r.uniform(-.1,.16)+u*.105,fina)
    hoja(m,q,d,a,largo,.17*largo,tono+.17,fina)

def copa(hojas,leno,r,centro,tam,detalle):
    centro=V(centro)
    sol=V((-.68,-.25,.69))
    for i in range(21 if detalle else 10):
        # Cada abanico crece a partir de la misma rama. Brotes colgantes en la falda de la copa.
        d=brote(r)
        d.z*=.83
        p=centro+d*tam*r.uniform(.45,.82)
        b=vara(leno,r,centro,p,.021*tam,.14)
        claridad=.245+d.dot(sol)*.145+r.uniform(-.08,.075)
        for j in range(7 if detalle else 4):
            k=brote(r)
            h=(d*.69+k*.82+Z*.12).normalized()
            inicio=p.lerp(b,r.uniform(.04,.89))
            q=inicio+h*r.uniform(.26,.51)*tam
            if detalle:
                vara(leno,r,inicio,q,.008*tam,.024,3)
            t=claridad+.135*h.dot(sol)+r.uniform(-.05,.07)
            espiga(hojas,r,inicio,q,r.uniform(.14,.20) if detalle else .32,t,detalle)

def olivo(mt,detalle=True):
    r=Random(79)
    m=Malla("tono","anillo","altura")
    leno=Malla("tono","anillo","altura")
    hojas=Malla()
    c=coleccion("Olivo viejo · Raíz, cruz y copa" if detalle else "Acebuche · Ladera")
    def tronco(pts,grosor=21):
        rama(m,r,pts,grosor if detalle else max(6,grosor//2),4 if detalle else 2)
    # Raíz tabular, cuello angosto y una cruz descentrada. Las hebras pasan de raíz a rama.
    tronco([(0,0,-.46,.64),(.03,0,.10,.51),(-.065,.025,.48,.385),(-.105,.02,.89,.33),
        (-.22,-.01,1.25,.36),(-.31,0,1.57,.31),(-.355,.035,1.81,.36),(-.28,.09,2.03,.32),(-.085,.18,2.30,.213),(.09,.17,2.61,.16)],65)
    for i in range(10):
        a=i*tau/10+r.uniform(-.22,.22)
        e=polar(a)
        la=Z.cross(e)
        l=r.uniform(1.19,1.95)
        z=r.uniform(.86,1.38)
        puntos=[(*(-.21*V((1,0,0))+e*.18+Z*z),.113),(*(e*.224-la*.058+Z*.68-V((.09,0,0))),.175),
            (*(e*.478+Z*.255),.19),(*(e*.74+la*.08+Z*.12),.136),
            (*(e*(l*.70)+la*.12+Z*.055),.083),(*(e*(l*.85)-la*.06-Z*.112),.05),(*(e*l-Z*.59),.012)]
        tronco(puntos,17)
        p=V(puntos[4][:3])
        tronco([(*p,.056),(*(p+e*.26+la*.265-Z*.08),.028),(*(p+e*.38+la*.51-Z*.39),.003)],9)
    # Ramas compuestas a mano, vistas desde el camino en la dirección +Y.
    ramas=[
      [(-.25,0,1.54,.228),(-.52,-.045,1.99,.247),(-.91,-.04,2.31,.20),(-1.25,-.12,2.51,.161),(-1.5,-.21,2.79,.116),(-1.94,-.17,3.08,.092),(-2.35,-.32,3.32,.046),(-2.82,-.45,3.6,.017)],
      [(-1.26,-.12,2.52,.115),(-1.57,-.10,2.66,.096),(-1.98,-.26,2.58,.069),(-2.33,-.35,2.66,.05),(-2.79,-.43,2.61,.028),(-3.17,-.52,2.8,.01)],
      [(-1.38,-.18,2.65,.12),(-1.46,-.3,3.1,.098),(-1.65,-.35,3.51,.069),(-1.52,-.63,3.96,.024)],
      [(-.87,-.05,2.27,.128),(-1.21,.28,2.78,.089),(-1.28,.72,3.22,.057),(-1.74,1.16,3.48,.022)],
      [(-.33,.09,1.81,.254),(-.003,.14,2.21,.215),(.24,.06,2.54,.195),(.61,-.03,2.82,.144),(1.05,.05,2.91,.12),(1.4,-.22,3.23,.077),(1.74,-.24,3.66,.021)],
      [(.17,.11,2.4,.164),(.4,.04,2.93,.142),(.46,-.16,3.32,.126),(.83,-.27,3.74,.085),(.92,-.54,4.38,.036)],
      [(.52,-.02,2.77,.136),(.97,-.25,2.76,.107),(1.34,-.42,2.63,.081),(1.8,-.64,2.74,.063),(2.27,-.91,2.69,.026),(2.58,-1,2.82,.01)],
      [(1.32,-.43,2.63,.074),(1.59,-.69,2.53,.066),(1.74,-.96,2.29,.045),(2.04,-1.22,2.08,.013)],
      [(-.34,.02,1.90,.18),(-.54,.32,2.49,.16),(-.45,.47,2.97,.13),(-.74,.5,3.43,.105),(-.88,.58,4.17,.033)],
      [(-.56,.33,2.51,.106),(-.36,.65,2.79,.094),(-.13,1.05,3.06,.062),(-.22,1.69,3.48,.02)],
      [(-.18,.08,2.02,.154),(.01,-.33,2.45,.14),(.19,-.61,2.87,.097),(.21,-1.15,3.2,.061),(-.02,-1.78,3.28,.034)],
      [(-.73,-.04,2.19,.121),(-.97,-.51,2.52,.088),(-1.29,-.95,2.94,.066),(-1.61,-1.49,3.04,.025)],
      [(.1,.14,2.36,.143),(.63,.53,2.61,.11),(1.27,.86,2.57,.079),(1.81,1.12,2.78,.046),(2.5,1.23,3.21,.021)],
      [(-1.21,.29,2.78,.07),(-1.64,.91,2.65,.058),(-2.09,1.33,2.56,.034),(-2.27,1.78,2.34,.012)],
      [(.01,.19,2.45,.121),(.45,.62,2.86,.083),(.68,1.26,3.31,.043),(1.21,1.62,3.76,.021)]]
    for i,pts in enumerate(ramas):
        tronco(pts,28 if i in (0,4,8) else 15)
        copa(hojas,leno,r,pts[-1][:3],r.uniform(.68,.98),detalle)
        for k in range(2 if i in (0,4,6,8,10) else 1):
            p=V(pts[-2-k][:3])
            e=(brote(r)+Z*.52).normalized()
            q=p+e*r.uniform(.57,1.13)
            q.z=max(2.41,q.z)
            b=vara(leno,r,p,q,pts[-2-k][3]*.74,.19,7)
            copa(hojas,leno,r,q,r.uniform(.58,.95),detalle)
            for j in range(3):
                vara(leno,r,b,b+brote(r)*.26,.011,.15)
    o=m.crear("Cruz y raíces",c,mt["tronco"],suave=True)
    if detalle:
        T.linea(o,"Castaño",.008,.79)
    leno.crear("Ramaje fino",c,mt["tronco"],suave=True)
    hojas.crear("Hojas lanceoladas",c,mt["Olivo"])
    if detalle:
        c.asset_mark()
        c.asset_data.description="Olivo de tronco nudoso, con follaje geométrico. El origen se sitúa en el cuello de la raíz."
    return c

def plantar(c,modelo,n,x,y,escala=1,giro=0,z=None):
    if z is None:
        z=cota(x,y)
    o=objeto(n,None,c,(x,y,z))
    o.instance_type="COLLECTION"
    o.instance_collection=modelo
    o.empty_display_size=min(.24,escala*.45)
    o.scale=(escala,)*3
    o.rotation_euler.z=giro
    return o

def lentisco(mt,seed,detalle):
    r=Random(seed)
    c=coleccion("Lentisco %d"%seed)
    m=Malla("tono","anillo","altura")
    hojas=Malla()
    n=(6,10,15)[detalle]
    rama(m,r,[(0,0,-.23,.112),(.03,.01,.14,.068),(-.04,.02,.31,.055),(.10,0,.51,.021)],9)
    for j in range(n):
        a=j*2.4+r.uniform(-.3,.3)
        e=polar(a,r.uniform(.62,1.61)).normalized()
        p=V((.012,0,r.uniform(-.042,.16)))
        q=p+e*r.uniform(.61,1.06)
        ctr=vara(m,r,p,q,.031,.15)
        for k in range((4,6,8)[detalle]):
            v=(e+brote(r)*1.23+Z*.11).normalized()
            inicio=q.lerp(ctr,r.uniform(0,.93))
            fin=inicio+v*r.uniform(.14,.33)
            valor=.12+(fin.z-.32)*.37-v.x*.078+r.uniform(-.08,.13)
            if detalle:
                vara(m,r,inicio,fin,.0095,.084,4)
            espiga(hojas,r,inicio,fin,(.236,.139,.098)[detalle],valor,detalle==2,False)
            if detalle==2:
                for s in (-1,1):
                    u=fin+polar(a+s*.92,r.uniform(.42,1.44))*.15
                    espiga(hojas,r,fin,u,.081,valor+.03,False,False)
        if j%3==0:
            vara(m,r,ctr,ctr+brote(r)*.29,.0095,.21,4)
    m.crear("Leña menuda",c,mt["tronco"],suave=True)
    hojas.crear("Hoja de lentisco",c,mt["Mata"])
    if detalle==2 and seed==41:
        c.asset_mark()
        c.asset_data.description="Arbusto de primer término, con ramas y hojas independientes."
    return c

def mata(mt,seed,fina):
    m=Malla()
    r=Random(seed)
    n=r.randint(47,81) if fina else 27
    for k in range(n):
        a=r.random()*tau
        d=polar(a)
        v=polar(a+1.57)
        l=r.uniform(.42,1.03)
        ap=r.uniform(.04,.84)
        p=V((r.gauss(0,.128),r.gauss(0,.124),-.124))+d*ap*.19
        w=r.uniform(.005,.017) if fina else r.uniform(.017,.035)
        alto=l*(1.15-ap*.61)
        o=r.uniform(-.1,.12)
        sw=r.uniform(-.61,.61)
        tono=r.uniform(-.13,.31)
        tallo=(k%9==0 and fina)
        if tallo:
            alto*=1.32
            w=.008
        for j,t in enumerate([0,.21,.50,.79,1] if fina else [0,.51,1]):
            centro=p+d*(l*ap*(t*.33+t*t*.67))+v*(o*t*t)+Z*(alto*(1.32*t-.32*t*t)-ap*t**3*.128)
            la=(v+d*sw*t)*w*(1.03-t**1.9)
            col=tono+.06+t*.63
            i=m.punto(centro-la,col-.041)
            h=m.punto(centro+la,col+.035)
            if j:
                m.caras.append((i-2,h-2,h,i))
        if tallo:
            q=centro+d*.059+Z*.125
            hoja(m,centro,(q-centro).normalized(),v,.14,.012,col,False)
            for f in range(4):
                hoja(m,centro.lerp(q,f/5),(Z+d*.47+v*.23*(-1)**f).normalized(),v,.109,.011,col-.053,False)
    o=m.crear("Espigas" if fina else "Esparto lejano",coleccion("Macolla %d"%seed),mt["Esparto"])
    if seed==10:
        o.asset_mark()
        o.asset_data.description="Esparto seco con espigas y hojas de perfil curvo."
    return o.data

def flora(c,mt):
    r=Random(88)
    cerca=coleccion("04   Lentiscos",c)
    pasto=coleccion("05   Esparto y espigas",c)
    lejos=coleccion("06   Vegetación de la cuenca",c)
    arboles=coleccion("07   Acebuches",c)
    modelo=olivo(mt,False)
    for x,y,s in [(1.30,39.3,.39),(-2.5,44,.31),(11.84,45.3,.28),(12.45,54,.22),
                  (1.1,59,.23),(-4.65,90,.80),(22,99,.5),(-7.5,104,.53),(-4.26,120,.45),
                  (29,122,.48),(21.76,132,.37),(14,159,.32),(-4.4,161,.52),(36,166,.47)]:
        plantar(arboles,modelo,"Acebuche",x,y,s,r.uniform(0,tau))
    altas=[lentisco(mt,k,2) for k in (41,42,43)]
    bajas=[lentisco(mt,k,1) for k in (27,28,29)]
    pequenas=[lentisco(mt,k,0) for k in (17,18,19,20)]
    for x,y,s in [(-2.13,4.18,.54),(-1.86,4.48,.32),(2.15,6.35,.39),(3.94,6.24,.65),(5.38,11.56,.73),(-1.9,15.5,.78),
             (-2.9,16.31,1.06),(2.8,19.3,.78),(-1.72,20,.38),(2.32,34.78,.82),(3.24,36.44,.67),
             (7.87,34.4,.55),(7.28,37.9,.81),(8.48,36.35,.86),(2.6,43.1,1.36),(9.58,40.45,1.17),
             (7.1,41.6,.54),(-1.7,41.8,.51),(-1.22,37.73,1.03),(17,74,1.25),(6.5,75.4,1.0),(-1.6,78,1.93)]:
        plantar(cerca,r.choice(altas),"Lentisco de primer plano",x,y,s,r.random()*tau)
    for ini,fin,ext,cant,tam in [(-3,42,12,107,1.1),(42,89,14,142,1.23),(89,205,38,450,2.42),(205,302,66,270,3.1)]:
        for i in range(cant):
            y=r.uniform(ini,fin)
            x=eje(y)+r.choice((-1,1))*(ancho(y)+r.uniform(.36,ext))
            s=r.uniform(.31,1)*min(tam,borde(x,y)*1.12)
            if y<12 or 30<y<39:
                s*=.57
            if 7<y<13 and abs(x)<5 or 30<y<39 and abs(x-5)<4:
                continue
            if y>58:
                s*=.6 if abs(x-eje(y))<9 else .8
                if i%3==0 or y<105 and borde(x,y)<2:
                    continue
            if y<21 and abs(x)<4:
                continue
            plantar(lejos,r.choice(bajas if y<74 else pequenas),"Matorral",x,y,s,r.uniform(0,tau))
    modelos=[mata(mt,i,i<15) for i in range(10,20)]
    def manojo(x,y,s):
        d=r.choice(modelos[:5] if y<47 else modelos[5:])
        o=objeto("Paja del camino",d,pasto,(x,y,cota(x,y)-.008))
        o.rotation_euler.z=tau*r.random()
        o.scale=(s*r.uniform(.92,1.56),s,s*r.uniform(.75,1.14))
    for x,y,s in [(-2.14,5.21,.49),(-1.84,5.74,.54),(-2.31,6.49,.44),(-2.56,7.72,.64),
       (-1.19,7.55,.37),(-1.61,7.55,.41),(-1.83,8.61,.51),(-.45,8.96,.27),(2.38,7.76,.47),
       (1.67,5.80,.37),(1.84,5.28,.46),(2.24,4.85,.46),(2.01,4.04,.64),(2.18,8.25,.28),
       (2.84,34.48,.52),(7.1,35.4,.38),(6.76,35.1,.34),(7.60,34.35,.26),(1.06,4.37,.14),(1.5,4.45,.37),(1.73,4.49,.27),
       (1.89,4.38,.35),(2.02,4.26,.32),(2.16,4.35,.49),(1.78,4.22,.33),(-2.16,4.34,.51),
       (-2.56,6.71,.49),(-1.47,7.46,.44),(-1.69,6.88,.43),(-1.88,7.02,.54),(-2.52,7.48,.61)]:
        manojo(x,y,s)
    for a,b,n,ext,esc in [(-2,22,640,4,.41),(22,50,671,5,.43),(50,103,810,9,.52),(103,145,370,18,.85)]:
        for i in range(n):
            y=r.uniform(a,b)
            d=r.random()**2*ext-.14
            s=r.uniform(.24,1)*esc
            if d<.21:
                s*=.59
            x=eje(y)+r.choice((-1,1))*(ancho(y)+d)
            manojo(x,y,s)
            if r.random()<.35:
                manojo(x+r.uniform(-s,s),y+r.uniform(-s,s),s*.58)


def cornisas(base):
    """Tomillo y matorral en las plataformas superiores. Cada pie se apoya por intersección vertical."""
    from mathutils.bvhtree import BVHTree
    c=coleccion("09   Vegetación de cornisa",base)
    r=Random(16)
    mt=[bpy.data.collections["Lentisco "+str(i)] for i in (27,28,29)]
    mes=[o.data for o in bpy.data.collections["05   Esparto y espigas"].objects][:12]
    for o in bpy.data.collections["03   Escarpes"].objects:
        me=o.data
        b=BVHTree.FromPolygons([v.co for v in me.vertices],[p.vertices[:] for p in me.polygons])
        x1,y1,z1=o.bound_box[0]
        x2,y2,z2=o.bound_box[6]
        tam=.55 if z2<5 else .98
        for j in range(176):
            x,y=r.uniform(x1,x2),r.uniform(y1,y2)
            p,d,_,_=b.ray_cast((x,y,z2+1),(0,0,-1))
            if not p or d.z<.71 or p.z<cota(x,y)+.04:
                continue
            if r.random()<.18:
                plantar(c,r.choice(mt),"Lentisco de cornisa",x,y,r.uniform(.34,1.32)*tam,r.random()*tau,p.z-.04*tam)
            else:
                o1=objeto("Hierba de cornisa",r.choice(mes),c,(x,y,p.z-.023*tam))
                o1.scale=(r.uniform(.26,.72)*tam,)*3
                o1.rotation_euler.z=tau*r.random()

