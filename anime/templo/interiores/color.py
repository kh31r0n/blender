"""Materiales de interior con el motor de fondo pintado: piedra, metales, telas, bordado, agua, fuego y ventanas."""
import bpy
from pigmentos import M
import tema_anime as T
import pinceles as K
from pintura import t,mix,mat,escala,toque,G,banda,atributo
from templo import ordenar

# Medidas que comparten el material del velo y su malla (santuario.py).
CENEFA=1.25
REGISTRO=7.1875

def transparencia(m,g,c,f):
    m.surface_render_method="BLENDED"
    e=g.n("ShaderNodeEmission")
    g.con(c,e.inputs[0])
    s=g.n("ShaderNodeMixShader")
    for x,v in enumerate([f,g.n("ShaderNodeBsdfTransparent").outputs[0],e.outputs[0]]):
        g.con(v,s.inputs[x])
    g.con(s.outputs[0],g.n("ShaderNodeOutputMaterial").inputs[0])

def pigmento(n,base,som,med,sol,alto,hon=None,metal=0,tam=None,veta=0,**aj):
    """Cuatro escalones de luz. tam: ancho, alto, junta y regularidad del despiece. veta: vetas de madera por metro."""
    m,g=mat("Interior · "+n,base)
    hon=hon or mix(t("Violeta noche","Sombra"),t("Tinta sepia","Sombra"),.45)
    kw={}
    q=g.grupo(K.trazado())
    if tam:
        s=g.grupo(K.sillares(),UV=q["UV"],Ancho=tam[0],Alto=tam[1],Junta=tam[2],Regular=tam[3])
        kw={k:s[k] for k in ("Junta","Canto","Umbría","Valor","Matiz")}
    if veta:
        x,y,_=g.xyz(q["UV"])
        r=g.ruido(g.vec(g.por(x,.9),g.por(y,veta)),1)
        kw["Tinta"]=g.por(g.rampa(r,.57,.64),.42)
    o=g.grupo(K.lumbre(),Penumbra=som,Media=med,Luz=sol,Luz_alta=alto,Honda=hon,Metal=metal,**kw,**aj)
    T._sale(g,o["Color"])
    M[n]=m
    ordenar(g.t)
    return m

def losa_pulida(som,med,sol,alto):
    """Mármol del santuario con el velo y los muros reflejados."""
    m,g=mat("Interior · Losa pulida","Crema cálida")
    s=g.grupo(K.sillares(),UV=g.grupo(K.trazado())["UV"],Ancho=1.55,Alto=1.55,Junta=.012,Regular=1)
    o=g.grupo(K.lumbre(),Penumbra=som,Media=med,Luz=sol,Luz_alta=alto,Honda=mix(t("Violeta noche","Sombra"),t("Tinta sepia","Sombra"),.45),Variación=.10,
              **{k:s[k] for k in ("Junta","Canto","Umbría","Valor","Matiz")})
    def velo(x,z):
        a=K.textura(g,"velo_cenefa.png",g.vec(g.m("DIVIDE",x,5),g.m("DIVIDE",z,CENEFA)),"EXTEND")
        b=K.textura(g,"velo.png",g.vec(g.m("DIVIDE",x,5),g.m("DIVIDE",g.resta(z,CENEFA),REGISTRO)))
        pie=g.m("LESS_THAN",z,CENEFA)
        oro,zona=[g.mezcla(pie,p,q,"FLOAT") for p,q in ((b[0],a[0]),(b[2],a[2]))]
        c=g.mezcla(g.rampa(zona,.2,.3),t("Violeta"),t("Añil"))
        c=g.mezcla(g.rampa(zona,.7,.8),c,t("Granate"))
        return g.mezcla(g.rampa(oro,.2,.5),c,t("Mostaza"))
    c,f=K.reflejo_nave(g,velo,mix(t("Mostaza"),t("Crema casa"),.3),t("Caoba"))
    c=g.mezcla(.35,c,o["Color"])
    T._sale(g,g.mezcla(g.por(g.por(f,g.suma(.30,g.por(s["Valor"],.16))),g.resta(1,s["Junta"])),o["Color"],c))
    M["Losa pulida"]=m
    ordenar(g.t)

