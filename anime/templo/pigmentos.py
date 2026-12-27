"""Materiales del exterior en la paleta del proyecto, con el motor de fondo pintado de pinceles.py."""
import bpy
import tema_anime as T
import pinceles as K
from pintura import G,t,mix,escala,banda,sombra,luz,toque,atributo,mat

M={}
AIRE=None

def fin(nombre,m,g,c):
    T._sale(g,g.grupo(K.aire(),Pigmento=c)[0])
    M[nombre]=m
    return m

def violeta(c,f=.5,tono="Medio"):
    """Sombra de fondo pintado: el color propio en penumbra, llevado hacia la lavanda."""
    return mix(mix(c,t("Lavanda",tono),f),t("Violeta tarde"),.17)

def pintado(nombre,base,sol,som,alto,hon=None,tam=None,**aj):
    m,g=mat("Templo · "+nombre,base)
    hon=hon or mix(t("Violeta noche","Sombra"),t("Castaño","Medio"),.55)
    kw={}
    if tam:
        an,al,j,reg=tam
        q=g.grupo(K.trazado())
        s=g.grupo(K.sillares(),UV=q["UV"],Ancho=an,Alto=al,Junta=j,Regular=reg)
        kw={k:s[k] for k in ("Junta","Canto","Umbría","Valor","Matiz")}
    o=g.grupo(K.manana(),Sol=sol,Sombra=som,Luz_alta=alto,Honda=hon,
              Matiz_cálido=mix((1,1,1,1),t("Durazno","Claro"),.62),Matiz_frío=mix((1,1,1,1),t("Lavanda clara","Claro"),.75),**kw,**aj)
    T._sale(g,o["Color"])
    M[nombre]=m
    return m

def simple(nombre,base,a,b):
    """Dos planos de color: a en sombra, b al sol."""
    m,g=mat("Templo · "+nombre,base)
    v=g.suma(luz(g),g.por(g.resta(atributo(g),.5),.10))
    c=g.mezcla(g.rampa(v,.10,.17),mix(a,t("Lavanda","Sombra"),.16),b)
    c=g.mezcla(g.rampa(v,.72,.80,0,.35),c,t(base,"Claro"))
    return fin(nombre,m,g,c)

def follaje(nombre,base,honda,media,sol,brillo):
    """Hojas en cuatro verdes. El tono de cada hoja decide en qué escalón cae."""
    m,g=mat("Templo · "+nombre,base)
    v=g.suma(g.rampa(luz(g),.04,.78,0,.62),g.por(atributo(g),.46))
    c=banda(g,v,[(.20,honda),(.26,media),(.46,media),(.52,sol),(.80,sol),(.86,brillo)])
    return fin(nombre,m,g,c)

