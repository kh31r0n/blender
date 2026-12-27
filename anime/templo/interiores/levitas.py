"""Instrumentos, bancos de ensayo, vestiduras de lino y arcones."""
from salas import *
def arpa(a,x,y,z,r):
    b=Pieza()
    b.torno(0,0,0,[(0,.242),(.072,.264),(.148,.194)],"Talla")
    b.prisma([(-.166,.075),(.192,.075),(.718,1.202),(.588,1.196)],-.094,.094,"Talla")
    b.tubo([(-.04,0,.1),(-.319,0,1.484),(-.351,0,1.656)],.061,"Latón",12)
    b.tubo([(-.332,0,1.456),(-.218,0,1.538),(-.082,0,1.544),(.04,0,1.493),(.188,0,1.353),(.316,0,1.234),(.449,0,1.168),(.591,0,1.166),(.741,0,1.273)],.074,"Talla",12)
    for j in range(12):
        x1=-.067+j*.052
        x2=-.224+j*.068
        h=1.359+.181*cos((j-1)*pi/9)
        b.palo((x1,-.044,.22+j*.082),(x2,-.044,h),.007,"Bordado",6)
        b.bola(x2,-.069,h,.02)
    for xx,h in [(-.351,1.677),(.731,1.28)]:
        b.bola(xx,0,h,.093,"Oro fino")
    a.sumar(b,(x,y,z),0,r)

def lira(a,x,y,z):
    b=Pieza()
    b.torno(0,0,0,[(0,.076),(.036,.121),(.119,.168),(.218,.18),(.242,.15)],"Talla",18)
    for i in (-1,1):
        b.tubo([(i*u,0,v) for u,v in [(.088,.062),(.18,.093),(.226,.164),(.233,.277),(.167,.502),(.149,.639),(.207,.746)]],.037,"Roble")
        b.bola(i*.207,0,.746,.048,"Latón")
    b.palo((-.236,0,.619),(.236,0,.619),.031,"Talla")
    for i in range(7):
        b.palo(((i-3)*.022,-.171,.16),((i-3)*.041,-.038,.639),.0045,"Bordado",5)
    a.sumar(b,(x,y,z))

def armeros(s):
    for k in range(3):
        a=Pieza()
        estante(a,0,0,0,3.73,.683,2.764,1)
        a.bloque(0,0,.721,3.689,.672,.066,"Roble")
        for j in [-1,1]:
            cofre(a,j*.866,.041,.191,1.57,.547,.476)
        if k==0:
            for j in (-1,0,1):
                arpa(a,j*1.031-.155,0,.781,1.016)
        if k==1:
            a.bloque(0,0,1.556,3.7,.697,.074,"Talla")
            for j in range(5):
                lira(a,(j-2)*.691,0,1.659)
            for j in [-1,1]:
                a.tubo([(j*.787+.6*cos(i*pi/16),0,1.29-.374*sin(i*pi/16)) for i in range(17)],.085,"Lino",11)
                a.bola(j*.787+.6,0,1.29,.14,"Talla")
        if k==2:
            a.bloque(0,0,1.398,3.648,.695,.062,"Roble")
            for j in range(6):
                x=(j-2.5)*.545
                a.torno(x,0,1.515,[(0,.137),(.031,.135),(.11,.062),(.196,.03),(.942,.027),(.973,.06),(1,.059)],"Plata")
                a.palo((x,.103,1.075),(x,-.104,1.075),.059,"Latón")
                for q in [-1,1]:
                    a.palo((x,q*.068,1.075),(x,q*.089,1.075),.248,"Oro fino",24)
        s.poner(a,["Arpas","Liras y cuernos","Trompetas y címbalos"][k],((k-1)*4.382,9.29,0),l=.004)

def tunica(s,x,y,z,m):
    a=Pieza()
    n=64
    niveles=[(0,.284,.187),(.37,.251,.141),(.902,.206,.127),(1.211,.239,.134),(1.354,.279,.116),(1.443,.128,.106)]
    vs=[]
    fs=[]
    for j,(h,w,d) in enumerate(niveles):
        for i in range(n):
            u=tau*i/n
            f=(1+.101*sin(u*13+h*1.9)+.046*cos(u*27))
            vs.append((w*cos(u)*f,d*sin(u)*f,h+.014*sin(u*5)))
            if j:
                k=(j-1)*n+i
                q=(j-1)*n+(i+1)%n
                fs.append((k,q,q+n,k+n))
    a.caras(vs,fs,m)
    for i in (-1,1):
        a.tubo([(i*.199,0,1.291),(i*.317,.032,1.214),(i*.344,-.027,.903),(i*.383,-.057,.807)],.098,m,18)
        a.palo((i*.389,-.057,.781),(i*.384,-.064,.83),.107,"Talla")
        a.palo((i*.113,-.055,1.39),(0,-.154,1.247),.018,"Lino")
        a.palo((i*.243,0,1.32),(0,0,1.514),.019,"Roble")
    a.torno(0,0,.946,[(0,.225),(.042,.225)],"Lino")
    a.tubo([(0,0,1.502),(0,.073,1.584),(0,.011,1.632),(0,-.064,1.578)],.013,"Latón")
    s.poner(a,"Túnica y faja",(x,y,z),l=.004)

