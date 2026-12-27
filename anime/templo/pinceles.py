"""Motor de fondo pintado de anime para EEVEE.

La luz se corta en planos limpios, la sombra lleva color propio (violeta) y el detalle se dibuja como lo haría un
pintor de fondos: sillares con tono propio, juntas que se pierden, aristas con un filo de luz y pinceladas de borde vivo.
Los colores salen de la gama del proyecto. Las distancias van en metros.
"""
from pathlib import Path
import bpy
import numpy as np
import tema_anime as T
from pintura import G,t,mix,mat,escala,banda

TEX=Path(__file__).resolve().parent/"texturas"
_g={}

def hecho(clave,nombre):
    """El grupo ya existe en esta sesión o viene en el archivo abierto."""
    if clave not in _g and nombre in bpy.data.node_groups:
        _g[clave]=bpy.data.node_groups[nombre]
    return clave in _g

def textura(g,n,uv,ext="REPEAT"):
    """Mapa de datos dibujado por ornamentos.py. Devuelve los canales R, G, B y A."""
    im=bpy.data.images.get(n) or bpy.data.images.load(str(TEX/n))
    im.name=n
    im.colorspace_settings.name="Non-Color"
    im.alpha_mode="CHANNEL_PACKED"
    nd=g.n("ShaderNodeTexImage",image=im,extension=ext,interpolation="Cubic")
    g.con(uv,nd.inputs[0])
    c=g.rgb(nd.outputs["Color"])
    return c[0],c[1],c[2],nd.outputs["Alpha"]

def tinte(g,c,color):
    """Multiplica el color por un tinte constante."""
    return g.vm("MULTIPLY",c,tuple(color[:3]))

def distancia(g):
    return g.n("ShaderNodeCameraData").outputs["View Distance"]

def lampara(g,normal=None):
    """Luz que recibe la superficie, por canales."""
    d=g.n("ShaderNodeBsdfDiffuse")
    d.inputs[0].default_value=(1,1,1,1)
    if normal is not None:
        g.con(normal,d.inputs["Normal"])
    s=g.n("ShaderNodeShaderToRGB")
    g.con(d.outputs[0],s.inputs[0])
    return g.rgb(s.outputs[0])

def trazado():
    """Coordenadas en metros sobre el muro (a lo largo, altura) o sobre el suelo (x, y).

    UV mide cada cara plana, para el despiece. Pinta es continua también en columnas y bóvedas, para el pincel.
    """
    if hecho("uv","Templo · Trazado en metros"):
        return _g["uv"]
    g=G("Templo · Trazado en metros")
    geo=g.n("ShaderNodeNewGeometry")
    p=geo.outputs["Position"]
    # EEVEE calcula la normal de la cara con un ruido mínimo que, lejos del origen, rayaría las juntas: se redondea.
    n=g.vm("SNAP",g.vm("ADD",geo.outputs["True Normal"],(.002,)*3),(.004,)*3)
    x,y,z=g.xyz(p)
    nz=g.xyz(n)[2]
    u=g.vm("DOT_PRODUCT",p,g.vm("NORMALIZE",g.vm("CROSS_PRODUCT",(0,0,1),n)))
    suelo=g.m("GREATER_THAN",g.m("ABSOLUTE",nz),.6)
    g.sale(UV=("V",g.mezcla(suelo,g.vec(u,z),g.vec(x,y),"VECTOR")),Pinta=("V",g.vec(g.suma(x,g.por(y,.83)),g.suma(z,g.por(g.resta(y,x),.21)))),Suelo=("F",suelo),NZ=("F",g.xyz(geo.outputs["Normal"])[2]),Z=("F",z))
    _g["uv"]=g.t
    return g.t

