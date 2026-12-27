"""Templo en tiempo de Jesús. En planta un codo de trabajo equivale a 0,50 m."""
from taller import *
from recinto import marco,columna

def portada():
    anterior=bpy.data.objects["Sala y portada · cuatro columnas"]
    c=anterior.users_collection[0]
    a=Pieza()
    for s in (-1,1):
        a.bloque(s*11.34,3.55,0,12.80,6.73,30.4,"Mármol")
        a.bloque(s*9.085,21.35,0,8.17,33.35,30.4,"Mármol")
        a.bloque(s*4.47,5.46,0,.94,1.59,16.18,"Lámina")
    a.bloque(0,3.56,16.18,9.91,6.78,14.22,"Mármol")
    a.bloque(0,6.83,16.18,10,.37,14.22,"Lámina")
    a.bloque(0,37.29,0,10,1.47,30.4,"Mármol")
    a.bloque(0,3.34,0,9.98,6.18,.21,"Oro")
    marco(a,0,4.33,.2,8.0,15.85,True,True)
    marco(a,0,-.10,0,9.90,16.14,True,True)
    for s in (-1,1):
        for j in range(5):
            y=9.65+j*6.44
            a.bloque(s*13.32,y,0,.65,1.84,29.98,"Alabastro")
            a.bloque(s*13.44,y,28.64,.95,2.16,1.36,"Oro")
            for t in (-1,1):
                a.bloque(s*13.51,y+t*.91,.28,.22,.15,28.47,"Arena")
            a.bloque(s*13.51,y,0,.58,2.05,.77,"Alabastro")
        for x in (8.99,15.79):
            columna(a,x*s,-.23,0,30.04,1.28,True,x>10)
            columna(a,x*s,6.65,0,30.04,1.08,True,x>10)
        for x in (6.30,11.72):
            columna(a,x*s,38.03,0,30.04,.86,True,x>10)
    pos=anterior.location.copy()
    bpy.data.objects.remove(anterior,do_unlink=True)
    a.montar("Sala y portada · cuatro columnas",c,pos,0,.029)

def candelabro(s):
    a=Pieza()
    m="Oro fino"
    a.torno(0,0,0,[(0,.39),(.06,.39),(.09,.34),(.14,.34),(.16,.28),(.21,.28),(.24,.22),(.27,.21),(.34,.11),(.4,.081),(.45,.098),(.51,.056),(1.85,.034)],m,8)
    for j in range(8):
        ang=tau*(j+.5)/8
        a.bola(.351*cos(ang),.351*sin(ang),.057,.026,"Latón")
    for k in [1,2,3]:
        r=.302*k
        z=1.59-r
        a.bola(0,0,z,.097,m)
        for i in [-1,1]:
            a.tubo([(i*r*sin(u*pi/48),0,z+r*(1-cos(u*pi/48))) for u in range(25)]+[(i*r,0,1.846)],.032,m,12)
            for u in [.47,.71,.94]:
                ang=u*pi/2
                a.bola(i*r*sin(ang),0,z+r*(1-cos(ang)),.052,m)
    for k in range(-3,4):
        x=.302*k
        for h in ([.49,1.32,1.56,1.72] if k==0 else [1.72]):
            a.torno(x,0,h,[(-.06,.038),(-.025,.066),(0,.072),(.044,.045),(.06,.045)],m)
        for j in range(6):
            u=tau*j/6
            a.torno(x+.049*cos(u),.049*sin(u),1.786,[(0,.012),(.055,.038),(.096,.009)],m,7)
        a.torno(x,0,1.81,[(.01,.052),(.084,.079),(.117,.112),(.144,.111),(.162,.081)],m)
        a.torno(x,0,1.97,[(0,.081),(.018,.055)],"Ascuas")
        a.llama(x,0,1.978,.172+sin(k*11)*.025,.177,(-1)**k)
    s.poner(a,"Candelabro · siete lámparas",(-2.42,12.58,0),-.53,.0035)
    s.luz((-2.42,12.53,2.19),126,.32,"Teja miel","Aceite del candelabro",False)

