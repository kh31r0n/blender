"""Galerías, patio interior, altar y santuario del decorado."""
from math import pi, cos, sin, tau
from canteria import Obra, coleccion, repetir, almenas, almenar, torre, escalera, arco, puerta, PATIO

def columna(a,x,y,z,h,r,dorado=False,clara=True):
    piedra="Alabastro" if clara else "Pórfido"
    cap="Oro" if dorado else "Arena"
    a.bloque(x,y,z,r*2.86,r*2.86,r*.48,"Mármol")
    a.torno(x,y,z,[(r*.47,r*1.33),(r*.76,r*1.33),(r*.95,r*1.08),(r*1.15,r*1.12),(r*1.29,r)],"Alabastro")
    alto=h-2.07*r
    a.torno(x,y,z,[(1.25*r,r),(h*.38,r*.978),(alto,r*.84)],piedra,32 if dorado else 14,.046 if dorado else 0.)
    a.torno(x,y,z,[(alto-.06,.87*r),(alto+.23*r,.98*r),(alto+.39*r,.91*r),(h-.78*r,1.32*r),(h-.51*r,1.36*r)],cap)
    a.bloque(x,y,z+h-.54*r,2.86*r,2.86*r,.56*r,cap)
    if dorado:
        for i in range(12):
            t=tau*i/12
            a.torno(x+cos(t)*r,y+sin(t)*r,z+h-1.64*r,[(0,.053*r),(.55*r,.21*r),(.84*r,.13*r)],"Oro",6)
        for q in (-1,1):
            for p in (-1,1):
                a.torno(x+q*.91*r,y+p*.91*r,z+h-1.08*r,[(0,.27*r),(.28*r,.32*r),(.57*r,.26*r)],"Bronce",9)

def galeria(c,n,p,giro,l,an,h,filas=1,techo=False):
    a=Obra()
    b=Obra()
    a.bloque(0,0,.01,l,an,.24,"Enlosado")
    a.bloque(0,0,.24,l-.41,an-.48,.20,"Enlosado")
    numero=round((l-2.5)/3.43)
    for fila in range(filas):
        y=an*.5-.91-fila*(an-1.82)/max(1,filas-1)
        for i in range(numero+1):
            x=(i/numero-.5)*(l-2.5)
            columna(b,x,y,.44,h-.44,.43)
        a.bloque(0,y,h-.035,l,1.65,.38,"Alabastro")
        a.bloque(0,y,h+.34,l,1.49,.18,"Bronce")
    for z,dh,w,material in [(0.5,.48,.02,"Muro"),(.98,.22,.39,"Alabastro"),(1.2,.12,.20,"Junta"),(1.32,.20,.62,"Alabastro")]:
        a.bloque(0,0,h+z,l+w,an+w,dh,material)
    if not techo:
        a.bloque(0,0,h+1.52,l,an,.06,"Enlosado")
    a.montar(n,c,p,giro,.025)
    b.montar("Columnata · "+n,c,p,giro,.019)
    if not techo:
        return
    b=Obra()
    z=h+1.52
    for s in (-1,1):
        for j in range(numero+1):
            x=(j/numero-.5)*(l-2.5)
            columna(b,x,s*(an/2-1.25),z,4.8,.32)
        for i in range(numero-1):
            x=((i+.5)/(numero-1)-.5)*(l-5.95)
            b.bloque(x,s*(an*.23+.05),z+.43,2.22,.26,3.30,"Cedro")
            b.bloque(x,s*(an*.23+.10),z+3.72,2.58,.51,.26,"Bronce")
            b.bloque(x,s*(an*.23+.10),z+.38,2.58,.51,.22,"Alabastro")
        b.bloque(0,s*(an/2-1.25),z+4.74,l,1.18,.54,"Muro")
        b.bloque(0,s*(an/2-1.25),z+5.26,l+.46,1.56,.17,"Bronce")
    b.bloque(0,0,z,l-3.61,an*.46,10.55,"Muro")
    b.bloque(0,0,z+5.39,l+.79,an+.82,.29,"Alabastro")
    for s in (-1,1):
        for i in range(numero):
            x=((i+.5)/numero-.5)*(l-4.6)
            b.bloque(x,s*an*.231,z+8.53,.76,.12,1.18,"Vano")
            b.bloque(x,s*an*.234,z+8.49,1.04,.18,.14,"Arena")
            b.bloque(x,s*an*.234,z+9.70,1.04,.18,.13,"Alabastro")
    b.montar("Basílica · segundo orden y claristorio",c,p,giro,.024)
    # Los hastiales y dos pares de faldones llevan líneas de tejas en relieve.
    b=Obra()
    for nivel,(alto,largo,semian,dz,lim) in enumerate([(z+5.70,l+1,an*.54,2.06,an*.228),(z+10.40,l-2.80,an*.26,2.21,0)]):
        if nivel:
            b.prisma([(-semian,alto),(semian,alto),(0,alto+dz)],-largo/2+.33,largo/2-.33,"Muro","x")
            b.bloque(0,0,alto+dz+.13,largo+.22,.42,.23,"Tejas")
        for s in (-1,1):
            v=[(s*semian,alto),(s*lim,alto+dz),(s*lim,alto+dz+.21),(s*semian,alto+.21)]
            if s>0:
                v.reverse()
            b.prisma(v,-largo/2,largo/2,"Barro","x")
            for i in range(round(largo/.32)):
                x=-largo/2+i*.32
                b.prisma([(y,zz+.07) for y,zz in v],x,x+.113,"Tejas","x")
            b.bloque(0,s*semian,alto-.14,largo+.16,.26,.19,"Cedro")
            b.bloque(0,s*semian,alto-.28,largo+.43,.43,.19,"Alabastro")
    b.montar("Cubierta de terracota a dos alturas",c,p,giro)