def pincel():
    """Mancha amplia y trazo de borde vivo, ambos centrados en cero."""
    if hecho("pincel","Templo · Pincel"):
        return _g["pincel"]
    g=G("Templo · Pincel")
    uv=g.entra("UV","V")
    e=g.entra("Escala",val=1.)
    uv=g.vm("SCALE",uv,esc=e)
    ancha=g.suma(g.ruido(uv,.33),g.por(g.resta(g.ruido(g.gira(uv,.7),1.1),.5),.4))
    q=g.gira(uv,.31)
    x,y,_=g.xyz(q)
    trazo=g.suma(g.ruido(g.vec(g.por(x,.55),g.por(y,2.1)),1.35),g.por(g.resta(g.ruido(g.vec(g.por(x,.8),g.por(y,3.2)),5.3),.5),.34))
    vivo=g.suma(g.rampa(trazo,.555,.585,0,.5),g.rampa(trazo,.445,.415,0,-.5))
    g.sale(Mancha=("F",g.resta(ancha,.5)),Trazo=("F",g.resta(trazo,.5)),Vivo=("F",vivo))
    _g["pincel"]=g.t
    return g.t

def sillares():
    """Despiece de cantería. Cada piedra tiene ancho y tono propios y las juntas se pierden a tramos."""
    if hecho("sillar","Templo · Sillares pintados"):
        return _g["sillar"]
    g=G("Templo · Sillares pintados")
    uv=g.entra("UV","V")
    an=g.entra("Ancho",val=1.4)
    al=g.entra("Alto",val=.6)
    j=g.entra("Junta",val=.018)
    reg=g.entra("Regular",val=0.)
    d0=distancia(g)
    w1=g.resta(g.ruido(uv,1.7),.5)
    w2=g.resta(g.ruido(g.gira(uv,.9),6.5),.5)
    tiembla=g.por(g.suma(w1,g.por(w2,.5)),g.por(j,1.5))
    x,y,_=g.xyz(g.vm("ADD",uv,g.vec(tiembla,g.por(tiembla,.7))))
    cy=g.m("DIVIDE",y,al)
    fila=g.m("FLOOR",cy)
    fy=g.resta(cy,fila)
    libre=g.resta(1,reg)
    r=g.rgb(g.azar(g.vec(fila,3.1),1.7)[0])
    cx=g.suma(g.m("DIVIDE",x,an),g.por(libre,g.suma(g.por(fila,.5),g.por(r[0],.42))))
    col=g.m("FLOOR",cx)
    f=g.resta(cx,col)
    parte=g.por(libre,g.m("GREATER_THAN",g.azar(g.vec(col,fila),5.2)[1],.66))
    f2=g.mezcla(parte,f,g.m("FRACT",g.por(f,2)),"FLOAT")
    lado=g.por(parte,g.m("GREATER_THAN",f,.5))
    ancho=g.por(an,g.resta(1,g.por(parte,.5)))
    az=g.rgb(g.azar(g.vec(g.suma(col,g.por(lado,.41)),fila,2.3),8.3)[0])
    dx=g.por(g.m("MINIMUM",f2,g.resta(1,f2)),ancho)
    dy=g.por(g.m("MINIMUM",fy,g.resta(1,fy)),al)
    d=g.m("SMOOTH_MIN",dx,dy,.03)
    grueso=g.m("MAXIMUM",g.por(j,.5),g.por(d0,.00042))
    fin=g.suma(grueso,g.suma(.002,g.por(d0,.00055)))
    lejos=g.rampa(d0,55,260,1,0)
    visible=g.rampa(g.suma(g.ruido(uv,.8),g.por(w2,.5)),.40,.56,.30,1)
    junta=g.por(g.por(g.rampa(d,grueso,fin,1,0),visible),lejos)
    # Canto superior iluminado y canto inferior en sombra, a pinceladas cortas.
    ancho_filo=g.suma(g.por(j,1.3),g.por(d0,.0011))
    toca=g.rampa(g.ruido(g.vm("MULTIPLY",uv,(1,.3,1)),2.6),.46,.54)
    dentro=g.rampa(d,grueso,fin)
    arriba=g.por(g.por(g.rampa(g.por(g.resta(1,fy),al),g.suma(grueso,ancho_filo),g.suma(grueso,g.por(ancho_filo,.72)),0,1),dentro),toca)
    abajo=g.por(g.por(g.rampa(g.por(fy,al),g.suma(grueso,g.por(ancho_filo,1.5)),g.suma(grueso,g.por(ancho_filo,1.1)),0,1),dentro),g.resta(1,g.por(toca,.6)))
    g.sale(Junta=("F",junta),Canto=("F",g.por(arriba,lejos)),Umbría=("F",g.por(abajo,lejos)),Valor=("F",az[0]),Matiz=("F",az[1]))
    _g["sillar"]=g.t
    return g.t