def panes(s):
    a=Pieza()
    m="Oro fino"
    for i in (-1,1):
        for j in (-1,1):
            x=i*.199
            y=j*.448
            a.torno(x,y,0,[(0,.046),(.049,.043),(.084,.029),(.52,.029),(.54,.042),(.62,.031),(.67,.034)],m,10)
            a.tubo([(x+i*.064+.034*cos(jj*tau/16),y,.61+.034*sin(jj*tau/16)) for jj in range(17)],.011,m)
    a.bloque(0,0,.63,.49,.99,.10,"Lámina")
    for z in [.626,.728]:
        a.bloque(0,0,z,.516,1.015,.022,m)
    s.poner(a,"Mesa del pan de la Presencia",(2.36,12.58,0),-1.22,.003)
    for i in (-1,1):
        a=Pieza()
        for j in range(6):
            a.torno(0,i*.227,.75+j*.063,[(0,.167),(.019,.201),(.044,.206),(.065,.185),(.069,.095)],"Miga",28,.021)
        a.torno(0,i*.227,1.131,[(0,.058),(.04,.073),(.053,.089)],m)
        for j in range(7):
            a.bola(.045*cos(j),i*.227+.045*sin(j),1.19,.016,"Marfil")
        s.poner(a,"Seis panes e incienso · "+("A" if i<0 else "B"),(2.36,12.58,0),-1.22,.0027)
    s.luz((2,12.1,2.61),75,1,"Luz de vela","Rebote de la mesa")

def incienso(s):
    a=Pieza()
    m="Oro fino"
    for z,w,h,b in [(0,.54,.06,"Latón"),(.06,.508,.077,m),(.13,.462,.74,"Lámina"),(.87,.51,.04,m),(.91,.5,.05,"Latón"),(.96,.528,.04,m)]:
        a.bloque(0,0,z,w,w,h,b)
    for i in (-1,1):
        for j in (-1,1):
            a.bloque(.207*i,.207*j,.127,.055,.055,.74,m)
            a.torno(.211*i,.211*j,.974,[(0,.052),(.06,.047),(.124,.025),(.164,.009)],m)
        a.tubo([(.253*i,.04*cos(j*tau/16),.788+.046*sin(j*tau/16)) for j in range(17)],.012,m)
        for z in [.18,.82]:
            a.bloque(0,.231*i,z,.4,.016,.02,m)
            a.bloque(.231*i,0,z,.016,.4,.02,m)
        for y in [-.239,.239]:
            a.prisma([(-.096,.496),(0,.304),(.096,.496),(0,.69)],y-.007,y+.007,"Latón")
            a.prisma([(-.075,.496),(0,.344),(.075,.496),(0,.65)],y-.01,y+.01,m)
    a.torno(0,0,.996,[(0,.18),(.035,.162)],"Latón")
    r=Random(18)
    for j in range(41):
        u=r.random()*tau
        d=r.random()*.136
        a.bola(d*cos(u),d*sin(u),1.04,r.uniform(.012,.035),"Ascuas" if j%3 else "Nogal",7)
    s.poner(a,"Altar del incienso · cuatro cuernos",(0,15.9,0),l=.002)
    s.humo(0,15.9,1.065,.83)
    s.luz((0,15.9,1.28),23,.28,"Naranja rana","Ascua bajo el incienso",False,3.4)

