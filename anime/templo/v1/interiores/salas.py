"""Dependencias de servicio situadas en el perímetro del atrio interior."""
from taller import *

def nicho(a,x,y,z,r,h,dia=True):
    a.bloque(x,y,z,2*r,.085,h,"Día" if dia else "Nogal")
    contorno=[(x+r*cos(i*pi/22),z+h+r*sin(i*pi/22)) for i in range(23)]
    a.prisma(contorno,y-.043,y+.043,"Día" if dia else "Nogal")
    arco(a,x,y-.046,z+h,r,.17,.21,"Sillar")
    for u in [-1,1]:
        a.bloque(x+u*(r+.079),y-.077,z,.17,.27,h,"Sillar")
    a.bloque(x,y-.138,z-.078,2*r+.54,.43,.134,"Marfil")
    if not dia:
        a.llama(x,y-.164,z+.074,.19)
        a.torno(x,y-.164,z,[(0,.09),(.041,.121),(.076,.14)],"Latón")

def pasaje(a,x,y,z,w,h,alto,fondo=.52,abierta=True):
    r=w/2
    boveda(a,x,y,z+h,r,alto-h,fondo,"Piedra")
    for j in (-1,1):
        v=y+j*(fondo/2+.073)
        arco(a,x,v,z+h,r,.24,.22,"Sillar")
        for i in (-1,1):
            a.bloque(x+i*(r+.119),v,z,.247,.26,h,"Sillar")
            a.bloque(x+i*(r+.119),v,z+h-.116,.405,.39,.168,"Marfil")
        if not abierta:
            continue
        xx=x+j*(r-.087)
        for k in range(6):
            a.bloque(xx,y+r*(k+.5)/6,z+.02,.114,r/6-.004,h-.048,"Roble")
        for t0 in [.13,.75,.95]:
            a.bloque(xx,y+r*.48,z+t0*h,.149,r,.122,"Hierro")
            for k in [.1,.86]:
                a.bola(xx-j*.08,y+r*k,z+t0*h+.06,.034,"Latón")
        a.tubo([(xx-j*.141,y+.83*r+.1*cos(b*tau/18),z+h*.44+.1*sin(b*tau/18)) for b in range(19)],.016,"Hierro")

def entrada(a,y,w,h,vano=2.66,hueco=2.79,fondo=.52):
    for i in (-1,1):
        a.bloque(i*(w+vano)/4,y,0,(w-vano)/2,fondo,h,"Piedra")
    pasaje(a,0,y,0,vano,hueco,h,fondo)
    a.bloque(0,y,h-.42,w+.56,fondo+.28,.21,"Sillar")

def cubierta(s,w,f,h,madera=True):
    a=Pieza()
    a.bloque(0,f/2,h,w+.76,f+.89,.34,"Enlosado")
    for u in (-1,1):
        a.bloque(u*(w/2+.13),f/2,h+.27,.28,f+.45,.47,"Muro")
        a.bloque(0,f/2+u*(f/2+.13),h+.27,w+.49,.28,.48,"Muro")
        a.bloque(u*(w/2+.13),f/2,h+.73,.42,f+.49,.106,"Alabastro")
        a.bloque(0,f/2+u*(f/2+.13),h+.74,w+.64,.42,.106,"Alabastro")
    if madera:
        n=round(w/.392)
        for i in range(n):
            a.bloque(w*((i+.5)/n-.5),f/2,h-.115,w/n-.006,f,.119,"Roble" if i%4 else "Talla")
        n=round(f/2.24)
        for j in range(n):
            y=f*(j+.5)/n
            a.bloque(0,y,h-.50,w,.303,.395,"Nogal")
            a.bloque(0,y,h-.52,w,.226,.06,"Talla")
            for i in (-1,1):
                a.palo((i*(w/2-.156),y,h-1.59),(i*(w/2-1.53),y,h-.421),.167,"Roble",8)
    s.poner(a,"Cubierta y viguería",l=.008)