def filo():
    """Arista viva pintada. Lee las distancias a los cuatro bordes de cada cara que deja `aristas`."""
    if hecho("filo","Templo · Filo de luz"):
        return _g["filo"]
    g=G("Templo · Filo de luz")
    uv=g.entra("UV","V")
    a=g.n("ShaderNodeAttribute",attribute_name="filo")
    r,s,b=g.rgb(a.outputs["Color"])
    q=a.outputs["Alpha"]
    d=g.m("MINIMUM",g.m("MINIMUM",r,b),g.m("MINIMUM",s,q))
    cara=g.m("MINIMUM",g.suma(r,b),g.suma(s,q))
    hay=g.m("GREATER_THAN",cara,.0001)
    w=g.m("MINIMUM",g.m("MAXIMUM",.004,g.por(distancia(g),.0021)),g.por(cara,.17))
    roto=g.rampa(g.ruido(uv,1.9),.36,.60,.15,1.25)
    g.sale(Filo=("F",g.por(hay,g.rampa(d,g.por(w,roto),g.por(g.por(w,roto),.55),0,1))))
    _g["filo"]=g.t
    return g.t

def aristas(me,angulo=.80,minimo=.02):
    """Guarda en cada esquina la distancia a los cuatro lados de su cara. Los lados suaves quedan lejos."""
    nf=len(me.polygons)
    if not nf:
        return
    ini=np.empty(nf,np.int32); tot=np.empty(nf,np.int32)
    me.polygons.foreach_get("loop_start",ini); me.polygons.foreach_get("loop_total",tot)
    quad=np.nonzero(tot==4)[0]
    if not len(quad):
        return
    nl=len(me.loops)
    lv=np.empty(nl,np.int32); le=np.empty(nl,np.int32)
    me.loops.foreach_get("vertex_index",lv); me.loops.foreach_get("edge_index",le)
    co=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get("co",co); co=co.reshape(-1,3)
    no=np.empty(nf*3,np.float32); me.polygons.foreach_get("normal",no); no=no.reshape(-1,3)
    cara=np.repeat(np.arange(nf),tot)
    # Una arista es viva si solo tiene una cara o si las dos caras forman ángulo.
    orden=np.argsort(le,kind="stable"); e=le[orden]; c=cara[orden]
    viva=np.ones(len(me.edges),bool)
    par=np.nonzero(e[1:]==e[:-1])[0]
    viva[e[par]]=np.einsum("ij,ij->i",no[c[par]],no[c[par+1]])<angulo
    k=ini[quad][:,None]+np.arange(4)
    p=co[lv[k]]
    d=np.full((len(quad),4,4),6.,np.float32)
    for j in range(4):
        a=p[:,j]; u=p[:,(j+1)%4]-a
        u/=np.maximum(np.linalg.norm(u,axis=1),1e-9)[:,None]
        v=p-a[:,None]
        h=np.linalg.norm(v-np.einsum("ijk,ik->ij",v,u)[:,:,None]*u[:,None],axis=2)
        ok=viva[le[k[:,j]]]
        d[ok,:,j]=h[ok]
    if (d>5.9).all():
        return
    datos=np.zeros((nl,4),np.float32); datos[k.ravel()]=d.reshape(-1,4)
    at=me.attributes.new("filo","FLOAT_COLOR","CORNER")
    at.data.foreach_set("color",datos.ravel())