def preparar():
    global AIRE
    AIRE=K.aire()
    cal=t("Blanco cal")
    tapia=t("Crema tapia")
    crema=t("Crema casa")
    pintado("Caliza","Crema casa",mix(tapia,crema,.55),violeta(t("Crema cálida","Medio"),.52),t("Crema tapia","Claro"),tam=(1.62,.69,.024,0),Variación=.17)
    pintado("Muro","Crema tapia",mix(tapia,crema,.24),violeta(t("Blanco cal","Medio"),.50),t("Crema tapia","Claro"),tam=(1.42,.62,.020,0),Variación=.13)
    pintado("Basamento","Piedra rosada",mix(t("Piedra rosada"),crema,.34),violeta(t("Piedra rosada","Medio"),.48,"Sombra"),t("Piedra rosada","Claro"),tam=(2.06,.89,.032,0),Variación=.20)
    pintado("Enlosado","Crema tapia",mix(tapia,t("Piedra rosada"),.36),violeta(t("Crema cálida","Medio"),.60),t("Crema tapia","Claro"),tam=(1.48,1.19,.021,.62),Variación=.10,Radio=1.9,Contacto=.6)
    pintado("Mármol","Nieve lila",mix(t("Nieve lila"),t("Flor crema","Claro"),.30),mix(t("Nieve lila","Sombra"),t("Lavanda"),.34),t("Nieve lila","Claro"),tam=(3.7,2.11,.011,.4),Variación=.05,Pincel=.8)
    pintado("Grada","Nieve lila",mix(t("Nieve lila"),tapia,.45),mix(t("Nieve lila","Sombra"),t("Lavanda"),.42),t("Nieve lila","Claro"),Filo=1.5,Radio=.42,Contrahuella=1.)
    pintado("Alabastro","Blanco cal",mix(cal,t("Nieve lila"),.25),violeta(t("Blanco cal","Sombra"),.42),t("Flor crema","Claro"),Filo=1.15)
    pintado("Arena","Crema casa",mix(crema,tapia,.30),violeta(t("Crema casa","Medio"),.50),t("Crema casa","Claro"))
    pintado("Pórfido","Rosa palo",mix(t("Rosa palo"),t("Coral"),.30),mix(t("Rosa palo","Sombra"),t("Violeta tarde","Medio"),.42),t("Rosa palo","Claro"))
    pintado("Oro","Amarillo sol",mix(t("Amarillo sol"),t("Concha dorada"),.30),mix(t("Barro viejo"),t("Granate","Medio"),.24),t("Flor de guayacán","Claro"),
            mix(t("Barro viejo","Sombra"),t("Violeta noche","Sombra"),.25),Metal=.72,Filo=1.4,Radio=.7)
    pintado("Bronce","Mostaza",mix(t("Mostaza"),t("Concha dorada"),.35),mix(t("Barro viejo","Medio"),t("Granate","Sombra"),.25),t("Concha dorada","Claro"),
            mix(t("Barro viejo","Sombra"),t("Violeta noche","Sombra"),.30),Metal=.62,Filo=1.3,Radio=.6)
    pintado("Cedro","Tronco rojizo",t("Tronco rojizo"),mix(t("Tronco rojizo","Medio"),t("Violeta tarde","Sombra"),.38),t("Tronco rojizo","Claro"),
            mix(t("Tinta sepia","Sombra"),t("Violeta noche","Sombra"),.35),Escala=2.2)
    pintado("Barro","Barro",mix(t("Barro"),t("Naranja teja"),.45),mix(t("Barro","Sombra"),t("Violeta tarde"),.34),t("Barro","Claro"),Escala=2)
    pintado("Tejas","Naranja teja",mix(t("Naranja teja"),t("Teja vieja"),.45),mix(t("Naranja teja","Sombra"),t("Violeta tarde"),.36),t("Teja roja","Claro"),Filo=.8)
    simple("Vano","Tinta sepia",mix(t("Tinta sepia","Sombra"),t("Violeta noche","Sombra"),.35),mix(t("Tinta sepia","Medio"),t("Violeta noche","Sombra"),.25))
    simple("Junta","Castaño",t("Castaño","Medio"),t("Cuerda de yute","Medio"))
    follaje("Olivo","Follaje bosque",mix(t("Abeto"),t("Noche azul","Medio"),.25),t("Selva hoja","Medio"),mix(t("Follaje bosque"),t("Selva hoja"),.4),mix(t("Follaje fresco","Claro"),t("Follaje olivo","Claro"),.3))
    follaje("Ciprés","Abeto",t("Selva honda","Sombra"),t("Abeto","Medio"),mix(t("Abeto"),t("Selva hoja"),.45),t("Follaje cocotero"))
    simple("Savia","Tronco rojizo",mix(t("Tronco rojizo","Sombra"),t("Violeta noche","Sombra"),.25),t("Tronco rojizo"))
    K.linea_tinta()
    return M

def cielo():
    w=bpy.data.worlds.new("Mañana sobre Jerusalén")
    g=G(arbol=w.node_tree)
    x,y,h=g.xyz(g.n("ShaderNodeTexCoord").outputs["Generated"])
    bg=g.n("ShaderNodeBackground")
    g.con(K.cielo_color(g,x,y,h),bg.inputs[0])
    g.con(g.n("ShaderNodeLightPath").outputs["Is Camera Ray"],bg.inputs[1])
    g.con(bg.outputs[0],g.n("ShaderNodeOutputWorld").inputs[0])
    return w