def sala(base,n,p,giro,w,f,h,ventanas=0,madera=True,techo=True):
    s=Sala(base,n,p,giro)
    a=Pieza()
    entrada(a,-.01,w+.51,h)
    a.bloque(0,f/2,-.12,w+.58,f+.53,.12,"Losa")
    a.bloque(0,f,0,w+.51,.51,h,"Piedra")
    for i in (-1,1):
        a.bloque(i*w/2,f/2,0,.51,f,h,"Piedra")
        for z,an,d,m in [(0,.78,.38,"Canto"),(.38,.86,.104,"Marfil"),(h-.96,.82,.19,"Sillar"),(h-.81,.92,.085,"Canto")]:
            a.bloque(i*w/2,f/2,z,an,f,d,m)
            a.bloque(0,f,z,w,an,d,m)
        for j in range(ventanas):
            q=f*(j+.5)/ventanas
            b=Pieza()
            z=h-.59-min(2.67,h*.39)
            nicho(b,0,0,z,.485,1.32)
            a.sumar(b,(i*(w/2-.29),q,0),-i*pi/2)
            if i<0:
                s.luz((i*(w/2-.8),q,z+.48),334,.73,"Bruma azul","Luz de la mañana")
                s.rayo((i*(w/2-.44),q,z+.86),(w*.49,-1.84,-z-1.2),1.05,1.6)
    s.poner(a,"Patio, muros y entrada",l=.009)
    if techo:
        cubierta(s,w,f,h,madera)
    return s

def brasero(s,x,y,z,r=.4):
    a=Pieza()
    a.torno(0,0,0,[(0,.33),(.093,.285),(.385,.23),(.551,.55),(.651,1),(.799,1.03),(.85,.93)],"Hierro",21)
    for i in range(3):
        u=tau*i/3
        a.palo((.86*cos(u),.86*sin(u),0),(.55*cos(u),.55*sin(u),.61),.086,"Hierro")
    a.torno(0,0,.79,[(0,1.046),(.075,1.046),(.164,.95)],"Latón")
    a.torno(0,0,.951,[(0,.88),(.075,.71)],"Ascuas")
    for j in range(13):
        u=tau*j/13
        d=.56*abs(cos(u*4))
        a.llama(d*cos(u),d*sin(u),.96,.95-1.19*d+.24*sin(u*7),.22,(-1)**j)
    o=s.poner(a,"Brasero",(x,y,z),l=.006)
    o.scale=(r,)*3
    s.luz((x,y,z+r*1.32),139,.55,"Naranja rana","Fuego del brasero",False,5)