def aire():
    """Aire de la mañana: la lejanía se va al azul claro."""
    if hecho("aire","Templo · Aire de la mañana"):
        return _g["aire"]
    g=G("Templo · Aire de la mañana")
    c=g.entra("Pigmento","C")
    d=distancia(g)
    c=g.mezcla(g.rampa(d,60,330,0,.13),c,mix(t("Bruma azul"),t("Nieve lila"),.35))
    c=g.mezcla(g.rampa(d,240,620,0,.42),c,t("Bruma azul"))
    c=g.mezcla(g.rampa(d,520,1150,0,.66),c,mix(t("Cielo de mañana"),t("Bruma azul"),.45))
    g.sale(Color=("C",c))
    _g["aire"]=g.t
    return g.t

def oro_reflejo(g,normal=None,juego=0):
    """Reflejo metálico de anime: bandas de borde vivo según la dirección reflejada. De 0 a 1."""
    geo=g.n("ShaderNodeNewGeometry")
    rx,ry,rz=g.xyz(g.vm("REFLECT",g.vm("SCALE",geo.outputs["Incoming"],esc=-1),normal if normal is not None else geo.outputs["Normal"]))
    f=g.suma(g.por(rz,.62),g.suma(g.por(rx,.34),g.por(ry,-.27)))
    f=g.suma(f,g.por(g.m("SINE",g.suma(g.por(rx,5.1),g.por(ry,4.3))),.20))
    return g.suma(g.suma(g.por(f,.62),.42),juego)

