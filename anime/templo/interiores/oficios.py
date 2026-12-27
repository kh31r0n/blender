"""Hornos, granero, red de agua y objetos del servicio de los levitas."""
from salas import *

def horno(s,x,y):
    a=Pieza()
    a.bloque(0,0,.008,2.668,2.586,1.07,"Piedra")
    a.bloque(0,0,1.063,2.74,2.693,.131,"Canto")
    a.torno(0,0,1.19,[(1.912*sin(.5*pi*k/18),1.277*cos(.5*pi*k/18)+.054) for k in range(19)],"Sillar",36)
    a.torno(0,0,2.926,[(0,.431),(.31,.329),(4.78,.306),(4.8,.381),(4.92,.385),(4.98,.299)],"Piedra")
    a.torno(0,0,7.904,[(0,.306),(.012,.254)],"Hierro")
    for z,r,hh in [(.09,.47,.342),(1.22,.497,.37)]:
        a.bloque(0,-1.331,z,2*r,.092,hh,"Nogal")
        a.prisma([(r*cos(i*pi/20),z+hh+r*sin(i*pi/20)) for i in range(21)],-1.386,-1.297,"Nogal")
        arco(a,0,-1.237,z+hh,r,.183,.539,"Greda",13)
        for i in (-1,1):
            a.bloque(i*(r+.089),-1.232,z,.18,.548,hh,"Greda")
        a.bloque(0,-1.343,z,.96,.327,.103,"Ascuas")
        for j in range(9):
            u=j-4
            a.llama(u*.091,-1.437,z+.041,.551-.077*abs(u)+.128*sin(u*6.75),.205,(-1)**j)
        s.luz((x,y-1.73,z+.397),147,.52,"Naranja rana","Horno",False,5.81)
    s.poner(a,"Horno de pan y conducto",(x,y,0),l=.005)

def molino(s,x,y):
    a=Pieza()
    a.torno(0,0,0,[(0,.94),(.43,.938),(.51,.835),(.53,.723),(.59,.756),(.85,.759),(.922,.675)],"Piedra",32)
    a.torno(0,0,.921,[(0,.654),(.032,.661),(.077,.622),(.286,.62),(.31,.573)],"Sillar",32)
    for v in [.059,.758,.93,1.189]:
        r=.945 if v<.6 else (.768 if v<.9 else .667)
        a.torno(0,0,v,[(0,r),(.038,r)],"Hierro",32)
    a.torno(0,0,1.217,[(0,.165),(.06,.168),(.091,.097),(.719,.096)],"Roble")
    a.bloque(.54,0,1.593,2.92,.171,.192,"Roble")
    a.bloque(1.266,0,.04,.206,.212,1.796,"Nogal")
    a.sector(1.266,0,1.281,.613,.142,.091,0,tau,"Talla",34)
    for j in range(22):
        u=tau*j/22
        a.torno(1.266+.716*cos(u),.716*sin(u),1.204,[(0,.041),(.27,.042)],"Roble",7)
        if j%2==0:
            a.palo((1.266,0,1.321),(1.266+.702*cos(u),.702*sin(u),1.321),.039,"Roble")
    s.poner(a,"Muela de piedra y manivela",(x,y,0),-.276,.005)

def pan(a,x,y,z,r=.196):
    a.torno(x,y,z,[(0,r*.81),(.11*r,r),(.31*r,.979*r),(.55*r,.803*r),(.66*r,.31*r)],"Miga",19,.02)
    for i in [-1,0,1]:
        a.tubo([(x+r*(i*.368+.14*sin(j*pi/11)),y+r*.613*(j/5.-1),z+r*(.587+.073*sin(j*pi/10)-.041*i*i)) for j in range(11)],.053*r,"Lino",6)