def galerias(base):
    c=coleccion("02  Pórticos y basílica de tejas",base)
    galeria(c,"Galería sur",(-60.8,-23,PATIO),-pi/2,116,16.45,7.8,3,True)
    galeria(c,"Pórtico oeste",(0,84.6,PATIO),pi,132,9.33,6.85)
    for s in (-1,1):
        galeria(c,"Pórtico norte",(65.7,44*s,PATIO),pi/2,72,7.5,6.86)
        galeria(c,"Pórtico este",(34*s,-85.64,PATIO),0,51,7.2,6.86)

def marco(a,x,y,z,w,h,oro=False,puerta_real=False):
    mat="Oro" if oro else "Alabastro"
    if not puerta_real:
        a.bloque(x,y,z,w,.22,h,"Vano")
        for s in (-1,1):
            a.bloque(x+s*w*.233,y-.129,z,w*.438,.17,h*.973,"Cedro")
            for j in range(3):
                a.bloque(x+s*w*.23,y-.234,z+(.14+.36*j)*h,w*.416,.066,.13,"Bronce")
    for j in range(3):
        d=w*(.046+j*.049)
        for s in (-1,1):
            a.bloque(x+s*(w*.5+d),y-.12-j*.05,z,.059*w,.28+j*.06,h+d,mat if j!=1 else "Bronce")
        a.bloque(x,y-.14-j*.05,z+h+d-.10,w+2*d+.09*w,.37+j*.035,.06*w,mat if j!=1 else "Bronce")
    a.bloque(x,y-.23,z+h+w*.168,w*1.48,.73,w*.102,mat)
    a.bloque(x,y-.24,z+h+w*.265,w*1.59,.93,w*.048,"Alabastro")