def manana():
    """Luz de la mañana para los exteriores: dos planos al sol, sombra violeta con cielo arriba y rebote abajo."""
    if hecho("manana","Templo · Mañana luminosa"):
        return _g["manana"]
    g=G("Templo · Mañana luminosa")
    sol=g.entra("Sol","C"); alto=g.entra("Luz alta","C"); som=g.entra("Sombra","C"); hon=g.entra("Honda","C")
    calido=g.entra("Matiz cálido","C"); frio=g.entra("Matiz frío","C")
    junta=g.entra("Junta"); canto=g.entra("Canto"); umb=g.entra("Umbría")
    val=g.entra("Valor",val=.5); mz=g.entra("Matiz",val=.5); vt=g.entra("Variación",val=.0)
    kf=g.entra("Filo",val=1.); kp=g.entra("Pincel",val=1.); kc=g.entra("Contacto",val=.8); rad=g.entra("Radio",val=1.3)
    esc=g.entra("Escala",val=1.); met=g.entra("Metal",val=0.); sube=g.entra("Rebote",val=1.); huella=g.entra("Contrahuella",val=0.)
    q=g.grupo(trazado()); uv,nz,z=q["Pinta"],q["NZ"],q["Z"]
    p=g.grupo(pincel(),UV=uv,Escala=esc)
    # El sol es blanco y las lámparas casi no tienen azul: el canal azul dice dónde da el sol.
    R,_,L=lampara(g)
    lum=g.suma(L,g.por(p["Trazo"],g.por(kp,.07)))
    vela=g.rampa(g.suma(g.resta(R,L),g.por(p["Trazo"],.05)),.05,.42)
    lit=g.rampa(lum,.10,.155)
    plano=g.rampa(L,.34,.80)
    # Al sol: el plano que mira de lado baja un paso y la mancha amplia deja asomar el tono claro.
    s=g.mezcla(g.rampa(plano,0,1,.20,0),sol,som)
    s=g.mezcla(g.por(g.rampa(g.suma(p["Mancha"],g.por(p["Trazo"],.6)),.05,.17),g.por(kp,.38)),s,alto)
    # En sombra: cielo en las caras que miran arriba, rebote cálido del suelo en las que miran abajo.
    o=g.mezcla(g.rampa(nz,.35,.95,0,.34),som,t("Lavanda clara"))
    o=g.mezcla(g.por(g.rampa(nz,.05,-.8,0,.50),sube),o,g.mezcla(.5,sol,calido))
    o=g.mezcla(g.por(g.rampa(g.suma(p["Mancha"],g.por(p["Trazo"],.5)),.02,.16),g.por(kp,.32)),o,g.mezcla(.35,som,sol))
    o=g.mezcla(g.por(vela,.70),o,g.mezcla(.30,sol,calido))
    c=g.mezcla(lit,o,s)
    # Contrahuellas y caras de canto: un paso más bajas que la huella.
    c=g.mezcla(g.por(g.por(huella,g.rampa(nz,.6,.2)),.34),c,som)
    # Cada piedra con su valor y su matiz.
    c=escala(g,c,g.suma(1,g.por(g.resta(val,.5),vt)))
    c=g.mezcla(g.por(g.rampa(mz,.70,.96),g.por(vt,1.7)),c,g.vm("MULTIPLY",c,calido))
    c=g.mezcla(g.por(g.rampa(mz,.28,.04),g.por(vt,1.7)),c,g.vm("MULTIPLY",c,frio))
    c=escala(g,c,g.suma(1,g.por(g.suma(g.por(p["Vivo"],.055),g.por(p["Mancha"],.10)),kp)))
    r=oro_reflejo(g)
    m=g.mezcla(g.rampa(r,.18,.24),g.vm("SCALE",som,esc=.86),g.mezcla(lit,som,g.mezcla(.45,som,sol)))
    m=g.mezcla(g.rampa(r,.40,.46),m,g.mezcla(lit,g.mezcla(.35,som,sol),sol))
    m=g.mezcla(g.rampa(r,.72,.77),m,g.mezcla(lit,g.mezcla(.62,som,sol),alto))
    m=g.mezcla(g.por(g.rampa(r,.93,.96),lit),m,t("Flor crema","Claro",1.12))
    c=g.mezcla(met,c,m)
    c=g.mezcla(g.por(umb,.30),c,hon)
    c=g.mezcla(g.por(junta,.60),c,g.mezcla(lit,hon,g.mezcla(.55,som,hon)))
    claro=g.mezcla(lit,g.mezcla(.42,som,alto),alto)
    c=g.mezcla(g.por(canto,.50),c,claro)
    ao=g.n("ShaderNodeAmbientOcclusion")
    g.con(rad,ao.inputs["Distance"])
    cierra=g.suma(ao.outputs["AO"],g.por(p["Trazo"],.22))
    f=g.grupo(filo(),UV=uv)["Filo"]
    f=g.por(g.por(f,g.rampa(ao.outputs["AO"],.50,.72)),g.rampa(nz,-.6,-.2))
    c=g.mezcla(g.por(g.por(f,kf),.62),c,claro)
    c=g.mezcla(g.por(g.rampa(cierra,.66,.40),g.por(kc,.55)),c,tinte(g,c,mix(t("Lavanda"),t("Violeta tarde"),.45)))
    c=g.mezcla(g.por(g.rampa(cierra,.40,.20),kc),c,hon)
    g.sale(Color=("C",g.grupo(aire(),Pigmento=c)[0]),Luz=("F",lit))
    _g["manana"]=g.t
    return g.t