def panaderia(base):
    s=sala(base,"16  Panadería y granero",(-46.67,-13.6,7.26),-pi/2,15.7,12.17,6.91,3)
    a=Pieza()
    arcadas(a,2.35,.29,0,4.672,1.937,3,pi/2)
    s.poner(a,"Arcos del granero",l=.009)
    for x in [-5.473,-1.446]:
        horno(s,x,10.232)
    for x,y,r in [(-6.96,8.54,.7),(.172,9.26,1.1),(1.188,9.97,.877),(3.611,7.05,1.016),(6.84,7.18,1.14)]:
        a=Pieza()
        jarra(a,0,0,0,r)
        s.poner(a,"Tinaja de grano",(x,y,0))
    molino(s,-.612,6.201)
    a=Pieza()
    estante(a,0,0,0,3.5,.743,2.81,4)
    for i in range(4):
        for j in range(6):
            for k in range(2+(i+j)%2):
                pan(a,(j-2.5)*.498,-.108,.203+i*.6725+k*.134,.218)
    s.poner(a,"Panes sobre tablas",(4.978,11.313,0),l=.003)
    a=Pieza()
    estante(a,0,0,0,3.32,.663,2.48,3)
    for i in range(3):
        for j in range(5):
            jarra(a,(j-2)*.592,-.043,.203+.786*i,.576+.067*sin(j+i))
    s.poner(a,"Tinajas y ánforas",(6.902,5.59,0),-pi/2,l=.004)
    for x,y in [(-3.41,3.414),(4.656,2.58)]:
        a=Pieza()
        mesa(a,0,0,0,2.647,1.182,.863)
        for i in (-1,1):
            for j in range(5):
                pan(a,(j-2)*.488,i*.264,.866,.224)
        s.poner(a,"Mesa de cocción",(x,y,0),-.181,.004)
    for y in [3.184,6.055]:
        a=Pieza()
        mesa(a,0,0,0,2.331,1.067,.708)
        for j in (-1,1):
            a.bloque(0,j*.521,.694,2.382,.076,.357,"Roble")
            a.bloque(j*1.146,0,.694,.074,1.062,.357,"Roble")
        a.bloque(0,0,.704,2.177,.964,.277,"Lino")
        for j in range(7):
            a.torno((j-3)*.268,0,.954,[(0,.367),(.057,.291),(.12,.111)],"Marfil")
        a.palo((.35,0,.96),(.836,-.089,1.34),.042,"Talla")
        s.poner(a,"Artesa de harina",(-6.16,y,0),pi/2,.004)
    s.lampara(-3.623,6.67,4.04,6.84,309)
    s.lampara(4.84,6.664,3.84,6.9,278)
    s.luz((-1,2.07,3.964),684,1.044,"Crema cálida","Rebote de la entrada")
    s.luz((3.71,8.51,4.492),325,1.28,"Luz de vela","Rebote del almacén")
    s.camara("14  La panadería",(-.651,1.55,2.42),(-1.246,7.36,1.664),14.152,(.005,4.47,0))
    return s

def rect(a,x,X,y,Y,z,h,m):
    a.bloque((x+X)/2,(y+Y)/2,z,X-x,Y-y,h,m)