def consejo(base):
    s=sala(base,"12  Consejo y escribas",(50.84,30,7.26),pi/2,16,14.44,9.4)
    a=Pieza()
    y=6.68
    # Tres bloques de asientos curvos separados por dos escaleras radiales.
    for i in range(6):
        r=2.44+.621*i
        for j in range(3):
            u=j*pi/3+(.066 if j else 0)
            v=(j+1)*pi/3-(.066 if j<2 else 0)
            a.sector(0,y,0,r,.624,.323*(i+1),u,v,"Piedra",8)
            a.sector(0,y,.323*(i+1)-.042,r-.046,.674,.07,u,v,"Marfil",8)
        for j in [1,2]:
            for k in range(2):
                a.sector(0,y,0,r+k*.31,.32,.323*(i+.5+.5*k),j*pi/3-.066,j*pi/3+.066,"Sillar",2)
    a.sector(0,y,0,6.156,1.56,1.967,0,pi,"Losa",44)
    for j in range(10):
        u=pi*j/9
        x=6.938*cos(u)
        v=y+6.938*sin(u)
        pilar(a,x,v,1.96,5.18,.252)
        if j==9:
            continue
        b=Pieza()
        b.bloque(0,0,0,2.65,.56,9.4,"Piedra")
        nicho(b,0,-.327,3.42,.552,1.75)
        for z,d,h,mm in [(1.91,.85,.4,"Canto"),(2.25,.94,.1,"Sillar"),(7.1,1.66,.25,"Marfil"),(7.34,1.55,.42,"Canto"),(7.76,1.89,.21,"Marfil")]:
            b.bloque(0,0,z,2.73,d,h,mm)
        a0=u+pi/18
        if j%3!=0:
            mesa(b,0,-.87,1.96,1.52,.418,.446)
        a.sumar(b,(7.37*cos(a0),y+7.37*sin(a0),0),a0-pi/2)
        if j in [1,3,5,7]:
            s.luz((6.29*cos(a0),y+6.29*sin(a0),5.236),468,.87,"Crema cálida","Claraboya del consejo")
    s.poner(a,"Gradas de piedra y ábside",l=.009)
    a=Pieza()
    a.bloque(0,0,0,1.56,1.23,.112,"Canto")
    a.bloque(0,0,.112,1.27,1.08,.085,"Marfil")
    for z,w,d,h,m in [(.195,.88,.56,.112,"Canto"),(.296,.786,.53,.067,"Marfil"),(.36,.686,.42,.888,"Sillar"),(1.24,.796,.54,.11,"Canto"),(1.34,.89,.64,.071,"Marfil")]:
        a.bloque(0,0,z,w,d,h,m)
    a.bloque(0,-.219,.46,.58,.024,.69,"Canto")
    a.bloque(0,-.24,.49,.522,.028,.634,"Marfil")
    pergamino(a,0,0,1.415)
    s.poner(a,"Estrado central",(0,y+.84,0),l=.006)
    for i in (-1,1):
        a=Pieza()
        mesa(a,0,0,0,2.48,.861,.789)
        for t0 in (-1,1):
            mesa(a,.611*t0,-.84,0,.556,.44,.46)
            a.bloque(.611*t0,-1.041,.45,.556,.097,.523,"Roble")
        pergamino(a,-.49,0,.79,1.22)
        jarra(a,.86,.123,.789,.302,"Latón")
        s.poner(a,"Mesa de los escribas",(i*2.96,3.85,0),i*.295,.005)
        brasero(s,i*5.26,5.81,0,.54)
        s.rayo((i*3.46,12.41,5.14),(-3.4,-6.1,-5.56),1.1,1.64)
    s.luz((-1,6.88,6.51),1242,2,"Luz de vela","Rebote en la piedra",True,13)
    s.luz((1,2.68,4.93),666,1.13,"Crema cálida","Entrada")
    s.camara("10  El consejo",(-.24,.49,3.54),(0,9.53,1.78),15.3,(1.243,6,0))
    return s

def arcadas(a,x,y,z,h,r,n,giro=0):
    b=Pieza()
    for j in range(n+1):
        u=j*2*r
        pilar(b,u,0,z,h,.277)
        if j<n:
            arco(b,u+r,0,z+h,r-.289,.282,.59,"Sillar",19)
            arco(b,u+r,0,z+h,r-.03,.069,.55,"Canto",18)
            boveda(b,u+r,0,z+h,r-.04,r+.162,.413,"Piedra")
    a.sumar(b,(x,y,0),giro)