def interior(base):
    c=coleccion("03  Atrio y recinto interior",base)
    for s in (-1,1):
        a=Obra()
        for t in (-1,1):
            x=t*16.3
            a.bloque(x,0,0,26.6,2.08,9.16,"Muro")
        a.bloque(0,0,6.22,6.02,2.08,2.94,"Muro")
        marco(a,0,-1.11,0,5.86,6.18,True,True)
        for m,w,h,z in (("Arena",2.31,.25,8.93),("Alabastro",2.48,.29,9.18)):
            a.bloque(0,0,z,59.24,w,h,m)
        almenas(a,0,-.70,9.46,58.8,.49,.39,1.32)
        a.montar("Muro corto del atrio",c,(0,-46 if s<0 else 70,PATIO),0 if s<0 else pi,.022)
        for y in (-46,11,70):
            a=Obra()
            torre(a,0,0,0,6.66,11.30)
            a.montar("Torre del recinto interior",c,(29.5*s,y,PATIO),0,.029)
        for y in (-17.5,40.5):
            a=Obra()
            an=57 if y<0 else 59
            a.bloque(0,0,0,an,2.23,9.20,"Muro")
            a.bloque(0,0,8.98,an,2.47,.26,"Arena")
            a.bloque(0,0,9.22,an,2.62,.34,"Alabastro")
            almenas(a,0,-.80,9.56,an,.5,.41,1.25)
            for k in ([-15,0,15] if y>0 else [0]):
                z=1.26 if y>0 else 0
                marco(a,k,-1.18,z,3.26,4.55,True)
                if y>0:
                    arco(a,k,-1.39,z+5.26,1.72,.39,.39,"Bronce")
                    escalera(a,k,-1.54,0,4.29,4.28,1.26,7)
            a.montar("Cámaras del atrio",c,(29.5*s,y,PATIO),s*pi/2,.024)
    a=Obra()
    for s in (-1,1):
        a.bloque(s*17.1,0,0,21.7,2.56,7.13,"Muro")
        a.bloque(s*17.1,0,7.11,21.7,2.94,.41,"Alabastro")
        for j in range(7):
            x=s*(7.8+j*3.09)
            a.bloque(x,-1.29,5.08,.91,.061,1.18,"Vano")
            a.bloque(x,-1.41,4.97,1.17,.4,.145,"Arena")
            a.bloque(x,-1.39,6.22,1.22,.37,.163,"Alabastro")
            for u in (-1,1):
                a.bloque(x+u*.49,-1.335,5.08,.106,.152,1.15,"Arena")
                a.bloque(x+u*.161,-1.342,5.08,.042,.065,1.15,"Bronce")
            a.bloque(x,-1.342,5.67,.913,.081,.046,"Bronce")
    puerta(a,0,0,1.87,12.61,9.66,4.10)
    a.bloque(0,0,0,12.61,4.12,1.86,"Mármol")
    a.bloque(0,0,11.39,13.27,4.68,.32,"Oro")
    a.bloque(0,0,11.71,13.84,4.95,.33,"Alabastro")
    for s in (-1,1):
        columna(a,4.92*s,-2.39,1.86,9.52,.73,True)
    a.montar("Puerta de las columnas doradas",c,(0,11,PATIO),0,.024)
    a=Obra()
    a.bloque(0,39.55,0,56.76,61.38,1.87,"Enlosado")
    # Trece gradas en forma de abanico delante de la puerta central.
    for j in range(11):
        r=8.7-.39*j
        perfil=[(r*cos(pi+i*pi/38),8.85+r*sin(pi+i*pi/38)*.73) for i in range(39)]
        a.prisma(perfil,1.87*j/11,1.87*(j+1)/11,"Mármol","z")
    a.montar("Patio superior y gradas curvas",c,(0,0,PATIO),0,.014)
    a=Obra()
    escalera(a,0,0,0,5.17,4.65,1.87,11)
    a.montar("Gradas de poniente",c,(0,70.21,PATIO),pi,.015)
    a=Obra()
    for s in (-1,1):
        a.bloque(s*29.64,12,0,3.16,109,.012,"Arena")
        for t in (-1,1):
            a.bloque(s*16.78,12+t*59.35,0,25.1,.36,.021,"Arena")
            a.bloque(s*16.78,12+t*60.03,0,25.1,.22,.023,"Alabastro")
        for y in (-18,41):
            a.bloque(s*31.65,y,0,.31,49,.031,"Alabastro")
            a.bloque(s*32.48,y,0,.22,49,.024,"Arena")
            a.bloque(s*32.92,y,0,.08,49,.026,"Bronce")
    a.montar("Cenefas de la explanada",c,(0,0,PATIO))
    for s in (-1,1):
        galeria(c,"Logia interior",(s*24.2,-17.51,PATIO),s*pi/2,48.74,6.12,4.6)
        for y in (-36.5,.7):
            a=Obra()
            a.bloque(0,0,0,10.2,10.4,5.78,"Muro")
            a.bloque(0,0,5.73,10.87,11.03,.30,"Alabastro")
            a.bloque(0,0,6.03,10.37,10.56,.25,"Oro")
            for t in (-1,1):
                a.bloque(0,t*4.88,6.27,10.25,.54,.92,"Alabastro")
                a.bloque(t*4.84,0,6.27,.54,9.42,.92,"Alabastro")
            marco(a,0,-5.28,0,2.25,3.24)
            a.montar("Estancia de esquina",c,(s*17.84,y,PATIO),-s*pi/2,.016)
    a=Obra()
    for i in range(4):
        a.bloque(0,0,i*.34,7.05-.54*i,7.05-.54*i,.34,"Alabastro")
    a.bloque(0,0,1.36,5.06,5.06,1.56,"Muro")
    a.bloque(0,0,2.91,5.48,5.48,.28,"Bronce")
    a.bloque(0,0,3.18,5.32,5.32,.29,"Oro")
    a.bloque(0,0,3.47,4.81,4.81,.11,"Cedro")
    for s in (-1,1):
        for q in (-1,1):
            a.bloque(s*2.27,q*2.27,3.39,.66,.66,.92,"Bronce",.61)
    a.montar("Altar",c,(-2,-18,PATIO),0,.019)

