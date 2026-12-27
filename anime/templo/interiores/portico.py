"""Galería oriental cubierta, con casetones, asientos y lámparas."""
from salas import *

def salomon(base):
    s=Sala(base,"19  Pórtico de Salomón",(0,-85.64,7.64))
    for u in [-1,1]:
        a=Pieza()
        a.bloque(0,-4.12,-.44,50.99,1.874,.44,"Enlosado")
        a.bloque(0,-4.092,6.92,51.003,1.611,1.053,"Muro")
        a.bloque(0,-4.64,6.189,51.064,.741,.804,"Sillar")
        a.bloque(0,3.798,-.437,51.31,1.044,.137,"Enlosado")
        a.bloque(0,3.595,-.3,51.172,.794,.149,"Enlosado")
        a.bloque(0,3.4,-.15,51.022,.641,.15,"Enlosado")
        for j in range(15):
            x=-24.25+j*48.5/14
            a.bloque(x,-4.71,0,.683,.628,6.426,"Sillar")
            a.bloque(x,-4.68,0,.879,.811,.53,"Marfil")
            a.bloque(x,-4.68,5.977,.942,.966,.292,"Sillar")
            if j==14:
                continue
            v=x+48.5/28
            if not j%2:
                mesa(a,v,-3.823,0,2.15,.49,.481)
            b=Pieza()
            nicho(b,0,0,1.486,.374,.813,False)
            a.sumar(b,(v,-4.859,0),pi)
            if j%2==1:
                s.lampara(v+u*34,-1.237,4.431,6.856,134,1.1)
        # Al aire libre manda la luz del día: la piedra usa los materiales del exterior.
        a.cambia(Sillar="Muro",Marfil="Alabastro")
        s.poner(a,"Bancos y hornacinas",(u*34,0,0),l=.008)
        a=Pieza()
        a.bloque(0,-.819,6.869,50.993,7.673,.066,"Roble")
        for j in range(16):
            x=-25.15+j*50.3/15
            a.bloque(x,-.877,6.606,.228,7.588,.313,"Nogal")
            a.bloque(x,-.877,6.576,.179,7.52,.061,"Talla")
            if j==15:
                continue
            v=x+50.3/30
            for y in [-2.618,.678]:
                for an,z,m in [(3.077,6.775,"Talla"),(2.853,6.72,"Nogal"),(2.731,6.699,"Roble")]:
                    a.bloque(v,y,z,an,an,.09,m)
                for i in range(-1,2):
                    for k in range(-1,2):
                        xx,yy=v+.87*i,y+.87*k
                        a.bloque(xx,yy,6.653,.757,.757,.057,"Nogal")
                        a.bloque(xx,yy,6.636,.674,.674,.031,"Talla")
                        a.bloque(xx,yy,6.611,.538,.538,.038,"Roble")
                        a.torno(xx,yy,6.582,[(0,.112),(.036,.162)],"Latón",8)
        for y in [-4.256,-.985,2.335]:
            a.bloque(0,y,6.548,50.957,.209,.307,"Nogal")
        s.poner(a,"Artesonado de la columnata",(u*34,0,0),l=.004)
        a=Pieza()
        a.prisma([(-4.731,7.906),(3.929,7.906),(-.401,9.369)],-25.376,25.376,"Roble","x")
        for j in (-1,1):
            for w in [1.187,2.706]:
                a.bloque(25.386*j,-.401,7.996,.151,.134,1.35,"Roble")
                a.bloque(25.386*j,-.401+w*j,7.997,.146,.111,1.273-.283*w,"Nogal")
                a.bloque(25.386*j,-.401-w*j,7.997,.146,.111,1.273-.283*w,"Nogal")
            for i in (-1,1):
                a.palo((j*25.391,-.401,9.343),(j*25.391,-.401+i*4.444,7.958),.128,"Nogal",8)
            q=[(-.401,9.343),(-.401+4.595*j,7.938),(-.401+4.595*j,8.113),(-.401,9.518)]
            if j<0:
                q.reverse()
            a.prisma(q,-25.72,25.72,"Barro","x")
            for i in range(157):
                x=-25.699+.327*i
                a.palo((x,-.401,9.526),(x,-.401+4.6*j,8.091),.079,"Tejas",8)
            for k in range(11):
                y=-.401+.414*j*k
                a.bloque(0,y,9.498-.127*k,51.491,.066,.059,"Tejas")
            a.bloque(0,-.401+4.597*j,7.879,51.52,.237,.147,"Nogal")
        a.palo((-25.793,-.401,9.563),(25.793,-.401,9.563),.132,"Tejas",12)
        s.poner(a,"Cubierta de teja y frontones",(u*34,0,0),l=0)
    # El patio al sol devuelve luz cálida a las columnas, al borde del suelo y a los asientos.
    for j in range(14):
        s.luz((-58.5+9*j,6.6,2.7),1150,1.6,"Naranja rana","Rebote del patio",False,17)
    s.camara("20  Pórtico de Salomón",(55.443,-2.527,1.63),(31.281,1.231,2.33),20.51,(50,-.554,0),.068)
    return s