def coro(base):
    s=sala(base,"18  Músicos levitas y vestuario",(-49.48,30.31,7.26),-pi/2,18.38,13.42,7.46,3)
    a=Pieza()
    a.bloque(1.225,9.976,0,15.93,.362,7.459,"Piedra")
    a.bloque(-9.001,9.976,0,.38,.362,7.459,"Piedra")
    pasaje(a,-7.779,9.976,0,2.088,2.338,7.46,.362,False)
    for j in range(3):
        x=(j-1)*4.4
        nicho(a,x,9.731,3.726,.589,1.226)
        s.lampara(x,8.291,3.361,7.398,231,.936)
        s.luz((x,9.26,4.803),224,.835,"Crema cálida","Ventana de los levitas")
        s.rayo((x,9.584,4.749),(2.13,-4.784,-5.26),1.163,1.638)
    arcadas(a,-6.6,9.3,0,3.986,2.2,3)
    a.bloque(0,9.032,6.276,13.693,.763,.177,"Sillar")
    s.poner(a,"Fachada interior del coro",l=.008)
    a=Pieza()
    escalera(a,7.641,7.46,0,1.435,6.22,3.01,17,"Sillar",False)
    a.bloque(7.678,8.659,2.789,2.434,2.46,.224,"Losa")
    for j in range(6):
        a.bloque(6.65+j*.402,7.559,3,.071,.079,.954,"Roble")
        a.bloque(6.474,7.539+j*.425,3,.079,.079,.954,"Roble")
    a.bloque(7.682,7.559,3.896,2.426,.113,.117,"Talla")
    a.bloque(6.477,8.654,3.9,.113,2.38,.117,"Talla")
    s.poner(a,"Tribuna y escalera")
    armeros(s)
    a=Pieza()
    for j in range(3):
        r=1.655+j*.698
        h=.381+j*.173
        for i in [-1,1]:
            y=5+i*r
            mesa(a,-1.069,y,0,3.596,.449,h,"Roble")
            a.bloque(-1.069,y+i*.217,h,3.596,.069,.299,"Talla")
        for u,v in [(-1.533,-.152),(.152,1.533)]:
            a.sector(1.09,5,.0,r-.211,.399,h,u,v,"Nogal",17)
            a.sector(1.09,5,h-.046,r-.249,.475,.086,u,v,"Talla",17)
            a.sector(1.09,5,h,r+.188,.083,.279,u,v,"Roble",17)
    s.poner(a,"Bancos de canto",l=.005)
    a=Pieza()
    a.bloque(0,0,0,1.936,3.604,.226,"Nogal")
    for j in range(10):
        a.bloque(0,(j-4.5)*.358,.226,1.974,.354,.084,"Roble")
    arpa(a,-.189,.862,.31,1.25)
    a.bloque(.298,-.594,.31,.43,.56,.465,"Roble")
    s.poner(a,"Tarima y arpa",(-5.033,5,0),l=.005)
    a=Pieza()
    for i in [-1,1]:
        a.bloque(i*3.536,0,0,.151,1.068,2.706,"Roble")
        a.bloque(0,0,1.311+i*1.297,7.113,1.064,.112,"Roble")
    a.bloque(0,.464,0,7.011,.087,2.74,"Nogal")
    a.palo((-3.52,0,2.367),(3.52,0,2.367),.036,"Roble")
    s.poner(a,"Armario de vestiduras",(-1.288,12.55,0))
    for j in range(7):
        tunica(s,-4.074+j*.912,12.507,.78,["Marfil","Marfil","Lino","Marfil","Marfil","Lino","Marfil"][j])
    a=Pieza()
    cofre(a,0,0,0,1.61,.765,.693)
    pergamino(a,.31,.043,.709)
    s.poner(a,"Arca de los levitas",(-2.447,10.793,0),-.171,.005)
    a=Pieza()
    estante(a,0,0,0,3.592,.716,2.58,4)
    for i in range(4):
        for j in range(3):
            for k in range(4):
                a.bloque((j-1)*1.081+.038*sin(i+j+k),-.062,.203+.615*i+.096*k,.806,.421,.095,"Lino" if (i+j+k)%4 else "Marfil",.95)
    s.poner(a,"Lino doblado",(4.463,12.62,0),l=.004)
    s.luz((-2.592,10.691,3.562),351,1.102,"Luz de vela","Luz del vestuario")
    s.luz((2.921,11.309,3.581),248,1.308,"Crema cálida","Luz del vestuario")
    s.luz((0,3.964,4.926),558,1.455,"Crema cálida","Luz de la sala")
    s.camara("17  Músicos levitas",(.158,1.33,2.93),(-.598,7.56,1.865),16.79,(-.252,5,0))
    s.camara("18  Vestuario",(-4.734,10.436,1.481),(-2.471,12.566,1.403),17.66,(-4.82,11.564,0))
    s.camara("19  Instrumentos",(-5.655,7.411,1.77),(-2.133,9.186,1.495),22,(-3.411,8.151,0))
    return s