def santuario(base):
    c=coleccion("04  Santuario de mármol y oro",base)
    a=Obra()
    a.bloque(0,0,0,39,42,1.23,"Mármol")
    a.bloque(0,0,1.23,38.45,41.55,.43,"Alabastro")
    a.bloque(0,0,1.66,37,40.60,.32,"Mármol")
    escalera(a,0,-20,0,16.7,5.25,1.98,11)
    a.montar("Podio del santuario",c,(0,43,9.07),0,.022)
    origen=(0,23.45,11.05)
    a=Obra()
    # Fachada ancha y nave retranqueada. El pórtico contiene un segundo vano.
    a.bloque(0,21.35,0,26.34,33.35,30.4,"Mármol")
    for s in (-1,1):
        a.bloque(s*11.34,3.55,0,12.80,6.73,30.4,"Mármol")
    a.bloque(0,3.56,16.18,9.91,6.78,14.22,"Mármol")
    a.bloque(0,3.34,0,9.98,6.18,.21,"Oro")
    a.bloque(0,4.56,.17,9.98,.33,16.14,"Junta")
    marco(a,0,4.28,.2,5.39,10.70,True)
    arco(a,0,3.87,10.88,2.59,.38,.33,"Oro")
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
    for k in range(6):
        x=(k-2.5)*.847
        a.bloque(x,3.97,.52,.081,.219,9.84,"Bronce")
        for j in range(7):
            a.torno(x,3.84,.98+1.43*j,[(0,.069),(.13,.098),(.225,.041)],"Oro",8)
    a.montar("Sala y portada · cuatro columnas",c,origen,0,.036)
    b=Obra()
    for an,fo,y in [(36.5,8.27,3.49),(27.82,31.66,22.99)]:
        for z,extra,h,m in [(30,0,.45,"Bronce"),(30.45,.58,.75,"Alabastro"),(31.2,.16,.37,"Oro"),
                 (31.57,0,1.35,"Oro"),(32.92,.35,.23,"Bronce"),(33.15,.61,.60,"Mármol"),
                 (33.75,1.03,.26,"Oro"),(34.01,1.42,.52,"Alabastro"),(34.53,1.91,.32,"Oro")]:
            b.bloque(0,y,z,an+extra,fo+extra,h,m)
    # Paños de cubierta retranqueados dentro de una cenefa de oro.
    for an,fo,y in [(36.2,7.67,3.49),(26.91,30.93,22.79)]:
        b.bloque(0,y,34.85,an,fo,.12,"Bronce")
        b.bloque(0,y,34.97,an-.34,fo-.34,.11,"Mármol")
    b.montar("Cornisa escalonada",c,origen,0,.026)
    def friso(n,l,p,ang):
        b=Obra()
        num=round(l/1.74)
        w=l/num
        for i in range(num):
            x=-l/2+(i+.5)*w
            b.prisma([(x-w*.486,34.83),(x+w*.486,34.83),(x,36.33)],-.4,.43,"Oro")
            b.prisma([(x-w*.35,34.90),(x+w*.35,34.90),(x,35.96)],-.422,-.391,"Bronce")
            b.prisma([(x-w*.29,34.92),(x+w*.29,34.92),(x,35.77)],-.456,-.415,"Oro")
            for dx in (-.25,.25):
                xx=x+dx*w
                b.prisma([(xx-.42,32.22),(xx,31.63),(xx+.42,32.22),(xx,32.84)],.67,.88,"Bronce")
                b.prisma([(xx-.29,32.22),(xx,31.80),(xx+.29,32.22),(xx,32.64)],.61,.71,"Oro")
        b.montar(n,c,p,ang,.019)
    friso("Diadema frontal",38.33,(0,22.12,11.05),0)
    friso("Diadema posterior",29.52,(0,63.05,11.05),pi)
    for s in (-1,1):
        friso("Diadema lateral",31.13,(s*14.48,47.13,11.05),s*pi/2)
        friso("Corona del pórtico",9.2,(s*18.97,27.14,11.05),s*pi/2)
        friso("Retorno de la corona",4.65,(s*16.69,31.66,11.05),pi)