def aljibe(base):
    # Vaciar la explanada a cota de calle sin alterar el pavimento del atrio.
    o=bpy.data.objects["Monte del Templo · plaza pavimentada"]
    c=o.users_collection[0]
    a=Pieza()
    for w,f,z,h,m in [(71,91,-.50,5.20,"Basamento"),(69.77,89.77,4.7,2.5,"Enlosado")]:
        for x,X,y,Y in [(-w,33,-f,f),(47,w,-f,f),(33,47,-f,-29),(33,47,-15,f)]:
            rect(a,x,X,y,Y,z,h,m)
    for i in (-1,1):
        for j in (-1,1):
            a.bloque(i*70.31,j*46.5,4.7,1.08,87,2.5,"Caliza")
            a.bloque(i*36.5,j*90.31,4.7,67,1.08,2.5,"Caliza")
    bpy.data.objects.remove(o,do_unlink=True)
    a.montar("Monte del Templo · plaza pavimentada",c)
    s=Sala(base,"17  Cisterna, pozo y lavaderos",(40,-29,.28))
    a=Pieza()
    # Cubierta en torno al pozo y al tramo de bajada.
    for x,X,y,Y in [(-7,7,0,2.1),(-7,-.61,2.1,3.32),(.61,7,2.1,3.32),(-7,7,3.32,4.51),(-7,4.72,4.51,12.58),(6.43,7,4.51,12.58),(-7,7,12.58,14)]:
        rect(a,x,X,y,Y,6.306,.614,"Enlosado")
    a.bloque(0,7,-.132,14,14,.132,"Húmedo")
    for i in (-1,1):
        for z,h,m in [(0,1.533,"Húmedo"),(1.53,4.789,"Piedra")]:
            a.bloque(i*6.874,7,z,.25,14,h,m)
            a.bloque(0,7+i*6.87,z,14,.25,h,m)
        for z in [1.74,5.912]:
            a.bloque(0,7+6.77*i,z,13.74,.264,.144,"Canto")
    for y in [4.399,9.157]:
        arcadas(a,-6.62,y,0,3.922,2.21,2)
    for x in [-2.2,2.22]:
        for y in [2.31,6.78,11.45]:
            b=Pieza()
            arco(b,0,0,3.922,1.943,.291,.598,"Sillar")
            boveda(b,0,0,3.922,2.218,2.386,.36)
            a.sumar(b,(x,y,0),pi/2)
    a.bloque(0,12.803,0,13.6,1.809,1.822,"Piedra")
    a.bloque(0,11.937,1.758,13.63,.323,.117,"Sillar")
    a.bloque(0,1.065,0,13.59,1.923,1.821,"Piedra")
    escalera(a,-4.14,11.91,0,2.024,3.62,1.83,12,"Sillar",False)
    b=Pieza()
    escalera(b,0,0,1.82,1.66,7.88,5.1,29,"Sillar",False)
    a.sumar(b,(5.576,4.51,0),pi)
    for i in (-1,1):
        a.bloque(5.575+.94*i,8.46,6.92,.238,8.19,.723,"Muro")
        a.bloque(5.575+.94*i,8.46,7.63,.309,8.19,.113,"Alabastro")
    a.bloque(5.576,12.62,6.92,2.147,.282,.844,"Muro")
    s.poner(a,"Pilares, escaleras y andenes",l=.009)
    a=Pieza()
    a.sector(0,0,0,.584,.218,.773,0,tau,"Piedra",36)
    a.sector(0,0,.758,.534,.326,.135,0,tau,"Sillar",36)
    for i in (-1,1):
        a.bloque(i*.949,0,0,.146,.146,2.522,"Roble")
    a.bloque(0,0,2.321,2.554,.178,.198,"Nogal")
    a.palo((0,-.087,2.184),(0,.087,2.184),.223,"Talla",21)
    a.palo((-.169,0,2.211),(-.169,0,-5.49),.015,"Canto")
    a.torno(1.439,.481,0,[(0,.141),(.33,.194),(.329,.161),(.047,.117)],"Roble")
    for dx in [-2.856,2.856]:
        a.bloque(dx,0,0,1.234,1.59,.55,"Piedra")
        a.bloque(dx,0,.55,1.099,1.38,.024,"Agua")
        for i in (-1,1):
            a.bloque(dx+.568*i,0,.55,.12,1.59,.097,"Sillar")
            a.bloque(dx,.743*i,.55,1.12,.121,.097,"Sillar")
    s.poner(a,"Pozo, cuerda, cubo y pilas",(0,2.71,6.92),l=.006)
    a=Pieza()
    a.bloque(0,11.6,3.267,.53,4,.103,"Canto")
    for i in [-1,1]:
        a.bloque(i*.228,11.62,3.33,.076,4,.316,"Sillar")
    a.bloque(0,11.55,3.363,.378,3.92,.126,"Agua")
    for j in range(17):
        a.tubo([((j-8)*.019+.011*sin(v*.96+j),9.636-v*.048,3.437-v*v*.00397) for v in range(24)],.019,"Espuma" if j%5==0 else "Agua",6)
    for j in range(7):
        a.sector(0,8.53,1.394,.23+j*.129,.024,.012,.17*j,4.9+j*.244,"Espuma",36)
    s.poner(a,"Canal y caída de agua",(-4.35,0,0),l=.002)
    a=Pieza()
    r=Random(45)
    for j in range(88):
        y=r.uniform(1.9,12.48)
        a.torno(r.uniform(-5.47,5.16),y,1.392,[(0,.017),(.024,.009)],"Espuma",6)
    s.poner(a,"Destellos",l=0)
    a=Pieza()
    a.caras([(-6.74,.76,1.39),(6.74,.76,1.39),(6.74,13,1.39),(-6.74,13,1.39)],[(0,1,2,3)],"Agua")
    s.poner(a,"Lámina de agua",l=0).visible_shadow=False
    s.rayo((0,2.71,6.283),(1.61,3.44,-5.65),1.151,1.141)
    for x,y in [(-4.98,6.811),(.228,11.328),(4.273,6.463)]:
        s.lampara(x,y,3.74,6.31,151,.78)
    for x,y in [(-3.11,7.794),(.213,5.234),(3.73,10.43)]:
        s.luz((x,y,1.636),243,1.3,"Turquesa","Reflejo del agua",False,6.6)
    s.luz((0,2.66,5.33),532,1.114,"Bruma azul","Boca del pozo")
    s.luz((5.541,8.853,5.47),314,.801,"Crema cálida","Escala de servicio")
    s.camara("15  Cisterna",(-.476,4.361,2.47),(-.616,9.431,2.999),13.32,(0,12.77,1.822))
    s.camara("16  Pozo y pilas",(-4.03,-1.727,2.09+6.92),(-.22,3.23,7.787),25,(-1.23,1.346,6.92))
    return s