def tesoro(base):
    s=sala(base,"13  Tesoro y ofrendas",(48.22,54,7.26),pi/2,13,11.49,5.92,0,False)
    a=Pieza()
    for y in [3.41,7.42]:
        arcadas(a,-6.01,y,0,3.79,2,3)
    for i in (-1,1):
        for j in range(3):
            x=i*2.01
            q=3.41+4*j
            b=Pieza()
            arco(b,0,0,3.79,1.71,.28,.465,"Sillar")
            boveda(b,0,0,3.79,1.97,2.13,.32,"Piedra")
            a.sumar(b,(x,q-2,0),pi/2)
    s.poner(a,"Bóvedas y pilares",l=.008)
    r=Random(87)
    for j in [-1,0]:
        a=Pieza()
        estante(a,0,0,0,3.37,.717,2.99,3)
        for fila in range(3):
            for k in range(6):
                jarra(a,(k-2.5)*.486,-.056,.20+fila*.956,r.uniform(.447,.69),r.choice(["Latón","Latón","Greda","Oro fino","Plata"]))
        s.poner(a,"Vasos y utensilios",(j*4.11,10.69,0),l=.004)
    for i in (1,):
        a=Pieza()
        for j in range(4):
            cofre(a,0,j*1.74,0,1.39,.86,.827)
            jarra(a,-.35,j*1.74,.857,.644,"Latón")
        for j in range(2):
            jarra(a,i*1.068,j*1.3,0,.983,"Greda")
        s.poner(a,"Arcas con herrajes",(-i*4.683,2.07,0),l=.006)
        for y in [4.95,9.14]:
            s.lampara(i*3.98,y,3.14,5.86,336)
    a=Pieza()
    escalera(a,0,0,0,1.44,3.32,2.04,12,"Sillar",False)
    a.bloque(0,.53,0,1.44,1.07,2.04,"Piedra")
    a.bloque(0,.88,2.04,1.29,.09,2.17,"Roble")
    for u in [-1,1]:
        a.bloque(.704*u,.89,2.04,.152,.23,2.29,"Sillar")
    a.bloque(0,.88,4.19,1.66,.24,.23,"Marfil")
    for z in [2.32,3.84]:
        a.bloque(0,.812,z,1.32,.054,.088,"Hierro")
    a.bola(.419,.78,3.11,.054,"Latón")
    s.poner(a,"Escala de la cámara",(4.31,10.21,0),l=.011)
    s.lampara(0,5.49,3.26,5.91,382)
    s.luz((0,1.43,3.81),743,1.12,"Bruma azul","Entrada")
    s.luz((.87,8.84,3.28),276,1.35,"Luz de vela","Rebote del tesoro")
    a=Pieza()
    cofre(a,0,0,0,1.439,.734,.728)
    for j in range(29):
        a.torno(r.uniform(-.58,.54),r.uniform(-.281,.257),.746,[(0,.059),(.014*(j%7+1),.059)],"Oro fino",14)
    s.poner(a,"Pesas y metal acuñado",(2.475,5.353,0),-.226,.003)
    s.camara("11  Cámara del tesoro",(-.48,.796,1.75),(.45,7.13,2.21),16.1,(.14,5,0))
    return s


def ofrenda(base):
    s=Sala(base,"14  Arca de la ofrenda",(24.3,-23.2,7.64),-pi/2)
    a=Pieza()
    cofre(a,0,0,0,1.24,.72,.81)
    a.bloque(0,0,.818,1.24,.72,.04,"Latón")
    a.torno(0,0,.858,[(0,.21),(.052,.18),(.09,.105),(.272,.108),(.36,.22),(.38,.241),(.4,.236),(.403,.202),(.278,.074),(.09,.071)],"Latón",28)
    a.torno(0,0,.923,[(0,.083),(.006,.081)],"Hierro")
    for u in (-1,1):
        a.torno(.078*u,-.256,.862,[(0,.022),(.007,.022)],"Latón")
    s.poner(a,"Arca de las ofrendas",(0,.75,0),l=.003)
    for u in (-1,1):
        a=Pieza()
        mesa(a,0,0,0,2.73,.52,.49)
        s.poner(a,"Banco de la galería",(3.93*u,.83,0))
    s.luz((-.28,-.77,2.91),257,.811,"Crema cálida","Rebote del patio")
    s.camara("12  El arca de la ofrenda",(-3.22,-1.95,1.296),(.34,.71,.874),29,(.8,-.38,0))
    return s