def tapiz(s):
    # Dos mitades con la misma costura ondulada. El bordado sigue los pliegues reales.
    a=Pieza()
    control=objeto("Velo · control de rasgado",None,s.col,s.loc((0,19.8,.33)))
    control.empty_display_type='CIRCLE'
    control.empty_display_size=.39
    control["Rasgado"]=0.
    control.id_properties_ui("Rasgado").update(min=0.,max=1.,default=0.,description="0 intacto · 1 rasgado de arriba abajo")
    def tela(x,z):
        return 20+.119*cos(12.56637*x+.19*sin(z*1.1))+.042*cos(25.1327*x+.56)+.025*sin(x*5+z*.66)
    for i in (-1,1):
        a=Pieza()
        xs=[j/32 for j in range(161)]
        zs=sorted(set([0,.07,.12,.16,.24,.29,.51,.56,.63,.68,.71,.78,.83,.87,.92,1,1.07]+[i*.25 for i in range(5,120)]+[29.92]))
        for k in range(len(zs)-1):
            z0,z1=zs[k:k+2]
            for j in range(160):
                u,v=xs[j:j+2]
                x=(u+v)/2
                z=(z0+z1)/2
                e=min(5-x,z,29.92-z)
                mat="Velo"
                if e<.13 or .23<e<.29 or .55<e<.63 or .78<e<.83:
                    mat="Bordado"
                elif e<.56:
                    mat="Carmesí"
                elif e<.91 or x<.109:
                    mat="Azul"
                a.caras([(i*xx,tela(i*xx,h),h) for xx,h in [(u,z0),(v,z0),(v,z1),(u,z1)]],[(0,1,2,3) if i>0 else (3,2,1,0)],mat)
        # Curvas muestreadas a lo largo de la urdimbre.
        def trazo(pts,r=.017,m="Bordado"):
            v=[]
            for (x,z),(xx,zz) in zip(pts,pts[1:]):
                n=max(1,round(abs(xx-x)*56))
                for j in range(n):
                    u=i*(x+(xx-x)*j/n)
                    h=z+(zz-z)*j/n
                    v.append((u,tela(u,h)-r*.70-.004,h))
            u,h=pts[-1]
            v.append((i*u,tela(i*u,h)-r*.70-.004,h))
            a.tubo(v,r,m,5)
        def diam(x,z,r,h):
            trazo([(x-r,z),(x,z-h),(x+r,z),(x,z+h),(x-r,z)],.016)
        for k in range(47):
            z=1.03+k*.61
            diam(4.57,z,.135,.29)
            diam(4.57,z,.048,.085)
        for k in range(8):
            diam(.29+k*.504,.408,.24,.111)
        for k in range(19):
            z=1.39+k*1.46
            for j in range(3):
                x=.56+1.36*j+.37*(k%2)
                if x<3.93:
                    diam(x,z,.067,.136)
                    trazo([(x-.142,z),(x+.142,z)],.012)
        # Querubines bordados de perfil, con dos alas extendidas.
        for z in (3.47,10.97,18.47,25.97):
            x=1.39
            trazo([(x+.25*cos(j*tau/30),z+.31*sin(j*tau/30)) for j in range(31)],.034)
            trazo([(1.15,z+.22),(1.32,z+.11),(1.28,z-.048),(1.21,z-.13),(1.32,z-.156)],.031)
            for j in range(8):
                trazo([(1.27+j*.04,z+.255),(1.51+j*.048,z+.17),(1.71+j*.035,z-.24)],.028)
            for j in range(11):
                u=j/10
                trazo([(1.61,z-.34-.07*j),(2.13+.18*u,z+.13-.09*j),(2.57+.23*u,z+.15-.09*j),(3.21+.5*u,z+.29-.12*j),(3.88-.15*u,z+1.12-.184*j),(3.24+.33*u,z+.15-.118*j)],.033)
            for j in range(7):
                trazo([(1.81,z-.37-j*.115),(2.24,z-.84-j*.084),(2.89,z-1.05-j*.081),(3.25-.1*j,z-.91-j*.136)],.024)
            for j in range(6):
                trazo([(1.31+.092*j,z-.31),(1.13+.128*j,z-.87),(1.32+.22*j,z-1.34),(1.15+.26*j,z-1.73)],.038)
            for j in range(5):
                trazo([(1.45,z-.48-.11*j),(.9,z-.66-.094*j),(.41,z-.13-.11*j),(.29,z+.14-.104*j)],.032)
            for j in range(6):
                u=tau*j/6
                trazo([(1.67+(.28+.28*cos(b*tau/24))*cos(u)+.111*sin(b*tau/24)*sin(u),
                        z+2.19+(.36+.36*cos(b*tau/24))*sin(u)-.151*sin(b*tau/24)*cos(u)) for b in range(25)],.021)
        for j in range(80):
            x=i*(j+.5)/16
            a.torno(x,tela(x,.05),.007,[(0,.022),(.082,.012)],"Bordado",6)
        o=s.poner(a,"Velo · "+("norte" if i>0 else "sur"),l=0)
        # Origen sobre el eje de la nave. El control permite separar el velo en otra toma.
        o.shape_key_add(name="Base")
        for j in range(6):
            clave=o.shape_key_add(name="Rasgado · tramo %d"%(j+1),from_mix=False)
            clave.value=0
            for v in clave.data:
                x,y,z=v.co
                f=max(0,1-abs((29.91-z)*5/29.91-j))
                if f>0:
                    v.co.x+=i*f*(1-abs(x)/5)**2*(.74+1.42*z/30+.113*sin(z*2.6)+.027*cos(z*23))
                    v.co.y+=f*.19*sin(z*1.13+x)*(1-abs(x)/5)
            dr=clave.driver_add("value").driver
            var=dr.variables.new()
            var.name="apertura"
            var.targets[0].id=control
            var.targets[0].data_path='["Rasgado"]'
            dr.expression="min(1,max(0,apertura*6-%d))"%j
        o.active_shape_key_index=0
        o.show_only_shape_key=False