def oro_talla(n,archivo):
    """Relieve repujado: el mapa de normales mueve el reflejo y la tinta dibuja el contorno."""
    m,g=mat("Interior · "+n,"Mostaza")
    r,v,tinta,alto=K.textura(g,archivo,g.n("ShaderNodeUVMap").outputs[0],"EXTEND")
    a,b=g.resta(g.por(r,2),1),g.resta(g.por(v,2),1)
    z=g.m("SQRT",g.m("MAXIMUM",g.resta(1,g.suma(g.por(a,a),g.por(b,b))),.02))
    c=g.n("ShaderNodeCombineColor")
    for k,x in enumerate((r,v,g.suma(g.por(z,.5),.5))):
        g.con(x,c.inputs[k])
    nm=g.n("ShaderNodeNormalMap")
    g.con(c.outputs[0],nm.inputs["Color"])
    o=g.grupo(K.lumbre(),**ORO,Metal=.55,Normal=nm.outputs[0],Tinta=g.por(tinta,.95),Pincel=.6,Contacto=.35)
    # La talla sube un tono sobre el fondo para que se lea de lejos.
    T._sale(g,escala(g,o["Color"],g.mezcla(g.rampa(alto,.05,.18),.80,1.06,"FLOAT")))
    M[n]=m
    ordenar(g.t)

def velo_bordado():
    m,g=mat("Interior · Velo bordado","Violeta")
    x,z,_=g.xyz(g.n("ShaderNodeUVMap").outputs[0])
    u=g.m("DIVIDE",x,5)
    a=K.textura(g,"velo.png",g.vec(u,g.m("DIVIDE",g.resta(z,CENEFA),REGISTRO)))
    b=K.textura(g,"velo_cenefa.png",g.vec(u,g.m("DIVIDE",z,CENEFA)),"EXTEND")
    pie=g.m("LESS_THAN",z,CENEFA)
    oro,tinta,zona=[g.mezcla(pie,p,q,"FLOAT") for p,q in zip(a[:3],b[:3])]
    hilo=g.rampa(oro,.15,.45)
    d=K.distancia(g)
    puntada=g.por(g.m("SINE",g.por(g.suma(x,g.por(z,.8)),430)),g.rampa(d,2.2,6.5,.13,0))
    def color(violeta,azul,carmesi,dorado):
        c=g.mezcla(g.rampa(zona,.20,.30),violeta,azul)
        c=g.mezcla(g.rampa(zona,.70,.80),c,carmesi)
        return g.mezcla(hilo,c,escala(g,tuple(dorado[:3]),g.suma(g.rampa(oro,.5,1,.76,1),puntada)))
    bp=g.n("ShaderNodeBump")
    bp.inputs["Strength"].default_value=.55
    bp.inputs["Distance"].default_value=.018
    g.con(hilo,bp.inputs["Height"])
    o=g.grupo(K.lumbre(),
        Penumbra=color(mix(t("Violeta noche","Sombra"),t("Noche azul","Sombra"),.45),mix(t("Añil","Sombra"),t("Noche azul","Sombra"),.45),mix(t("Granate","Sombra"),t("Violeta noche","Sombra"),.40),mix(t("Barro viejo","Medio"),t("Violeta noche"),.25)),
        Media=color(mix(t("Violeta","Sombra"),t("Noche azul","Medio"),.50),t("Añil","Sombra"),t("Granate","Sombra"),t("Mostaza","Medio")),
        Luz=color(mix(t("Violeta tarde","Medio"),t("Añil","Medio"),.42),t("Añil"),t("Granate"),t("Amarillo caracol")),
        Luz_alta=color(mix(t("Violeta tarde"),t("Añil"),.40),mix(t("Añil"),t("Azul cobalto"),.5),mix(t("Granate"),t("Coral"),.35),t("Flor de guayacán","Claro")),
        Honda=mix(t("Violeta noche","Sombra"),t("Tinta sepia","Sombra"),.35),
        Normal=bp.outputs[0],Tinta=g.por(tinta,.90),Pincel=.5,Contacto=.12,Radio=.25,Filo=0.)
    T._sale(g,o["Color"])
    M["Velo bordado"]=m
    ordenar(g.t)