def lumbre():
    """Luz de lámparas para los interiores: charcos de luz escalonados, penumbra violeta y calor en las medias tintas."""
    if hecho("lumbre","Templo · Luz de lámpara"):
        return _g["lumbre"]
    g=G("Templo · Luz de lámpara")
    som=g.entra("Penumbra","C"); med=g.entra("Media","C"); sol=g.entra("Luz","C"); alto=g.entra("Luz alta","C"); hon=g.entra("Honda","C")
    junta=g.entra("Junta"); canto=g.entra("Canto"); umb=g.entra("Umbría")
    val=g.entra("Valor",val=.5); mz=g.entra("Matiz",val=.5); vt=g.entra("Variación",val=.0)
    kf=g.entra("Filo",val=1.); kp=g.entra("Pincel",val=1.); kc=g.entra("Contacto",val=.8); rad=g.entra("Radio",val=.7)
    esc=g.entra("Escala",val=2.4); met=g.entra("Metal",val=0.); tin=g.entra("Tinta",val=0.)
    nor=g.entra("Normal","V"); g.t.interface.items_tree["Normal"].hide_value=True
    q=g.grupo(trazado()); uv,nz=q["Pinta"],q["NZ"]
    p=g.grupo(pincel(),UV=uv,Escala=esc)
    R,V,A=lampara(g,nor)
    l=g.m("MAXIMUM",R,g.m("MAXIMUM",V,A))
    b=g.m("POWER",g.m("MAXIMUM",l,0),.55)
    b=g.suma(b,g.por(p["Trazo"],g.por(kp,.085)))
    s1,s2,s3=g.rampa(b,.26,.40),g.rampa(b,.64,.82),g.rampa(b,1.16,1.42)
    c=g.mezcla(s1,som,med)
    c=g.mezcla(s2,c,sol)
    c=g.mezcla(g.por(s3,.70),c,alto)
    c=escala(g,c,g.rampa(b,.0,1.25,.74,1.06,suave=False))
    # Color de la lámpara: naranja junto al fuego, azul bajo la ventana.
    k=g.m("DIVIDE",g.resta(R,A),g.m("MAXIMUM",l,.02))
    fuerza=g.rampa(b,.10,.45)
    c=g.mezcla(g.por(g.rampa(k,.12,.85),fuerza),c,tinte(g,c,(1.16,.80,.50)))
    c=g.mezcla(g.por(g.por(g.rampa(k,-.04,-.45),fuerza),.60),c,tinte(g,c,(.80,.98,1.22)))
    c=escala(g,c,g.suma(1,g.por(g.resta(val,.5),vt)))
    c=g.mezcla(g.por(g.rampa(mz,.70,.96),g.por(vt,1.7)),c,tinte(g,c,(1.10,.95,.84)))
    c=g.mezcla(g.por(g.rampa(mz,.28,.04),g.por(vt,1.7)),c,tinte(g,c,(.90,.94,1.08)))
    c=escala(g,c,g.suma(1,g.por(g.suma(g.por(p["Vivo"],.06),g.por(p["Mancha"],.10)),kp)))
    r=g.suma(oro_reflejo(g,nor),g.rampa(b,.06,.72,-.07,.12))
    luz=g.rampa(b,.10,.62,.76,1.05)
    m=g.mezcla(g.rampa(r,.17,.22),som,med)
    m=g.mezcla(g.rampa(r,.37,.42),m,sol)
    m=g.mezcla(g.rampa(r,.60,.65),m,alto)
    m=escala(g,g.mezcla(g.rampa(r,.90,.93),m,t("Flor crema","Claro",1.12)),luz)
    c=g.mezcla(met,c,m)
    c=g.mezcla(g.por(umb,.28),c,hon)
    c=g.mezcla(g.por(junta,.58),c,g.mezcla(s2,hon,g.mezcla(.5,som,hon)))
    claro=g.mezcla(s2,g.mezcla(.45,c,sol),alto)
    claro=g.mezcla(s1,g.mezcla(.30,c,med),claro)
    c=g.mezcla(g.por(canto,.45),c,claro)
    ao=g.n("ShaderNodeAmbientOcclusion")
    g.con(rad,ao.inputs["Distance"])
    cierra=g.suma(ao.outputs["AO"],g.por(p["Trazo"],.2))
    f=g.por(g.por(g.grupo(filo(),UV=uv)["Filo"],g.rampa(ao.outputs["AO"],.45,.68)),g.rampa(nz,-.6,-.2))
    c=g.mezcla(g.por(g.por(f,kf),.60),c,claro)
    c=g.mezcla(g.por(g.rampa(cierra,.68,.42),g.por(kc,.50)),c,tinte(g,c,mix(t("Lavanda"),t("Violeta tarde"),.4)))
    c=g.mezcla(g.por(g.rampa(cierra,.42,.20),g.por(kc,.9)),c,hon)
    c=g.mezcla(g.por(tin,.8),c,hon)
    g.sale(Color=("C",c),Luz=("F",b))
    _g["lumbre"]=g.t
    return g.t