def paño(a,w,h):
    a.bloque(0,0,0,w,.058,h,"Lámina")
    for j in range(2):
        d=.095+j*.075
        for u in (-1,1):
            a.bloque(u*(w/2-d),-.033,d,.046,.061,h-2*d,"Latón" if j else "Oro fino")
            a.bloque(0,-.037,h/2+u*(h/2-d),w-d*2,.064,.05,"Latón" if j else "Oro fino")
    m="Latón"
    # Palmera y flores abiertas labradas.
    a.tubo([(0,-.061,.52),(0,-.063,h*.64)],.062,m)
    for j in range(11):
        z=.7+j*.223
        a.torno(0,-.065,z,[(0,.06),(.083,.091),(.137,.067)],"Bordado",9)
    for u in (-1,1):
        for j in range(6):
            anch=.28+.17*j
            dz=1.54-.36*j
            v=[(u*anch*k/12,-.07,h*.62+dz*k/12+.32*sin(k*pi/12)) for k in range(13)]
            a.tubo(v,.033,m)
            for k in range(3,12):
                x,y,z=v[k]
                a.tubo([(x,y,z),(x+u*.116,y,z-.13),(x+u*.145,y,z-.267+j*.018)],.028,m)
        for j in range(2):
            x=u*(.64+.22*j)
            a.tubo([(u*.28,-.081,.41),(x,-.08,.72),(x,-.08,1.25+j*.41)],.026,m)
            for k in range(6):
                b=k*tau/6
                a.tubo([(x,-.076,1.33+j*.41),(x+.156*cos(b),-.086,1.33+j*.41+.18*sin(b))],.049,m,6)
            a.bola(x,-.101,1.33+j*.41,.088,"Bordado")