def fuego():
    """Llama de anime: capas de borde vivo. «tono» es la altura en la llama y el perfil la rodea de rojo."""
    m,g=mat("Interior · Fuego","Zorro")
    h=atributo(g)
    f=g.n("ShaderNodeLayerWeight")
    f.inputs[0].default_value=.5
    p=g.n("ShaderNodeNewGeometry").outputs["Position"]
    r=g.ruido(g.vm("MULTIPLY",p,(1,1,.45)),6)
    v=g.suma(g.suma(g.por(h,.74),g.por(f.outputs["Facing"],.50)),g.por(g.resta(r,.5),.30))
    c=banda(g,v,[(.20,t("Flor crema","Claro",1.55)),(.25,t("Flor de guayacán","Claro",1.45)),(.41,t("Flor de guayacán","Sol",1.35)),
                 (.45,t("Naranja rana","Sol",1.30)),(.63,t("Naranja rana","Sol",1.22)),(.67,t("Zorro","Sol",1.25)),
                 (.88,t("Flor de flamboyán","Sol",1.12)),(.93,t("Flor de flamboyán","Medio",1.08))])
    T._sale(g,c)
    M["Fuego"]=m
    ordenar(g.t)

def ventana(n,base,brillo):
    """Cielo de la mañana tras el vano: se ve en la dirección de la mirada, con un velo de claridad."""
    m,g=mat("Interior · "+n,base)
    d=g.vm("SCALE",g.n("ShaderNodeNewGeometry").outputs["Incoming"],esc=-1)
    x,y,z=g.xyz(d)
    c=K.cielo_color(g,x,y,g.suma(z,.09))
    c=g.mezcla(.52,c,mix(t("Flor crema","Claro"),t("Nieve lila"),.4))
    T._sale(g,escala(g,c,brillo))
    M[n]=m
    ordenar(g.t)