def hogar(base):
    s=sala(base,"15  Sala del fuego y lechos",(45.3,-3.45,7.26),pi/2,13.5,12,8.34,0,False)
    a=Pieza()
    # Una bóveda sobre ocho apoyos y un anillo de alcobas.
    for j in range(8):
        u=tau*j/8+pi/8
        x,y=4.1*cos(u),6+4.1*sin(u)
        pilar(a,x,y,0,3.11,.261)
        b=Pieza()
        arco(b,0,0,3.11,1.309,.266,.587,"Marfil")
        boveda(b,0,0,3.11,1.568,1.666,.434,"Piedra")
        q=u+pi/8
        a.sumar(b,(3.788*cos(q),6+3.788*sin(q),0),q+pi/2)
    for j in range(8):
        u=tau*j/8
        b=Pieza()
        nicho(b,0,0,1.22,.366,.837,False)
        if j==6:
            continue
        d=min(6.46/max(.01,abs(cos(u))),5.696/max(.01,abs(sin(u))))
        a.sumar(b,(d*cos(u),6+d*sin(u),0),u-pi/2)
        s.luz(((d-.408)*cos(u),6+(d-.408)*sin(u),1.65),61,.39,"Teja miel","Hornacina",False,3.5)
    a.sector(0,6,4.729,3.71,.623,.257,0,tau,"Canto",64)
    a.sector(0,6,4.757,3.65,.22,.149,0,tau,"Marfil",64)
    for j in range(32):
        vs=[]
        fs=[]
        for k in range(19):
            q=(pi/2-.005)*k/18
            for u in [tau*j/32+pi/8,tau*(j+1)/32+pi/8]:
                vs.append((3.79*cos(u)*cos(q),6+3.79*sin(u)*cos(q),4.78+3.39*sin(q)))
            if k:
                n=k*2
                fs.append((n-2,n,n+1,n-1))
        a.caras(vs,fs,"Piedra")
        if j%4==0:
            a.tubo(vs[0::2],.107,"Sillar")
    s.poner(a,"Cúpula de los dormitorios",l=.006)
    for i in (-1,1):
        for j in range(3):
            a=Pieza()
            mesa(a,0,0,0,1.93,.917,.34,"Nogal")
            a.bloque(0,0,.34,1.92,.91,.128,"Lino",.95)
            a.bloque(-.696,0,.457,.41,.654,.124,"Marfil",.842)
            a.bloque(.362,0,.414,1.19,.951,.095,"Velo" if j%2 else "Roble")
            a.bloque(-.193,0,.49,.068,.952,.025,"Talla")
            s.poner(a,"Lecho con manta",(5.72*i,2.721+3.28*j,0),-i*pi/2,.004)
    a=Pieza()
    a.torno(0,0,.003,[(0,1.368),(.092,1.369),(.18,1.19),(.429,1.19)],"Piedra",24)
    a.sector(0,0,.416,.957,.315,.12,0,tau,"Marfil",24)
    a.torno(0,0,.424,[(0,.95),(.086,.901)],"Ascuas",24)
    r=Random(16)
    for j in range(12):
        q=tau*j/12
        a.palo((.82*cos(q),.82*sin(q),.532),(-.17*cos(q),-.24*sin(q),.838),.107,"Nogal")
    for j in range(39):
        u=tau*j/39
        d=r.uniform(.058,.753)
        a.llama(d*cos(u),d*sin(u),.552,r.uniform(.8,1.87)*(1.12-d),r.uniform(.128,.219),(-1)**j)
    for j in range(37):
        a.bola(r.uniform(-.58,.58),r.uniform(-.48,.48),r.uniform(.68,2.76),r.uniform(.004,.021),"Ascuas",6)
    s.poner(a,"Hogar de piedra",(0,6,0),l=.002)
    s.luz((0,6,1.41),565,.93,"Zorro","Lumbre",False,9.6)
    s.luz((0,6,3.98),254,1.47,"Teja miel","Reflejo de la lumbre",True,9)
    s.luz((0,.805,3.14),118,1.61,"Bruma azul","Luz de la puerta")
    s.camara("13  La sala del fuego",(0,1.64,1.51),(0,7.842,2.18),13.91,(1.69,5.12,0))
    return s