def carpinteria(s):
    a=Pieza()
    a.bloque(0,14.91,-.138,10.02,30.28,.138,"Losa pulida")
    a.bloque(0,14.905,29.89,10.27,30.31,.24,"Nogal")
    a.bloque(0,29.94,0,10.06,.12,29.91,"Lámina")
    for i in range(13):
        a.bloque(0,2.5*i,29.51,10,.3,.4,"Roble")
    for u in (-1,1):
        a.bloque(3.25*u,1.84,.016,.203,4,15.86,"Lámina")
        for k in range(6):
            a.bloque(3.106*u,1.84,.15+k*2.59,.091,3.76,2.49,"Latón")
            a.bloque(3.04*u,1.84,.27+k*2.59,.054,3.49,2.25,"Lámina")
        for j in [1.05,3.74]:
            a.bloque(j*u,15,.001,.054,29.9,.006,"Latón")
            a.bloque((j+.08)*u,15,.001,.014,29.9,.006,"Lámina")
        a.bloque(4.98*u,15,0,.16,30,29.9,"Nogal")
        for z,w,h,m in [(0,.47,.112,"Latón"),(.11,.31,.99,"Roble"),(1.10,.43,.102,"Lámina"),(1.20,.47,.04,"Oro fino"),(6.53,.46,.15,"Oro fino"),(6.68,.37,.37,"Latón"),(7.05,.49,.09,"Oro fino"),(7.14,.24,22.68,"Piedra")]:
            a.bloque(u*4.97,15,z,w,30,h,m)
        for j in range(23):
            y=.68+1.284*j
            a.bloque(u*4.79,y,.187,.066,1.19,.84,"Talla")
            a.bloque(u*4.744,y,.238,.061,1.079,.74,"Roble")
        for j in range(9):
            y=(j+.5)*10/3
            if j<6:
                b=Pieza()
                paño(b,3.31,5.32)
                a.sumar(b,(u*4.823,y,1.23),-u*pi/2)
            else:
                a.bloque(u*4.855,y,1.23,.16,3.31,5.35,"Lámina")
            for z in [7.63,13.41,19.19,24.97]:
                a.bloque(u*4.77,y,z,.21,1.01,2.93,"Latón")
                a.bloque(u*4.64,y,z+.06,.11,.87,2.82,"Vano de luz" if j<6 else "Nogal")
            a.bloque(u*4.67,y-1.63,.06,.32,.22,29.67,"Latón")
            for z in [.09,1.08,6.35,7.01,13.04,18.8,24.61,29.23]:
                a.bloque(u*4.65,y-1.63,z,.51,.42,.21,"Oro fino")
        for j in range(54):
            y=(j+.5)*.55
            a.prisma([(y-.216,6.88),(y,6.707),(y+.216,6.88),(y,7.03)],4.703*u-.026,4.703*u+.026,"Bordado","x")
    s.poner(a,"Cedro, palmeras, flores y oro",l=.004)
    a=Pieza()
    for j in range(3):
        b=Pieza()
        paño(b,3.29,5.32)
        a.sumar(b,((j-1)*3.32,29.78,1.23))
    for z in (0,1.11,6.45,7.05,12.77,18.55,24.33):
        a.bloque(0,29.655,z,10,.39,.14,"Oro fino")
    a.bloque(0,29.79,.128,10,.2,.99,"Roble")
    s.poner(a,"Revestimiento del Santísimo",l=.005)
    for y in [5,11.67,15]:
        s.rayo((-4.46,y,8.83),(6,-2,-9.1),1.1,1.85)
        s.luz((-3.54,y,7.91),338,.84,"Crema cálida","Vano alto")
    for y in [5,12,17.6]:
        s.luz((3.59,y,5.76),169,1.86,"Luz de vela","Rebote del oro")
    s.luz((0,21.9,4.72),203,1.74,"Luz de vela","Penumbra del Santísimo")
    s.luz((-3.7,26.47,1.13),48,1.31,"Teja miel","Reflejo bajo")
    s.luz((-.65,17.29,3.42),176,1.09,"Crema cálida","Paño bordado")
    s.luz((-2.72,10.52,4.6),154,1.41,"Crema cálida","Rebote del cedro")

def nave(base):
    portada()
    s=Sala(base,"11  Lugar Santo y Lugar Santísimo",(0,30,11.26))
    carpinteria(s)
    tapiz(s)
    candelabro(s)
    panes(s)
    incienso(s)
    s.camara("06  El Lugar Santo",(.32,6.26,1.74),(0,17.9,2.84),21.4,(.82,13.9,0),.016)
    s.camara("07  Las siete lámparas",(-3.85,9.36,1.62),(-.62,15.41,1.62),28,(-.78,15.8,0))
    s.camara("08  Tras el velo",(3.71,20.66,1.64),(-.87,27.3,2.44),22,(.12,24,0))
    s.camara("09  Panes de la Presencia",(2.95,10.42,1.39),(2.38,12.63,.84),40,(1.52,12.6,0))
    s.camara("21  Ante el altar del incienso",(-.921,12.188,1.39),(.526,15.923,1.124),32,(1.068,15.857,0))
    return s