def pintar():
    global ORO
    M.update({m.name[9:]:m for m in bpy.data.materials if m.name.startswith("Templo · ")})
    cal,tapia,crema=t("Blanco cal"),t("Crema tapia"),t("Crema casa")
    ORO=dict(Penumbra=mix(t("Barro viejo","Medio"),t("Violeta noche","Medio"),.28),Media=mix(t("Mostaza","Sombra"),t("Barro viejo"),.35),
             Luz=mix(t("Mostaza"),t("Concha dorada"),.30),Luz_alta=mix(t("Amarillo sol"),t("Concha dorada","Claro"),.5),
             Honda=mix(t("Barro viejo","Sombra"),t("Violeta noche","Sombra"),.35))
    # Penumbra y media tinta: el color propio empujado hacia la lavanda.
    def fria(c,f,q="Sombra"):
        return mix(c,t("Violeta tarde",q),f)
    TINTE=mix(t("Tinta sepia","Sombra"),t("Violeta noche","Sombra"),.22)
    piedra=dict(som=fria(t("Crema cálida","Sombra"),.50),med=mix(t("Crema cálida","Medio"),t("Lavanda","Medio"),.42))
    pigmento("Piedra","Crema casa",**piedra,sol=mix(crema,tapia,.40),alto=t("Crema tapia","Claro"),tam=(1.16,.52,.016,0),Variación=.16)
    pigmento("Losa","Lino crudo",**piedra,sol=mix(t("Lino crudo"),tapia,.45),alto=t("Crema tapia","Claro"),tam=(1.04,.88,.014,.7),Variación=.13)
    losa_pulida(fria(t("Crema cálida","Sombra"),.45),mix(t("Crema cálida","Medio"),t("Lavanda"),.35),mix(t("Crema cálida"),t("Piedra rosada"),.42),mix(t("Flor crema"),t("Piedra rosada"),.25))
    pigmento("Sillar","Crema cálida",**piedra,sol=mix(t("Crema cálida"),tapia,.4),alto=t("Flor crema","Claro"),Filo=1.2)
    pigmento("Marfil","Blanco cal",fria(t("Blanco cal","Sombra"),.45),mix(t("Blanco cal","Medio"),t("Lavanda"),.42),cal,t("Nieve lila","Claro"),Filo=1.2)
    pigmento("Canto","Madera dorada",fria(t("Madera dorada","Sombra"),.35),mix(t("Madera dorada","Medio"),t("Lavanda","Sombra"),.25),mix(t("Madera dorada"),crema,.35),t("Madera dorada","Claro"))
    pigmento("Nogal","Caoba",fria(t("Caoba","Sombra"),.22),t("Caoba","Medio"),mix(t("Caoba"),t("Tronco rojizo","Medio"),.45),mix(t("Caoba"),t("Tronco rojizo"),.6),hon=TINTE,veta=11)
    pigmento("Roble","Tronco rojizo",fria(t("Tronco rojizo","Sombra"),.25),mix(t("Tronco rojizo","Medio"),t("Caoba","Medio"),.3),mix(t("Tronco rojizo"),t("Pardo oso"),.35),mix(t("Tronco rojizo"),t("Tronco rojizo","Claro"),.55),hon=TINTE,veta=12)
    pigmento("Talla","Pardo oso",fria(t("Pardo oso","Sombra"),.25),t("Pardo oso","Medio"),t("Pardo oso"),t("Pardo oso","Claro"),hon=TINTE,veta=9)
    pigmento("Lámina","Mostaza",ORO["Penumbra"],ORO["Media"],ORO["Luz"],ORO["Luz_alta"],ORO["Honda"],metal=.45,Pincel=.6)
    pigmento("Oro fino","Mostaza",ORO["Penumbra"],ORO["Media"],mix(ORO["Luz"],t("Amarillo sol"),.35),t("Flor de guayacán","Claro"),ORO["Honda"],metal=.95,Pincel=.4,Radio=.10,Filo=1.3)
    pigmento("Bordado","Trigo",mix(t("Barro viejo","Medio"),t("Violeta noche"),.25),t("Mostaza","Medio"),t("Amarillo caracol"),t("Flor de guayacán","Claro"),metal=.1,Radio=.1)
    pigmento("Latón","Concha dorada",ORO["Penumbra"],t("Concha dorada","Sombra"),mix(t("Concha dorada","Medio"),t("Concha dorada"),.6),t("Concha dorada","Claro"),ORO["Honda"],metal=.75,Pincel=.5,Radio=.2)
    pigmento("Hierro","Carbón",t("Carbón","Sombra"),t("Carbón","Medio"),t("Carbón"),t("Teja pizarra"),metal=.25,Radio=.2)
    pigmento("Plata","Gris luna",t("Gris luna","Sombra"),t("Gris luna","Medio"),t("Gris luna"),t("Gris luna","Claro"),metal=.85,Radio=.2)
    pigmento("Velo","Violeta",t("Violeta noche","Sombra"),t("Violeta","Sombra"),mix(t("Violeta","Medio"),t("Violeta noche"),.25),t("Violeta"))
    pigmento("Carmesí","Granate",mix(t("Granate","Sombra"),t("Violeta noche","Sombra"),.4),t("Granate","Sombra"),t("Granate"),mix(t("Granate"),t("Coral"),.35))
    pigmento("Azul","Añil",t("Noche azul","Sombra"),t("Añil","Sombra"),t("Añil"),mix(t("Añil"),t("Azul cobalto"),.5))
    pigmento("Lino","Lino crudo",fria(t("Lino crudo","Sombra"),.42),mix(t("Lino crudo","Medio"),t("Lavanda"),.30),mix(t("Lino crudo"),tapia,.4),t("Crema tapia","Claro"),Filo=.4)
    pigmento("Miga","Teja miel",mix(t("Barro viejo","Medio"),t("Violeta noche"),.2),t("Teja miel","Sombra"),t("Teja miel"),t("Teja miel","Claro"),Radio=.09,Escala=7)
    pigmento("Corteza","Barro",mix(t("Barro viejo","Sombra"),t("Violeta noche","Sombra"),.2),t("Barro viejo","Medio"),mix(t("Barro viejo"),t("Teja miel","Medio"),.35),t("Teja miel"),Radio=.09,Escala=7)
    pigmento("Greda","Barro",mix(t("Barro","Sombra"),t("Violeta tarde","Sombra"),.35),t("Barro","Medio"),mix(t("Barro"),t("Naranja teja"),.4),t("Naranja teja","Claro"),Radio=.25)
    pigmento("Húmedo","Verde mar",mix(t("Noche azul","Sombra"),t("Verde mar","Sombra"),.5),t("Verde mar","Sombra"),t("Verde mar"),t("Turquesa","Claro"),tam=(1.26,.64,.016,0),Variación=.14)
    velo_bordado()
    oro_talla("Talla palmera","relieve_palmera.png")
    oro_talla("Talla querubín","relieve_querubin.png")
    fuego()
    ventana("Vano de luz","Crema cálida",1.42)
    ventana("Día","Bruma azul",1.22)
    for n,b,f in [("Ascuas","Zorro",1.38),("Ámbar","Naranja rana",1.61),("Espuma","Menta de claro",1.14)]:
        M[n]=T.plano("Interior · "+n,b,oscuro=f)
    M["Llama"]=M["Interior del fuego"]=M["Fuego"]
    for n in ["Rayo","Humo blanco","Agua"]:
        m,g=mat("Interior · "+n,"Crema cálida")
        p=g.n("ShaderNodeTexCoord").outputs["Object"]
        x,y,z=g.xyz(p)
        r=toque(g,g.vec(g.suma(x,y),z),1.8,1.8)
        perfil=g.n("ShaderNodeLayerWeight").outputs["Facing"]
        if n=="Rayo":
            # Haces paralelos de borde nítido, como los rayos de una ventana en acuarela.
            c=t("Flor crema","Sol",1.45)
            q=g.ruido(g.vec(g.por(x,1.),g.por(y,1.),.3),3.2)
            f=g.por(g.rampa(z,0,1.4,.15,0),g.suma(.35,g.por(g.rampa(q,.44,.52),.65)))
            f=g.por(f,g.rampa(perfil,.70,.10,.0,1))
        elif n=="Humo blanco":
            c=g.mezcla(g.rampa(perfil,.35,.45),t("Nieve lila","Claro",1.10),t("Lavanda clara","Claro"))
            f=g.por(g.por(g.rampa(z,0,3.7,.46,0),g.rampa(r,.36,.50,.25,1)),g.rampa(perfil,.92,.45,.15,1))
        else:
            uv=g.vec(x,y)
            onda=g.suma(g.ruido(g.vec(g.por(x,.55),g.por(y,2.0)),.9),g.por(g.resta(g.ruido(g.vec(g.por(x,.8),g.por(y,3.4)),3.1),.5),.55))
            c=banda(g,onda,[(.30,t("Selva noche")),(.35,t("Verde mar","Medio")),(.50,t("Verde mar")),(.54,t("Turquesa","Medio")),(.68,t("Turquesa")),(.71,t("Menta de claro"))])
            f=g.rampa(onda,.12,.9,.70,.88)
        transparencia(m,g,c,f)
        M[n]=m
        ordenar(g.t)