def fortaleza(base):
    c=coleccion("05  Fortaleza y pasos de arco",base)
    for x in (36,70):
        for y in (85,111):
            a=Obra()
            torre(a,0,0,-.55,11.30,31.35 if y<100 else 33.87,True)
            a.montar("Atalaya",c,(x,y,0),0,.043)
    for p,l,giro in [((53,85,0),34,0),((53,111,0),34,pi),((36,98,0),26,-pi/2),((70,98,0),26,pi/2)]:
        a=Obra()
        a.bloque(0,0,0,l,4,20.77,"Caliza")
        a.bloque(0,0,20.67,l,4.5,.48,"Alabastro")
        almenas(a,0,-1.61,21.15,l,.73,.89,2)
        if giro==0:
            marco(a,0,-2.14,PATIO,3.57,6.65,True)
            arco(a,0,-2.49,14.7,2.16,.52,.70)
        a.montar("Cuerpo de guardia",c,p,giro,.029)
    puentes=coleccion("Puentes de acceso",c)
    for p,theta in [((-72,-87,0),pi),((72,84,0),0)]:
        a=Obra()
        from canteria import boveda
        for j in range(4):
            x=j*10.7
            a.bloque(x,0,-1,3.16,4.25,8.95,"Basamento")
            if j==3:
                break
            boveda(a,x+5.35,0,2.70,3.8,5.29,4.26)
            for s in (-1,1):
                arco(a,x+5.35,s*2.15,2.70,3.80,.49,.32,"Muro")
        a.bloque(16.04,0,7.93,35.21,4.65,.46,"Muro")
        for s in (-1,1):
            a.bloque(16.04,s*2,8.37,35.15,.48,.99,"Caliza")
        a.montar("Paso sobre arcos",puentes,p,theta,.026)