def linea_tinta():
    """Contorno del decorado: sepia violáceo, más claro con la distancia para que no ensucie el fondo."""
    m=bpy.data.materials.get("Línea Castaño") or bpy.data.materials.new("Línea Castaño")
    g=G(arbol=m.node_tree)
    c=mix(t("Castaño","Sombra"),t("Violeta noche","Medio"),.38)
    c=g.mezcla(g.rampa(distancia(g),25,190,0,.50),c,mix(t("Castaño"),t("Lavanda","Sombra"),.45))
    T._sale(g,g.grupo(aire(),Pigmento=c)[0])
    m.diffuse_color=t("Castaño","Medio")
    m.use_backface_culling=True
    m.use_backface_culling_shadow=True
    m.use_backface_culling_lightprobe_volume=True
    return m

def cielo_color(g,x,y,h):
    """Mañana con cúmulos. cielo.jpg cubre 128° de horizonte y 46° de altura, y se repite en espejo.

    Las uniones del espejo caen a -85° y a 43° del eje del templo, fuera del centro de las tomas.
    """
    a=g.m("ARCTAN2",x,y)
    u=g.m("PINGPONG",g.suma(1.664,g.por(a,.4476)),1)
    el=g.m("ARCSINE",g.m("MINIMUM",g.m("MAXIMUM",h,-1),1))
    # Las bases de las nubes se aprietan junto al horizonte, como en perspectiva.
    v=g.suma(g.suma(.07,g.por(el,1.02)),g.rampa(el,-.01,.24,0,.04))
    c=g.tex("cielo.jpg",g.vec(u,g.m("MINIMUM",g.m("MAXIMUM",v,.004),.985)),ext="EXTEND")[0]
    # Por encima de la lámina, azul liso. Junto al horizonte, bruma clara.
    c=g.mezcla(g.rampa(el,.62,.98),c,mix(t("Azul cobalto","Medio"),t("Cielo alpino","Medio"),.35))
    c=g.hsv(c,.497,1.02,1.08)
    c=g.mezcla(g.rampa(el,.10,-.015,0,.55),c,mix(t("Bruma azul"),t("Nieve lila"),.45))
    return c

def reflejo_nave(g,velo,oro,madera,y_velo=50.,y_fondo=60.,medio=5.,suelo=11.26):
    """Lo que refleja el mármol pulido del santuario, calculado con el rayo reflejado: velo al fondo y muros a los lados.

    Devuelve el color y la fuerza del reflejo (más fuerte cuanto más rasante es la mirada).
    """
    geo=g.n("ShaderNodeNewGeometry")
    p=geo.outputs["Position"]
    x,y,z=g.xyz(p)
    ola=g.resta(g.ruido(g.vec(g.por(x,.9),g.por(y,.5)),2.4),.5)
    dx,dy,dz=g.xyz(g.vm("SCALE",geo.outputs["Incoming"],esc=-1))
    dx=g.suma(dx,g.por(ola,.035))
    arriba=g.m("ABSOLUTE",dz)
    fondo=g.mezcla(g.m("LESS_THAN",y,y_velo),y_fondo,y_velo,"FLOAT")
    ty=g.m("DIVIDE",g.resta(fondo,y),g.m("MAXIMUM",dy,.001))
    ty=g.mezcla(g.m("GREATER_THAN",dy,.001),999.,ty,"FLOAT")
    tx=g.m("DIVIDE",g.resta(medio,g.por(x,g.m("SIGN",dx))),g.m("MAXIMUM",g.m("ABSOLUTE",dx),.001))
    alza=g.por(g.m("MINIMUM",tx,ty),arriba)
    muro=g.mezcla(g.rampa(alza,1.05,1.35),madera,oro)
    ancho=g.m("ABSOLUTE",g.suma(x,g.por(dx,ty)))
    da_velo=g.por(g.m("LESS_THAN",ty,tx),g.m("LESS_THAN",y,y_velo))
    c=g.mezcla(da_velo,muro,velo(ancho,alza))
    rasante=g.rampa(arriba,.42,.05,0,1)
    return c,rasante
